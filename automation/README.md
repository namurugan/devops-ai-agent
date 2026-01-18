# Automation (Selenium + Pytest)

This project contains a **UI regression suite** for the _Task Management_ part of the app.

It uses **Python, Selenium, and pytest** to exercise the existing frontend UI in `frontend/`.

## Prerequisites

- Python 3.10+ installed and on PATH
- Google Chrome (or Chromium) installed
- Backend, build, and docker services running so the UI works:
  - Task API on `http://localhost:8000`
  - Build API on `http://localhost:8001`
  - Docker API on `http://localhost:8003`
  - Frontend running on `http://localhost:5173` (default Vite dev server)

Selenium 4 uses Selenium Manager to resolve the browser driver automatically, so you typically **do not need to download chromedriver manually**.

## Setup

```bash
cd automation
python -m venv .venv
.venv\Scripts\activate  # On Windows
pip install -r requirements.txt
```

Optionally set the frontend URL (defaults to `http://localhost:5173` if not set):

```bash
set FRONTEND_URL=http://localhost:5173
```

## Running tests

From the `automation` folder:

```bash
pytest
```

This runs the Task Management UI positive and negative regression tests.

