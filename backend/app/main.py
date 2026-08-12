from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import engine, Base
from .routers import auth, customers, loans, payments, dashboard, events

# Create tables on startup if they don't exist yet (SQLite file-based DB).
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Easy-Finance API",
    description="Backend API for a desktop finance management system for small money lending businesses.",
    version="0.1.0",
)

# Tauri/React dev server + packaged app both talk to this over localhost.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten to the packaged app's origin before shipping
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(customers.router)
app.include_router(loans.router)
app.include_router(payments.router)
app.include_router(dashboard.router)
app.include_router(events.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "app": "Easy-Finance"}
