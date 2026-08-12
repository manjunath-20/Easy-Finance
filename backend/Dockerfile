FROM python:3.12-slim

# IMPORTANT: this WORKDIR must be /app/backend, not /app.
# backend/app/config.py computes BASE_DIR as three parents up from itself
# (backend/app/config.py -> backend/app -> backend -> BASE_DIR), matching
# the local layout where backend/ sits inside the FinanceLedger/ project
# root. Keeping that same one-level nesting here means BASE_DIR resolves
# to /app in the container, and database/receipts/backups/exports/logs
# all land at predictable, mountable paths like /app/database.
WORKDIR /app/backend

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# docker_entrypoint.py auto-creates the admin login (idempotent, safe on
# every restart) before starting the server -- no manual seed step needed.
CMD ["python", "docker_entrypoint.py"]
