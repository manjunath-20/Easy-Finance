"""
Docker container entrypoint.

Runs the (idempotent) admin-seeding step automatically on every container
start, then starts the actual server. This is what makes the Docker
deployment truly "just works" -- no separate `docker compose exec ...
python seed_admin.py` step required after the first `docker compose up`.

seed_admin.py already does nothing if a user already exists, so running it
on every startup is safe and cheap.
"""
import subprocess
import sys

subprocess.run([sys.executable, "seed_admin.py"], check=False)

subprocess.run([
    sys.executable, "-m", "uvicorn",
    "app.main:app", "--host", "0.0.0.0", "--port", "8000",
])
