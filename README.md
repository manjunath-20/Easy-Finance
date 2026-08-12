# Easy-Finance — Backend (Phase 1–2)

A desktop finance management system for small money-lending businesses.
This delivery is the **Python backend**: FastAPI + SQLAlchemy + SQLite,
built around an **event-sourced ledger** so every action is auditable and
no financial record is ever silently lost.

## What's implemented

- **Auth** — JWT login, bcrypt password hashing, single-admin bootstrap,
  role checks (admin / staff / accountant) ready for Phase 2 multi-user.
- **Customers** — full CRUD, search (name/phone/aadhaar/village/code),
  soft-delete (a customer with history is never hard-deleted).
- **Loans** — CRUD with all 5 interest types from the spec: `simple`,
  `monthly`, `flat`, `compound`, `interest_free`, plus penalty-on-overdue.
- **Payments** — receive payment with automatic allocation across
  penalty → interest → principal; payments are **never deleted**, only
  reversed (`is_reversed` flag), matching the "no payment is ever deleted"
  requirement. Loans auto-close when fully paid, auto-reopen on reversal.
- **Balance engine** (`app/services/interest_engine.py`) — pure, unit-testable
  functions computing interest/penalty/outstanding as of any date.
- **PDF receipts** (`app/services/receipt_pdf.py`) — generates a printable
  half-page receipt for any payment (company letterhead, customer + loan
  details, amount breakdown, outstanding balance, signature line). Prints
  a diagonal "REVERSED" watermark if the payment was later reversed.
  Available via `GET /api/payments/{id}/receipt` and a "Print receipt"
  button on the loan detail page in the frontend.
- **Event ledger** (`app/services/ledger.py` + `models.Event`) — every
  mutating action (`customer.created`, `loan.created`, `payment.received`,
  `payment.reversed`, `loan.closed`, `user.login`, ...) is written as an
  immutable, timestamped, user-attributed row. This is the audit log and
  the foundation for "what did this loan look like on date X" queries.
- **Dashboard summary** endpoint — totals, today's/week's due, overdue
  customers, interest earned, collection rate.

## Frontend (React + Tailwind + React Router + React Query)

A working desktop-style web app in `frontend/`, covering the core daily
workflow: login, dashboard, customers (list/search/add/profile), loans
(create with all 5 interest types, live balance calculation), payments
(receive with automatic penalty→interest→principal allocation, reverse,
print receipt), and a read-only audit log view.

**Design direction:** a working ledger book rather than a generic SaaS
dashboard — warm register-paper background, deep bottle-green sidebar,
a serif display face for headings, tabular monospace figures so columns
of money actually line up, and a rotated "stamp" badge for loan/payment
status as the one recognizable signature element throughout.

### Running it

```bash
cd frontend
npm install
npm run dev
```

Opens at `http://localhost:5173`. It expects the backend running at
`http://127.0.0.1:8000/api` by default — start the backend first (see
above). To point at a different backend URL, copy `.env.example` to
`.env` and edit `VITE_API_URL`.

Log in with the admin account you created via `/api/auth/bootstrap`.

### Frontend layout

```
frontend/src/
  api/           # axios client (JWT attach + 401 redirect) + per-resource calls
  context/        # AuthContext — login/logout/current user
  components/     # Layout (sidebar), Modal, Card, Form fields, Stamp badge
  pages/           # Login, Dashboard, Customers, CustomerDetail, Loans,
                     LoanDetail (balance + receive/reverse payment), AuditLog
  lib/format.js    # currency/date formatting, shared label maps
```

## Running it with Docker (recommended — truly zero manual steps)

No Python or Node.js installation needed on the machine that runs it —
just Docker. This is the easiest, most reliable way to actually run the
app day to day, including on Windows.

### On Windows, the whole thing is two double-clicks

1. **Install Docker Desktop** once: https://www.docker.com/products/docker-desktop/
   (during setup it may ask to enable WSL2 — accept that, it's normal).
2. **Double-click `Start Easy-Finance.bat`** in the project folder. First
   run takes a few minutes (builds everything); every run after that is
   fast. It automatically opens `http://localhost` in your browser when
   ready.
3. **Log in** with `Manjunath` / `Manju#123` — this account is created
   automatically the very first time the backend starts, no separate
   setup command needed.
4. **Double-click `Stop Easy-Finance.bat`** when done. Your data is safe
   either way — it's stored in real folders on disk (`database/`,
   `receipts/`, etc.), not locked inside the container.

