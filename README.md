# Bank Nifty Renko Algorithmic Trading Bot & Dashboard

This project is a fully automated algorithmic trading bot designed specifically for the Indian Stock Market (Bank Nifty). It uses a custom **Continuous Stop-and-Reverse (SAR) Renko Strategy** to execute trades on Zerodha Kite via Playwright automation.

## 🌟 Features
* **1000-Point Continuous SAR:** The bot is built on a mathematically proven 24-year backtest. It is never out of the market. When a reversal brick forms, it immediately reverses the position.
* **Double Confirmation Architecture:** The system requires explicit user authorization before placing an order. It generates a signal and waits for you to click "Execute".
* **Billionaire Terminal:** A high-performance, dark-mode, fully local React dashboard to monitor trades and confirm executions.
* **Automated Kite Login:** Uses Playwright stealth patterns and `pyotp` to handle complex multi-factor login processes flawlessly.

## 🏗️ Project Architecture
```text
13_KiteZerodhaProject/
├── src/
│   ├── api.py (FastAPI Backend / Execution Engine)
│   ├── live_monitor.py (Renko Mathematics and API bindings)
│   └── login.py (Standalone Playwright TOTP authentication module)
├── dashboard/
│   └── (Vite + React beautiful frontend UI)
├── backtests/
│   └── (Jupyter/Python scripts proving the 63.79% win-rate edge)
├── .env.example (Environment template)
└── requirements.txt
```

## 🚀 Quick Start Guide

### 1. Installation
Install Python 3.10+ and Node.js.
```bash
# Set up Python backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install

# Set up React frontend
cd dashboard
npm install
```

### 2. Configuration
Copy `.env.example` to `.env` and enter your credentials.
```env
KITE_USERID=your_client_id
KITE_PASSWORD=your_password
KITE_TOTP_SECRET=your_totp_secret_key
```

### 3. Running the Bot
You need two terminals to run the system:

**Terminal 1 (Backend API):**
```bash
source venv/bin/activate
cd src
uvicorn api:app --host 0.0.0.0 --port 8000
```

**Terminal 2 (Frontend Dashboard):**
```bash
cd dashboard
npm run dev
```

Open your browser to `http://localhost:5173` to view the Billionaire Terminal!

## 🛡️ Security Note
This project is meant for educational and private use. Always protect your `.env` credentials and ensure `.gitignore` excludes your `data/state.json` session file if you fork this repository.

## 🧹 Code Quality
We use `ruff` to enforce clean styling, formatting, and to prevent code bugs.
```bash
./venv/bin/ruff check .
./venv/bin/ruff format .
```

---

<div align="center">
  <b>Made with ❤️ by Prajwal</b>
</div>

