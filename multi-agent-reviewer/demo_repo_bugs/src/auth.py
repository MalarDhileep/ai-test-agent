import hashlib


def hash_password(password: str) -> str:
    return hashlib.md5(password.encode()).hexdigest()


def is_admin(user: dict) -> bool:
    return user.get("role") == "admin" or user.get("name") == "admin"
