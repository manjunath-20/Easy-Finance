"""
Central configuration for Easy-Finance.
Reads from environment variables when present, otherwise falls back to
sane defaults suitable for local/desktop use.
"""
from pydantic_settings import BaseSettings
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # Easy-Finance/


class Settings(BaseSettings):
    app_name: str = "Easy-Finance"

    # Folders
    database_dir: Path = BASE_DIR / "database"
    backups_dir: Path = BASE_DIR / "backups"
    receipts_dir: Path = BASE_DIR / "receipts"
    exports_dir: Path = BASE_DIR / "exports"
    documents_dir: Path = BASE_DIR / "documents"
    logs_dir: Path = BASE_DIR / "logs"

    database_url: str = f"sqlite:///{BASE_DIR}/database/finance.db"

    # Auth
    secret_key: str = "CHANGE_ME_IN_PRODUCTION_" + "please-set-a-real-secret"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 12  # 12 hours

    # Business defaults (overridable per-loan)
    default_penalty_rate_percent: float = 2.0  # % per month on overdue amount

    # Business identity — shown on receipts. Override via .env once a
    # Settings page exists to edit these through the UI.
    business_name: str = "Easy-Finance"
    business_phone: str = ""
    business_address: str = ""

    class Config:
        env_file = ".env"


settings = Settings()

# Every one of these must exist before the app tries to write into it --
# missing just the database folder (e.g. on a fresh clone, since git
# doesn't track empty directories) causes a confusing SQLite
# "unable to open database file" error at startup otherwise.
for folder in (
    settings.database_dir,
    settings.backups_dir,
    settings.receipts_dir,
    settings.exports_dir,
    settings.documents_dir,
    settings.logs_dir,
):
    folder.mkdir(parents=True, exist_ok=True)
