import json
from typing import Any

import httpx

from app.core.config import get_settings
from app.models.models import UserProfile


class LLMResponse:
    def __init__(self, text: str, provider: str, model: str, used_fallback: bool = False):
        self.text = text
        self.provider = provider
        self.model = model
        self.used_fallback = used_fallback


class LLMProviderService:
    """Unified async LLM router supporting Gemini, OpenAI, Anthropic, Local Ollama, and Offline fallback."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _resolve_config(self, profile: UserProfile | None) -> tuple[str, str, dict[str, str], str, str]:
        if profile is None:
            return (
                self.settings.default_llm_provider,
                self.settings.gemini_model,
                {
                    "gemini": self.settings.gemini_api_key,
                    "openai": self.settings.openai_api_key,
                    "anthropic": self.settings.anthropic_api_key,
                },
                self.settings.ollama_base_url,
                self.settings.ollama_model,
            )

        keys = dict(profile.api_keys or {})
        keys.setdefault("gemini", self.settings.gemini_api_key)
        keys.setdefault("openai", self.settings.openai_api_key)
        keys.setdefault("anthropic", self.settings.anthropic_api_key)
        return (
            profile.llm_provider or self.settings.default_llm_provider,
            profile.llm_model or self.settings.gemini_model,
            keys,
            profile.ollama_base_url or self.settings.ollama_base_url,
            profile.ollama_model or self.settings.ollama_model,
        )

    async def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        profile: UserProfile | None = None,
        fallback_text: str = "",
        temperature: float = 0.35,
    ) -> LLMResponse:
        provider, model, keys, ollama_url, ollama_model = self._resolve_config(profile)

        # Try primary configured provider, then Ollama if configured, else deterministic fallback
        if provider == "gemini" and keys.get("gemini"):
            try:
                text = await self._call_gemini(keys["gemini"], model, system_prompt, prompt, temperature)
                return LLMResponse(text=text, provider="gemini", model=model)
            except Exception:
                pass

        if provider == "openai" and keys.get("openai"):
            try:
                text = await self._call_openai(keys["openai"], model, system_prompt, prompt, temperature)
                return LLMResponse(text=text, provider="openai", model=model)
            except Exception:
                pass

        if provider == "anthropic" and keys.get("anthropic"):
            try:
                text = await self._call_anthropic(keys["anthropic"], model, system_prompt, prompt, temperature)
                return LLMResponse(text=text, provider="anthropic", model=model)
            except Exception:
                pass

        if provider in ("ollama", "gemini", "openai", "anthropic") and provider != "offline":
            # If user explicitly picked Ollama OR primary cloud key isn't set, try Ollama locally
            if provider == "ollama" or not any(keys.get(k) for k in ("gemini", "openai", "anthropic")):
                try:
                    text = await self._call_ollama(ollama_url, ollama_model, system_prompt, prompt)
                    return LLMResponse(text=text, provider="ollama", model=ollama_model)
                except Exception:
                    pass

        return LLMResponse(
            text=fallback_text or "Offline CAPF Mentor Engine active. Add a Gemini API key or start local Ollama in Settings for generative responses.",
            provider="offline_rule_engine",
            model="capf-deterministic-v1",
            used_fallback=True,
        )

    async def test_connection(self, profile: UserProfile | None) -> dict[str, Any]:
        provider, model, keys, ollama_url, ollama_model = self._resolve_config(profile)
        if provider == "offline":
            return {
                "ok": True,
                "provider": "offline",
                "detail": "Offline deterministic CAPF Mentor mode is active and ready.",
            }
        if provider == "ollama":
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    resp = await client.get(f"{ollama_url.rstrip('/')}/api/tags")
                    resp.raise_for_status()
                    models = [m.get("name") for m in resp.json().get("models", [])]
                return {
                    "ok": True,
                    "provider": "ollama",
                    "detail": f"Connected to Ollama at {ollama_url}. Available models: {models or ['none pulled yet']}.",
                }
            except Exception as exc:
                return {
                    "ok": False,
                    "provider": "ollama",
                    "detail": f"Ollama unreachable at {ollama_url}: {exc}",
                }

        api_key = keys.get(provider, "")
        if not api_key:
            return {
                "ok": False,
                "provider": provider,
                "detail": f"No API key configured for '{provider}'. Add it in Settings or switch to Ollama/Offline mode.",
            }

        try:
            res = await self.generate(
                prompt="Reply with exactly: CAPF COMMANDER READY",
                system_prompt="You are a connectivity probe.",
                profile=profile,
                fallback_text="",
                temperature=0.0,
            )
            return {
                "ok": not res.used_fallback,
                "provider": res.provider,
                "model": res.model,
                "detail": res.text[:200] if not res.used_fallback else "Provider call failed; fell back to offline engine.",
            }
        except Exception as exc:
            return {"ok": False, "provider": provider, "detail": str(exc)}

    async def _call_gemini(
        self, api_key: str, model: str, system_prompt: str, prompt: str, temperature: float
    ) -> str:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload: dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature, "maxOutputTokens": 1400},
        }
        if system_prompt:
            payload["systemInstruction"] = {"parts": [{"text": system_prompt}]}
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(url, params={"key": api_key}, json=payload)
            resp.raise_for_status()
            data = resp.json()
            candidates = data.get("candidates") or []
            if not candidates:
                raise RuntimeError("Gemini returned no candidates")
            parts = candidates[0].get("content", {}).get("parts", [])
            return "\n".join(p.get("text", "") for p in parts).strip()

    async def _call_openai(
        self, api_key: str, model: str, system_prompt: str, prompt: str, temperature: float
    ) -> str:
        url = "https://api.openai.com/v1/chat/completions"
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(
                url,
                headers={"Authorization": f"Bearer {api_key}"},
                json={"model": model, "messages": messages, "temperature": temperature},
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"].strip()

    async def _call_anthropic(
        self, api_key: str, model: str, system_prompt: str, prompt: str, temperature: float
    ) -> str:
        url = "https://api.anthropic.com/v1/messages"
        payload: dict[str, Any] = {
            "model": model,
            "max_tokens": 1400,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system_prompt:
            payload["system"] = system_prompt
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(
                url,
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                },
                json=payload,
            )
            resp.raise_for_status()
            content = resp.json().get("content", [])
            return "\n".join(c.get("text", "") for c in content if c.get("type") == "text").strip()

    async def _call_ollama(self, base_url: str, model: str, system_prompt: str, prompt: str) -> str:
        url = f"{base_url.rstrip('/')}/api/chat"
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, json={"model": model, "messages": messages, "stream": False})
            resp.raise_for_status()
            data = resp.json()
            if isinstance(data, str):
                data = json.loads(data)
            return data["message"]["content"].strip()


llm_service = LLMProviderService()
