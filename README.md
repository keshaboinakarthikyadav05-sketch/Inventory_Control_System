<div align="center">

# Inventory Control System (AuraStock)

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0%2B-000000?style=flat-square&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![SQLite](https://img.shields.io/badge/SQLite-Embedded_DB-003B57?style=flat-square&logo=sqlite&logoColor=white)](https://www.sqlite.org/)

**A modular Python inventory, POS billing, low-stock alerting, and demand-velocity forecasting application backed by SQLite — featuring CLI, Tkinter GUI, and Flask REST API interfaces.**

</div>

---

## Project Objectives

- Practice modular **Python Object-Oriented & functional design** separating database access, authentication, inventory CRUD, billing, alerts, and analytics.
- Provide multiple interfaces over a shared SQLite database (`inventory.db`): a command-line menu (`main.py`), a Tkinter desktop GUI (`gui.py`), and a Flask REST API (`server.py`).
- Deliver actionable stock runway estimates and restock recommendations using historical transaction velocity.

---

## Actual Implemented Features

- **User Management (`auth.py`)**: Register users with roles (`Cashier` / `Admin`), authenticate credentials, and list registered users.
- **Inventory Management (`inventory.py`)**: Add, view, update, delete, and adjust item quantities with SKU, category, price, and minimum stock threshold fields.
- **POS Billing & Transactions (`billing.py`)**: Single-item sales and multi-item cart checkout with automatic stock deduction, receipt IDs, discounts/tax calculation, and transaction history search.
- **Low-Stock Alerts (`alerts.py`)**: Identifies items at or below their threshold and supports quick restocking.
- **Demand & Runway Forecasting (`ml_forecast.py`)**: Computes 14-day average daily sales velocity, estimated days of stock remaining (*runway*), 30-day projected demand, urgency/risk rating (`Stockout`, `Critical`, `Warning`, `Moderate`, `Healthy`), recommended reorder quantities, and surge simulation (`0.5×`, `1.5×`, `2.0×`, etc.).
  > *Honest note:* Despite the filename `ml_forecast.py`, the current implementation uses **statistical run-rate / moving-average heuristics**, not a trained machine-learning model.
- **REST API & CSV Export (`server.py`)**: Endpoints under `/api/auth/*`, `/api/inventory/*`, `/api/billing/*`, `/api/alerts/*`, `/api/analytics/*`, and `/api/export/csv`.
- **Database Seeding (`database.py`)**: Auto-creates normalized `users`, `items`, and `transactions` tables and optionally seeds 12 demo items and 14 days of synthetic sales history.

---

## Architecture

```mermaid
flowchart TB
    CLI["main.py<br/>CLI Interface"] --> Core
    GUI["gui.py<br/>Tkinter Desktop GUI"] --> Core
    API["server.py<br/>Flask REST API"] --> Core

    subgraph Core["Modular Python Core"]
        AUTH["auth.py"]
        INV["inventory.py"]
        BILL["billing.py"]
        ALT["alerts.py"]
        FC["ml_forecast.py<br/>(14-day Run-Rate)"]
    end

    Core --> DB[("inventory.db<br/>SQLite")]
```

---

## Project Structure

```text
Inventory_Control_System/
├── alerts.py          # Low-stock detection & quick restock helpers
├── auth.py            # User registration & login helpers
├── billing.py         # Sales, cart checkout, and transaction history
├── database.py        # SQLite connection, schema init, and demo seeding
├── gui.py             # Tkinter desktop interface
├── inventory.db       # Local SQLite database file (demo data)
├── inventory.py       # Inventory CRUD & stock adjustment helpers
├── main.py            # Interactive CLI entrypoint
├── ml_forecast.py     # 14-day sales velocity, runway & surge forecasting
├── requirements.txt   # Python dependencies (Flask>=3.0.0)
├── server.py          # Flask REST API server & CSV export
├── test_server.py     # API test script
└── README.md
```

---

## Technology Stack

- **Language:** Python 3.10+
- **Web API:** Flask 3.0+
- **Database:** SQLite (`sqlite3` standard library)
- **Desktop GUI:** Tkinter (`tkinter` standard library)

---

## Installation & Execution

### Prerequisites
- **Python 3.10+** (with Tkinter installed if launching `gui.py`)

### 1. Clone & Install
```bash
git clone https://github.com/keshaboinakarthikyadav05-sketch/Inventory_Control_System.git
cd Inventory_Control_System
pip install -r requirements.txt
```

### 2. Run the CLI Application
```bash
python main.py
```

### 3. Run the Desktop GUI
```bash
python gui.py
```

### 4. Run the Flask REST API Server
```bash
python server.py
```
The API listens on `http://127.0.0.1:5000`. Debug mode defaults to **off**; set `FLASK_DEBUG=true` only for local development.

Example API checks:
```bash
curl http://127.0.0.1:5000/api/inventory
curl http://127.0.0.1:5000/api/analytics/kpis
curl http://127.0.0.1:5000/api/analytics/forecast
```

---

## Troubleshooting

- **`TemplateNotFound: index.html` at `GET /`**: `server.py` defines a root page route (`/`), but no `templates/index.html` or `static/` frontend directory is currently committed. All `/api/*` JSON endpoints work normally.
- **Database locked errors**: Avoid writing concurrently from `main.py`, `gui.py`, and `server.py` at the same time on the same SQLite file.
- **Missing `tkinter` on Linux**: Install the OS package (e.g., `sudo apt-get install python3-tk`).

---

## Known Security & Engineering Limitations *(Local Demo Only)*

This repository is an early learning/demo project and should **not** be deployed publicly to production without addressing the following:

1. `auth.py` currently uses unsalted SHA-256 hashing; production systems should use **Argon2id** or **bcrypt**.
2. `database.py` seeds a default local `admin` / `admin123` account if missing.
3. `server.py` API routes do not yet enforce session/JWT authentication or role-based access control (including `POST /api/inventory/seed` and `GET /api/auth/users`).
4. `inventory.db` is currently committed for convenience; production repos should keep runtime databases in `.gitignore`.
5. `main.py` checks `if user:` on a string message returned by `login_user()`, so failed CLI logins currently evaluate truthy.

---

## Future Improvements

- Replace unsalted SHA-256 with **Argon2id** / **bcrypt** and remove the hardcoded default admin seed.
- Add JWT/session authentication and RBAC middleware to `server.py`.
- Fix `login_user()` return contract in `auth.py` / `main.py` and add unit tests with `pytest`.
- Remove `inventory.db` from version control and initialize via CLI seed command.
- Replace the 14-day moving-average heuristic with true time-series ML forecasting (e.g., Prophet / scikit-learn / XGBoost) once larger sales histories exist.
- Add a clean HTML dashboard under `templates/` and `static/` or a React frontend.

---

## Author

**Keshaboina Karthik** — [GitHub](https://github.com/keshaboinakarthikyadav05-sketch) · [LinkedIn](https://www.linkedin.com/in/keshaboina-karthik-yadav-200510o)
