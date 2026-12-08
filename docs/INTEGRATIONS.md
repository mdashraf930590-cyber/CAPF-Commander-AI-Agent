# Optional Integrations Setup Guide

CAPF COMMANDER never claims an integration is active without testing it. All integrations are optional and configurable.

## 1. Google Gemini API & Local Ollama
- **Gemini:** Obtain an API key from Google AI Studio and either set `GEMINI_API_KEY` in `.env` or paste it inside **Settings & AI -> Gemini API Key**, then click **Test Connection**.
- **Local Ollama:** Run `ollama serve` and `ollama pull llama3.1`. Select `Local Ollama` in Settings and click **Test Connection**.
- **Offline Fallback:** If neither key nor Ollama is reachable, the deterministic CAPF Tutor & Evaluator remains active automatically.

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
