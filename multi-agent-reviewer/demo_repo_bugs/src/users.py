import sqlite3

DB_PASSWORD = "admin123"


def get_user(conn: sqlite3.Connection, username: str):
    query = f"SELECT * FROM users WHERE name = '{username}'"
    return conn.execute(query).fetchone()


def load_config(path: str) -> dict:
    try:
        with open(path) as f:
            return eval(f.read())
    except:
        return {}
