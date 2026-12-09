# Optional Integrations Setup Guide

CAPF COMMANDER never claims an integration is active without testing it. All integrations are optional and configurable.

## 1. Google Gemini API & Ollama (Cloud or Local)
- **Ollama Cloud (Recommended with an Ollama API Key):**
  1. **Option A — Server-wide on Vercel (applies to all users):** Add `OLLAMA_API_KEY`, `OLLAMA_BASE_URL=https://ollama.com`, and `OLLAMA_MODEL=gemma4:31b` (or your preferred Ollama Cloud model) in **Vercel Dashboard → `capf-commander-ai-agent` → Settings → Environment Variables**, or via CLI (`vercel env add OLLAMA_API_KEY production`), then redeploy.
  2. **Option B — In-App Settings (instant, no redeploy):** Open **Settings & AI**, choose `Ollama (Cloud or Local)` (or keep `gemini` with no Gemini key—it automatically falls back to Ollama), paste your **Ollama API Key**, set **Ollama URL** to `https://ollama.com` and **Ollama Model** (e.g., `gemma4:31b`), click **Save All Settings**, then click **Test Connection**.
- **Local Ollama:** Run `ollama serve` and `ollama pull llama3.1`, set URL to `http://localhost:11434`.
- **Gemini:** Obtain an API key from Google AI Studio and either set `GEMINI_API_KEY` in `.env`/Vercel or paste it inside **Settings & AI → Gemini API Key**, then click **Test Connection**.
- **Offline Fallback:** If no cloud key is reachable, the deterministic CAPF Tutor & Evaluator remains active automatically.

## 2. Browser Push Notifications
- In **Settings & AI**, click **Enable Browser Push Notifications** and grant permission when prompted by your browser.

## 3. SMTP Email Reminders
1. Set `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` (use an App Password for Gmail), and `SMTP_FROM` in `.env`.
2. Restart the backend, enter your recipient address in **Settings & AI**, enable **Email Reminders**, and click **Test SMTP Email**.

## 4. Telegram Bot Reminders
1. Message `@BotFather` on Telegram to create a bot and get `TELEGRAM_BOT_TOKEN`.
2. Message your bot and fetch your numeric `chat_id` via `https://api.telegram.org/bot<TOKEN>/getUpdates`.
3. Add `TELEGRAM_BOT_TOKEN` to `.env`, save your `Chat ID` in **Settings & AI**, and click **Test Telegram Bot**.

## 5. Google Calendar Sync (.ICS Feed & OAuth)
- **Instant Zero-Config Sync:** Click **Download .ICS Feed** in **Planner & Routine** or **Settings & AI** and import into Google Calendar or Apple Calendar.
- **Full OAuth2 Sync:** Create OAuth 2.0 Web Client credentials in Google Cloud Console with redirect URI `http://localhost:8000/api/integrations/google/callback`, add `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` to `.env`, and verify status in Settings.
