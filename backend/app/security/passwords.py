import re

import bcrypt


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:
        return False


def validate_password_strength(password: str) -> str:
    if len(password) < 10 or len(password.encode()) > 72:
        raise ValueError("Password must be 10-72 characters long")
    checks = [r"[a-z]", r"[A-Z]", r"\d", r"[^\w\s]"]
    if not all(re.search(c, password) for c in checks):
        raise ValueError(
            "Password must include lowercase, uppercase, a digit, and a symbol"
        )
    return password
