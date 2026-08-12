"""
One-time setup helper: creates a default admin account so you don't have
to use /docs manually. Safe to run repeatedly -- it does nothing if any
user already exists.

Usage:
    cd backend
    python3 seed_admin.py
"""
from app.database import SessionLocal, engine, Base
from app import models, security

DEFAULT_USERNAME = "Manjunath"
DEFAULT_PASSWORD = "Manju#123"

Base.metadata.create_all(bind=engine)


def main():
    db = SessionLocal()
    try:
        existing = db.query(models.User).count()
        if existing > 0:
            print("A user already exists -- not creating a default admin.")
            print("If you forgot the password, see README.md for how to reset it.")
            return

        user = models.User(
            username=DEFAULT_USERNAME,
            password_hash=security.hash_password(DEFAULT_PASSWORD),
            full_name="Manjunath",
            role=models.UserRole.admin,
        )
        db.add(user)
        db.commit()

        print("Default admin account created:")
        print(f"    username: {DEFAULT_USERNAME}")
        print(f"    password: {DEFAULT_PASSWORD}")
        print()
        print("IMPORTANT: log in and change this password as soon as a Settings")
        print("page exists, or update it directly (see README.md).")
    finally:
        db.close()


if __name__ == "__main__":
    main()
