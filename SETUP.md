# SETUP.md — Cross-Platform Setup Guide

This guide allows any teammate on **macOS**, **Windows**, or **Linux** to clone and run **The Research Desk** from scratch without copying `venv` or `node_modules`.

## 1. Prerequisites
- **Python 3.12** (recommended; verify with `python3.12 --version` or `python --version`)
- **Node.js 20+ & npm** (verify with `node --version` and `npm --version`)
- **Git**

### macOS (Apple Silicon / Homebrew)
```bash
brew install python@3.12 node git
```

## 2. Clone & Environment Configuration
```bash
git clone <repo-url>
cd "ese agentic"
cp .env.example .env
```
By default, `DEMO_MODE=true` and `LLM_PROVIDER=mock` are enabled so the app runs without API keys.

## 3. Backend Setup (Milestone 1+)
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

## 4. Frontend Setup (Milestone 1+)
```bash
cd frontend
npm install
npm run dev
```

## 5. Running Tests
```bash
# Backend tests
cd backend
source .venv/bin/activate
pytest
```
