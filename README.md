# SMART AGRI v1.0 — Autonomous Agriculture Intelligence System

**Tagline:** *Monitor. Think. Decide. Act.*

SMART AGRI is a full-stack autonomous farm management system featuring a **React Native / Expo (TypeScript)** mobile application, a **Python FastAPI** backend with WebSocket live updates, a **7-Step Central Autonomous AI Engine**, a **Virtual Farm Simulator**, and a **PostgreSQL / Supabase** schema.

---

## Project Structure

```text
smart-agri/
├── mobile/                  # React Native + Expo + TypeScript mobile app
│   ├── App.tsx              # 5-tab navigation + Floating AI Assistant
│   ├── components/          # SmartAgriLogo SVG, GlassCard, MiniLineChart, AssistantModal
│   ├── screens/             # Onboarding, Home, AIControl, FarmModules, Security, Account
│   ├── services/            # Typed REST API client
│   └── theme/               # Dark forest/emerald palette & EN/TE/HI translations
├── backend/                 # Python FastAPI backend
│   ├── app/
│   │   ├── ai_engine/       # 7-step Central Autonomous AI Engine + AI Assistant
│   │   ├── api/             # REST routes, JWT auth, WebSocket manager
│   │   ├── automation/      # Configurable rules with hysteresis & cooldowns
│   │   ├── database/        # SQLAlchemy models, PostgreSQL schema.sql, seed.py
│   │   ├── devices/         # ESP32 MQTT-ready bridge & Weather service
│   │   └── simulator/       # Virtual Farm Simulator
│   └── tests/               # Pytest automated test suite
├── documentation/
│   └── HARDWARE_INTEGRATION.md
└── .env.example
```

---

## Quick Start

### 1. Backend (Python FastAPI)
```bash
cd smart-agri/backend
python -m venv .venv
# Windows:
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Run automated tests:
```bash
python -m pytest -v
```

### 2. Mobile App (Expo / React Native)
```bash
cd smart-agri/mobile
npm install
npm run typecheck
npx expo start
```

### 3. Environment Variables
Copy `.env.example` to `.env` and configure `DATABASE_URL` (Supabase/PostgreSQL), `WEATHER_API_KEY`, and `MQTT_BROKER_HOST` when connecting real external services.