That's the entire workflow going forward: start the app, use it, stop it,
same as any other desktop program — just via a `.bat` file instead of an
`.exe`, since that sidesteps the whole native-Windows-build toolchain
entirely.

### On Mac/Linux, or if you'd rather use the terminal on Windows

```bash
docker compose up -d --build   # first time: builds; after that: starts fast
```
Then open `http://localhost`. Login is auto-created on first backend
startup, same as above. Stop with `docker compose down`.

**Updating after code changes:** `docker compose up -d --build` again (or
just re-run `Start Easy-Finance.bat`, it does the same thing).

**Changing the default password:** `backend/seed_admin.py` only runs once
(it's a no-op if a user already exists), so change the password via:
```bash
docker compose exec backend python reset_password.py Manjunath your-new-password
```

**On a home network:** since it's `http://localhost`, it's only reachable
from the machine running Docker. If your dad wants to reach it from
another device (e.g. a tablet in the shop), replace `localhost` with that
machine's local IP address (e.g. `http://192.168.1.42`) — everyone on the
same Wi-Fi can then reach it, since the ports are published on all
interfaces by default.

## Desktop app (Tauri) — building the real `.exe` (alternative, more fragile)

`frontend/src-tauri/` wraps the React app in a native desktop shell using
Tauri v1. On startup it launches the Python backend as a background
process, waits for it to come up, then opens a window loading the app —
this is the `Easy-Finance.exe` from the original spec.

**Why v1 and not v2:** Tauri v2 needs a newer Rust compiler than what's
commonly preinstalled. v1 is fully stable, well-supported, and produces
the same end result — a native installer/executable — with fewer moving
parts to set up.

**Current limitation:** the packaged app still expects **Python 3.10+ with
`backend/requirements.txt` installed** on the machine running it — it
launches the backend as a subprocess rather than bundling a standalone
Python. This is the simplest correct v1; a future improvement is freezing
the backend with PyInstaller and bundling that as a Tauri "sidecar" binary,
removing the Python dependency entirely for end users.

### Building it via GitHub Actions (recommended — no local setup at all)

`.github/workflows/build-windows.yml` builds the real Windows installer on
GitHub's own Windows machines. You don't need Rust, Visual Studio, or
anything else installed locally — just push the code.

1. **Create a new repo on GitHub** (github.com → New repository). Doesn't
   need to be public.

2. **Push this project to it:**
   ```bash
   cd Easy-Finance
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git push -u origin main
   ```

3. **Watch it build:** go to your repo on GitHub → the **Actions** tab.
   You should see "Build Windows installer" running (pushing to `main`
   triggers it automatically). It takes roughly 10–15 minutes the first
   time.

4. **Download the installer:** once it finishes (green checkmark), click
   into that workflow run → scroll to **Artifacts** →
   `EasyFinance-windows-installer`. That's a `.msi`/`.exe` installer,
   built for real on a real Windows machine — download and run it.

If it ever goes red (fails), click into the failed step to see the exact
error and send it my way — from there it's a fast, ordinary fix, not a
platform-mismatch problem like building on Linux was.

### Building it on your own Windows machine (alternative)

Same result as the GitHub Actions build above, run locally instead — useful
if you want to iterate faster than pushing to GitHub each time.

1. **Install prerequisites** (one-time):
   - [Rust](https://rustup.rs) — installs `rustc` + `cargo`
   - [Node.js](https://nodejs.org) (18+)
   - **Microsoft C++ Build Tools** — via [Visual Studio Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/), select "Desktop development with C++"
   - **WebView2 Runtime** — already preinstalled on Windows 10/11; Tauri prompts to install it if missing
   - Python 3.10+ (for the bundled backend to run)

2. **Build:**
   ```powershell
   cd frontend
   npm install
   npm run tauri build
   ```
   This runs `beforeBuildCommand` automatically, which builds the frontend
   *and* copies `backend/` into `src-tauri/backend/` — Tauri's bundler can
   only package resources that live inside `src-tauri/`, so this copy step
   (`scripts/copy-backend.js`) bridges that. You don't need to run it
   manually; `tauri build`/`tauri dev` trigger it for you.

3. **Find the output:** `frontend/src-tauri/target/release/bundle/` contains
   an `.msi` installer (and/or `nsis/*.exe` setup file depending on config).
   That installer is what you hand to your dad — running it installs
   Easy-Finance with a desktop shortcut, no terminal required
   afterward (Python + backend deps still need to be installed once,
   per the limitation above).

4. **Icon/branding:** already set up in `src-tauri/icons/` (ledger-green
   with a book mark, matching the app's visual identity) and
   `src-tauri/tauri.conf.json`.

### What was verified in this build environment

This sandbox runs Ubuntu with an older Rust toolchain, which doesn't have
a matching webkit2gtk package available for a *Linux* build — that only
affects Linux, not Windows, and isn't something you'll hit building
natively on Windows. What *is* already done and checked in:

- A full `Cargo.lock` with the entire dependency tree resolved and pinned
  to versions that compile cleanly (several transitive dependencies had
  drifted to require newer Rust than various environments ship with —
  this lockfile avoids that entirely, on any platform).
- `src-tauri/main.rs`, `Cargo.toml`, and `tauri.conf.json` fully written
  and structurally validated (dependency resolution + most of the actual
  compilation succeeded before hitting the Linux-only system library gap).

Running `npm run tauri build` on Windows should proceed straight through
without hitting anything seen here.

## Not yet built (next steps)

- Settings page (change password, add staff/accountant users, business info/logo used on receipts — currently set via env vars in config.py)
- Excel/CSV export
- Documents (file upload) storage wiring
- Scheduled backups, due-date notifications
- AI assistant / risk analysis / voice entry / OCR (Phase 6)

## Running the backend manually (without Docker)

Useful for development, or if you'd rather not use Docker.

```bash
cd backend
pip install -r requirements.txt      # add --break-system-packages on some Linux setups
python3 -m uvicorn app.main:app --reload
# or just: ./run.sh
```

The API comes up at `http://127.0.0.1:8000`, interactive docs at
`http://127.0.0.1:8000/docs`.

### First-time setup

**Easiest way — seed a default admin:**
```bash
cd backend
python3 seed_admin.py
```
Creates username `Manjunath` / password `Manju#123`. Only works once (does
nothing if any user already exists) — safe to leave in `run.sh` or run
anytime to check.

**If you forget the password later:**
```bash
cd backend
python3 reset_password.py Manjunath your-new-password
```

**Manual alternative (via API docs):**
```bash
curl -X POST http://127.0.0.1:8000/api/auth/bootstrap \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"choose-a-real-password","full_name":"Your Name"}'
```

### Smoke test

`backend/smoke_test.py` exercises the whole flow (bootstrap → login →
customer → loan → payment → balance → reversal → dashboard → audit log)
against an in-memory test client — no server needed:

```bash
cd backend
python3 smoke_test.py
```

## Project layout

```
Easy-Finance/
  backend/
    app/
      main.py              # FastAPI app + router registration
      config.py             # settings (DB path, secret key, folders)
      database.py           # SQLAlchemy engine/session
      models.py             # ORM models incl. the Event ledger table
      schemas.py             # Pydantic request/response models
      security.py            # JWT + password hashing + role guards
      services/
        interest_engine.py   # pure interest/penalty/balance calculations
        ledger.py              # writes to the immutable event log
        numbering.py           # CUST-0001 / LN-2026-0001 / RCT-2026-0001 codes
      routers/
        auth.py, customers.py, loans.py, payments.py, dashboard.py, events.py
    requirements.txt
    run.sh
    smoke_test.py
  database/     -> finance.db lives here (created on first run)
  backups/      -> nightly finance_YYYY_MM_DD.db snapshots go here
  receipts/     -> generated PDF receipts
  exports/      -> Excel/CSV/PDF report exports
  logs/
  config/
```

## Design notes worth knowing about

**Interest types.** `monthly` is the common small-lender scheme where the
quoted rate is "% per month" rather than per annum — the `interest_rate`
field is interpreted per-scheme (see docstring in `interest_engine.py`).
`flat` interest is computed on the *original* principal across the full
scheduled term and doesn't reduce as principal is repaid, which is how
flat-rate lending is actually priced.

**Payment allocation order** is penalty → interest → principal, the
standard order for lending so outstanding principal (and therefore future
interest) stays accurate even with partial payments.

**Why event-sourcing here specifically.** Money-lending records are the
kind of data where "we're not sure what happened" is not an acceptable
answer during an audit or a dispute with a customer. Every table also
keeps "current state" columns (so normal queries stay fast and simple) —
the event table is additive, not a replacement for the relational schema.
