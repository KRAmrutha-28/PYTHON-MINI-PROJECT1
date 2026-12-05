"""
database/db_connection.py
Single place where the SQLite connection is opened. Every module uses these helpers,
so the whole application talks to the SAME database file and always uses parameterized SQL.
"""
import hashlib
import hmac
import os
import secrets
import sqlite3

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "it_asset_inventory.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "database", "schema.sql")
SAMPLE_PATH = os.path.join(BASE_DIR, "sample_data.sql")

DEFAULT_ADMIN = ("admin", "admin123", "System Administrator")


def get_connection(db_path=None):
    """Open a connection with foreign keys enforced and dict-like rows."""
    conn = sqlite3.connect(db_path or DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def query(sql, params=()):
    """Run a SELECT and return all rows."""
    conn = get_connection()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def execute(sql, params=()):
    """Run INSERT / UPDATE / DELETE, commit, and return the last inserted id."""
    conn = get_connection()
    try:
        with conn:  # commits on success, rolls back on error
            cur = conn.execute(sql, params)
            return cur.lastrowid
    finally:
        conn.close()


# ---------------------------------------------------------------- passwords
def hash_password(password, salt=None):
    """Salted PBKDF2-SHA256 hash, stored as 'salt$hash'."""
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 120_000)
    return f"{salt}${digest.hex()}"


def verify_password(password, stored):
    try:
        salt, _ = stored.split("$", 1)
    except ValueError:
        return False
    return hmac.compare_digest(hash_password(password, salt), stored)


# ----------------------------------------------------------- initialisation
def initialize_database(db_path=None, load_sample=True):
    """Create tables if needed, create the default admin, and load sample data on first run."""
    path = db_path or DB_PATH
    is_new = not os.path.exists(path)
    conn = get_connection(path)
    try:
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            conn.executescript(f.read())
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            user, pwd, name = DEFAULT_ADMIN
            conn.execute("INSERT INTO users (username, password_hash, full_name) VALUES (?,?,?)",
                         (user, hash_password(pwd), name))
        if is_new and load_sample and os.path.exists(SAMPLE_PATH):
            with open(SAMPLE_PATH, "r", encoding="utf-8") as f:
                conn.executescript(f.read())
        conn.commit()
    finally:
        conn.close()
