"""
Reset a user's password directly in the database -- useful if the admin
password is forgotten and there's no other logged-in admin to change it.

Usage:
    cd backend
    python3 reset_password.py <username> <new_password>
"""
import sys
from app.database import SessionLocal
from app import models, security


def main():
    if len(sys.argv) != 3:
        print("Usage: python3 reset_password.py <username> <new_password>")
        sys.exit(1)

    username, new_password = sys.argv[1], sys.argv[2]
    db = SessionLocal()
    try:
        user = db.query(models.User).filter(models.User.username == username).first()
        if not user:
            print(f"No user found with username '{username}'.")
            sys.exit(1)

        user.password_hash = security.hash_password(new_password)
        db.commit()
        print(f"Password for '{username}' has been reset.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
