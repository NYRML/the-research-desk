# SETUP.md — Cross-Platform Setup Guide

This guide allows any teammate on **macOS**, **Windows**, or **Linux** to clone and run **The Research Desk** from scratch.

## 1. Prerequisites
- **Python 3.12** (`python3.12 --version`)
- **Node.js 20+ & npm** (`node --version`, `npm --version`)
- **Git**

## 2. Clone & Environment Configuration
```bash
git clone https://github.com/NYRML/the-research-desk.git
cd the-research-desk
cp .env.example .env
```
By default, `DEMO_MODE=true` and `LLM_PROVIDER=mock` are enabled so the app runs without API keys.
To use live Gemini or OpenRouter, set `LLM_PROVIDER=gemini` (or `openrouter`), `LLM_MODEL`, and the corresponding API key in `.env`. Never commit `.env`.

## 3. Backend Setup & Launch
```bash
cd backend
python3.12 -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows (PowerShell):
# .venv\Scripts\Activate.ps1

pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## 4. Frontend Setup & Launch
In a second terminal from the repository root:
```bash
cd frontend
npm install
npm run dev
```
Open `http://127.0.0.1:5173`.

## 5. Running Tests
```bash
backend/.venv/bin/pytest -c backend/pyproject.toml backend/tests -v
```
