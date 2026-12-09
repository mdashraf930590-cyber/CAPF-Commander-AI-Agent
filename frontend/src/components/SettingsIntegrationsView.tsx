"use client";

import { BellRing, CheckCircle, Cpu, Settings, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { apiFetch, downloadIcsCalendar } from "@/lib/api";
import type { UserProfile } from "@/lib/types";

export default function SettingsIntegrationsView({ onRefreshDashboard }: { onRefreshDashboard: () => void }) {
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [geminiKey, setGeminiKey] = useState("");
  const [ollamaKey, setOllamaKey] = useState("");
  const [openaiKey, setOpenaiKey] = useState("");
  const [anthropicKey, setAnthropicKey] = useState("");
  const [emailTo, setEmailTo] = useState("");
  const [emailEnabled, setEmailEnabled] = useState(false);
  const [tgChatId, setTgChatId] = useState("");
  const [tgEnabled, setTgEnabled] = useState(false);
  const [testResult, setTestResult] = useState("");

  useEffect(() => {
    apiFetch<UserProfile>("/api/profile")
      .then((p) => {
        setProfile(p);
        const ch = p.notification_channels || {};
        setEmailTo(String(ch.email_to || ""));
        setEmailEnabled(Boolean(ch.email_enabled));
        setTgChatId(String(ch.telegram_chat_id || ""));
        setTgEnabled(Boolean(ch.telegram_enabled));
      })
      .catch(() => {});
  }, []);

  async function saveProfile(e: React.FormEvent) {
    e.preventDefault();
    if (!profile) return;
    const api_keys: Record<string, string> = {};
    if (geminiKey) api_keys.gemini = geminiKey;
    if (ollamaKey) api_keys.ollama = ollamaKey;
    if (openaiKey) api_keys.openai = openaiKey;
    if (anthropicKey) api_keys.anthropic = anthropicKey;

    const updated = await apiFetch<UserProfile>("/api/profile", {
      method: "PUT",
      body: JSON.stringify({
        target_exam: profile.target_exam,
        exam_date: profile.exam_date,
        daily_study_minutes: profile.daily_study_minutes,
        daily_pt_minutes: profile.daily_pt_minutes,
        wake_time: profile.wake_time,
        sleep_time: profile.sleep_time,
        work_start: profile.work_start,
        work_end: profile.work_end,
        pet_category: profile.pet_category,
        fitness_baseline: profile.fitness_baseline,
        preferred_language: profile.preferred_language,
        essay_medium: profile.essay_medium,
        llm_provider: profile.llm_provider,
        llm_model: profile.llm_model,
        ollama_base_url: profile.ollama_base_url,
        ollama_model: profile.ollama_model,
        require_human_approval: profile.require_human_approval,
        api_keys,
        notification_channels: {
          in_app: true,
          browser_push: true,
          email_enabled: emailEnabled,
          email_to: emailTo,
          telegram_enabled: tgEnabled,
          telegram_chat_id: tgChatId,
        },
      }),
    });
    setProfile(updated);
    setGeminiKey("");
    setOllamaKey("");
    setOpenaiKey("");
    setAnthropicKey("");
    setTestResult("Settings & preferences saved securely.");
    onRefreshDashboard();
  }

  async function runTest(channel: "llm" | "smtp" | "telegram" | "google_calendar") {
    const res = await apiFetch<{ ok: boolean; detail: string }>("/api/integrations/test", {
      method: "POST",
      body: JSON.stringify({ channel }),
    });
    setTestResult(`[${channel.toUpperCase()}] ${res.ok ? "SUCCESS" : "NOT READY"}: ${res.detail}`);
  }

  async function requestBrowserPush() {
    if (typeof Notification === "undefined") {
      setTestResult("Browser Notification API is not supported in this browser.");
      return;
    }
    const perm = await Notification.requestPermission();
    setTestResult(`Browser push notification permission: ${perm}`);
  }

  async function clearSamples() {
    await apiFetch("/api/profile/clear-sample", { method: "POST" });
    setTestResult("Cleared all sample demo records while preserving your real progress.");
    onRefreshDashboard();
  }

  if (!profile) return <div className="text-sm">Loading settings...</div>;

  return (
    <form onSubmit={saveProfile} className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold flex items-center gap-2">
            <Settings className="w-5 h-5 text-blue-500" /> Personalization, LLM Providers & Integrations
          </h2>
          <p className="text-xs text-[var(--text-muted)]">
            Configure your routine, Gemini/Ollama/OpenAI/Claude providers, and optional real notification channels.
          </p>
        </div>
        <button
          type="submit"
          className="rounded-xl bg-blue-700 hover:bg-blue-600 text-white text-sm font-semibold px-5 py-2 cursor-pointer"
        >
          Save All Settings
        </button>
      </div>

      {testResult && (
        <div role="status" aria-live="polite" className="rounded-xl border border-blue-500/40 bg-blue-500/10 px-4 py-2.5 text-xs font-medium">
          {testResult}
        </div>
      )}

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Routine & Exam Profile */}
        <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 space-y-3">
          <h3 className="font-bold text-base">Routine, Exam & PET Profile</h3>
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div className="flex flex-col gap-1">
              <label htmlFor="s_exam" className="font-medium">Exam Date</label>
              <input
                id="s_exam"
                type="date"
                value={profile.exam_date}
                onChange={(e) => setProfile({ ...profile, exam_date: e.target.value })}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="s_study" className="font-medium">Daily Study (min)</label>
              <input
                id="s_study"
                type="number"
                value={profile.daily_study_minutes}
                onChange={(e) => setProfile({ ...profile, daily_study_minutes: Number(e.target.value) })}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="s_pt" className="font-medium">Daily PT (min)</label>
              <input
                id="s_pt"
                type="number"
                value={profile.daily_pt_minutes}
                onChange={(e) => setProfile({ ...profile, daily_pt_minutes: Number(e.target.value) })}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="s_pet" className="font-medium">PET Category</label>
              <select
                id="s_pet"
                value={profile.pet_category}
                onChange={(e) => setProfile({ ...profile, pet_category: e.target.value })}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              >
                <option value="male">Male PET Standards</option>
                <option value="female">Female PET Standards</option>
              </select>
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="s_wake" className="font-medium">Wake Time</label>
              <input
                id="s_wake"
                type="time"
                value={profile.wake_time}
                onChange={(e) => setProfile({ ...profile, wake_time: e.target.value })}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="s_sleep" className="font-medium">Sleep Target</label>
              <input
                id="s_sleep"
                type="time"
                value={profile.sleep_time}
                onChange={(e) => setProfile({ ...profile, sleep_time: e.target.value })}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="s_wstart" className="font-medium">Work/College Start</label>
              <input
                id="s_wstart"
                type="time"
                value={profile.work_start}
                onChange={(e) => setProfile({ ...profile, work_start: e.target.value })}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="s_wend" className="font-medium">Work/College End</label>
              <input
                id="s_wend"
                type="time"
                value={profile.work_end}
                onChange={(e) => setProfile({ ...profile, work_end: e.target.value })}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
          </div>

          <label className="flex items-center gap-2 text-xs pt-2 cursor-pointer">
            <input
              type="checkbox"
              checked={profile.require_human_approval}
              onChange={(e) => setProfile({ ...profile, require_human_approval: e.target.checked })}
            />
            Require human approval before AI agents overwrite today&apos;s timetable
          </label>
        </section>

        {/* LLM Providers */}
        <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-base flex items-center gap-2">
              <Cpu className="w-4 h-4 text-purple-500" /> AI Model Provider (Gemini + Ollama + Fallback)
            </h3>
            <button
              type="button"
              onClick={() => runTest("llm")}
              className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline cursor-pointer"
            >
              Test Connection
            </button>
          </div>
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div className="flex flex-col gap-1">
              <label htmlFor="s_prov" className="font-medium">Primary Provider</label>
              <select
                id="s_prov"
                value={profile.llm_provider}
                onChange={(e) => setProfile({ ...profile, llm_provider: e.target.value })}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              >
                <option value="gemini">Google Gemini API</option>
                <option value="ollama">Ollama (Cloud or Local)</option>
                <option value="openai">OpenAI API</option>
                <option value="anthropic">Anthropic Claude</option>
                <option value="offline">Offline Deterministic Engine</option>
              </select>
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="s_model" className="font-medium">Cloud Model ID (Gemini/OpenAI/Claude)</label>
              <input
                id="s_model"
                type="text"
                value={profile.llm_model}
                onChange={(e) => setProfile({ ...profile, llm_model: e.target.value })}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="s_gemkey" className="font-medium">
                Gemini API Key {profile.masked_api_keys.gemini ? `(${profile.masked_api_keys.gemini})` : ""}
              </label>
              <input
                id="s_gemkey"
                type="password"
                placeholder="Paste AIza... to update"
                value={geminiKey}
                onChange={(e) => setGeminiKey(e.target.value)}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="s_ollkey" className="font-medium">
                Ollama API Key {profile.masked_api_keys.ollama ? `(${profile.masked_api_keys.ollama})` : ""}
              </label>
              <input
                id="s_ollkey"
                type="password"
                placeholder="Paste Ollama Cloud API key"
                value={ollamaKey}
                onChange={(e) => setOllamaKey(e.target.value)}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="s_ollurl" className="font-medium">Ollama URL (use https://ollama.com for Cloud)</label>
              <input
                id="s_ollurl"
                type="text"
                value={profile.ollama_base_url}
                onChange={(e) => setProfile({ ...profile, ollama_base_url: e.target.value })}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="s_ollmodel" className="font-medium">Ollama Model</label>
              <input
                id="s_ollmodel"
                type="text"
                placeholder="e.g. gemma4:31b or llama3.1"
                value={profile.ollama_model}
                onChange={(e) => setProfile({ ...profile, ollama_model: e.target.value })}
                className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-2 text-sm"
              />
            </div>
          </div>
        </section>

        {/* Notifications & Calendar */}
        <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 space-y-3">
          <h3 className="font-bold text-base flex items-center gap-2">
            <BellRing className="w-4 h-4 text-amber-500" /> Notifications & Calendar Sync
          </h3>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={requestBrowserPush}
              className="rounded-lg border border-[var(--border-subtle)] px-3 py-1.5 text-xs font-semibold cursor-pointer"
            >
              Enable Browser Push Notifications
            </button>
            <button
              type="button"
              onClick={() => downloadIcsCalendar()}
              className="rounded-lg border border-[var(--border-subtle)] px-3 py-1.5 text-xs font-semibold cursor-pointer"
            >
              Download .ICS Feed (Google/Apple Cal)
            </button>
            <button
              type="button"
              onClick={() => runTest("google_calendar")}
              className="rounded-lg border border-[var(--border-subtle)] px-3 py-1.5 text-xs font-semibold cursor-pointer"
            >
              Check Google OAuth Status
            </button>
          </div>
          <div className="grid sm:grid-cols-2 gap-3 text-xs pt-2">
            <div className="space-y-1.5">
              <label className="flex items-center gap-1.5 font-semibold cursor-pointer">
                <input
                  type="checkbox"
                  checked={emailEnabled}
                  onChange={(e) => setEmailEnabled(e.target.checked)}
                />
                Email Reminders (SMTP in .env)
              </label>
              <input
                type="email"
                placeholder="Recipient email"
                value={emailTo}
                onChange={(e) => setEmailTo(e.target.value)}
                className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-1.5"
              />
              <button type="button" onClick={() => runTest("smtp")} className="text-blue-500 underline cursor-pointer">
                Test SMTP Email
              </button>
            </div>
            <div className="space-y-1.5">
              <label className="flex items-center gap-1.5 font-semibold cursor-pointer">
                <input
                  type="checkbox"
                  checked={tgEnabled}
                  onChange={(e) => setTgEnabled(e.target.checked)}
                />
                Telegram Bot Alerts
              </label>
              <input
                type="text"
                placeholder="Telegram Chat ID"
                value={tgChatId}
                onChange={(e) => setTgChatId(e.target.value)}
                className="w-full rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-3 py-1.5"
              />
              <button type="button" onClick={() => runTest("telegram")} className="text-blue-500 underline cursor-pointer">
                Test Telegram Bot
              </button>
            </div>
          </div>
        </section>

        {/* Data Governance */}
        <section className="rounded-2xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 space-y-3">
          <h3 className="font-bold text-base flex items-center gap-2">
            <CheckCircle className="w-4 h-4 text-emerald-500" /> Sample Demo Data Management
          </h3>
          <p className="text-xs text-[var(--text-muted)]">
            Initial demo records are strictly separated using <code>is_sample=true</code>. Once you have explored the
            system, clear sample records in one click to track purely your own progress.
          </p>
          <button
            type="button"
            onClick={clearSamples}
            className="inline-flex items-center gap-1.5 rounded-xl border border-rose-500/50 text-rose-500 hover:bg-rose-500/10 text-xs font-semibold px-4 py-2 cursor-pointer"
          >
            <Trash2 className="w-3.5 h-3.5" /> Clear Sample Demo Data
          </button>
        </section>
      </div>
    </form>
  );
}
