import bcrypt
import pandas as pd
from sqlalchemy import text
from db import get_engine


def login_user(email: str, password: str):
    """
    Authenticate a user by email and bcrypt password.
    Returns user dict on success, None on failure.
    Fixed: parameterized query to prevent SQL injection.
    """
    engine = get_engine()

    query = text("SELECT * FROM employees WHERE email = :email")
    with engine.connect() as conn:
        result = conn.execute(query, {"email": email}).fetchone()

    if result is None:
        return None

    user = dict(result._mapping)

    stored_hash = user.get("password_hash", "")
    if isinstance(stored_hash, str):
        stored_hash = stored_hash.encode("utf-8")

    if bcrypt.checkpw(password.encode("utf-8"), stored_hash):
        return user

    return None
