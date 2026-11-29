# Smart Wake Agent

An autonomous LLM-powered alarm assistant that monitors noisy student group chats, detects verified class cancellations or reschedules, checks live weather forecasts, and dynamically recalculates your morning wake-up time via Telegram.

## Architecture

```text
Telegram Chat Message (aiogram 3)
        │
        ▼
┌───────────────────────────────┐
│   LLM Structured Parser       │  ──► Gemini API (Multi-Model Fallback Router)
│   (Pydantic Schema Contract)  │      • action: cancel | reschedule | flag_ambiguous | ignore
└───────────────┬───────────────┘      • verbatim evidence_quote + confidence score
                │
                ▼
┌───────────────────────────────┐
│   Deterministic Guardrails    │  ──► • Ignores low-confidence & ambiguous messages
│   & Schedule State Machine    │      • Shifts target class only on high-confidence updates
└───────────────┬───────────────┘
                │
                ▼
┌───────────────────────────────┐
│   Weather-Aware Buffer        │  ──► Open-Meteo API (2-hour pre-class window)
│   (Graceful Degradation)      │      • Adds +20 min commute buffer on rain/snow/storms
└───────────────┬───────────────┘
                │
                ▼
       Updated Alarm Time
```

## Key Engineering Highlights 

- **Strict Structured Outputs (`Pydantic`):** Enforces a deterministic JSON schema (`AgentAction`) on LLM responses, eliminating free-text parsing errors.
- **Anti-Hallucination Guardrails:** Requires verbatim `evidence_quote` extraction and explicit `confidence` thresholds (`high` required for state mutations); ambiguous messages (`flag_ambiguous`) trigger safe fallbacks rather than false cancellations.
- **Multi-Model Fallback & Timeout Routing:** Configured with strict 10-second HTTP timeouts and automatic failover across `gemini-3.5-flash-lite`, `gemini-3.5-flash`, and `gemini-3.7-flash` to handle upstream `503` spikes gracefully.
- **Resilient Weather Integration:** Queries live hourly WMO weather codes via Open-Meteo with safe fallback defaults if external weather endpoints time out.

## Quick Start

1. **Clone the repository and create a virtual environment:**
   ```bash
   git clone https://github.com/andrey-kurelenkov/smart-wake-agent
   cd smart-wake-agent
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
   Fill in your `GEMINI_API_KEY` (from Google AI Studio) and `TELEGRAM_BOT_TOKEN` (from `@BotFather`).

4. **Run the Telegram bot:**
   ```bash
   python my_bot.py
   ```
