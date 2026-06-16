"""SQLite database layer for the Student Placement Management System."""
import sqlite3
import hashlib
from contextlib import contextmanager

DB_NAME = "placement.db"


class Database:
    """Thin wrapper around sqlite3 with schema bootstrap + admin seeding."""

    def __init__(self, db_name: str = DB_NAME):
        self.db_name = db_name
        self._init_schema()
        self._seed_admin()

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.db_name)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_schema(self):
        with self.connect() as c:
            c.executescript(
                """
                CREATE TABLE IF NOT EXISTS admins (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS students (
                    student_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    department TEXT NOT NULL,
                    cgpa REAL NOT NULL,
                    skills TEXT NOT NULL,
                    email TEXT NOT NULL,
                    phone TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS companies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    min_cgpa REAL NOT NULL,
                    required_skills TEXT NOT NULL,
                    package REAL NOT NULL,
                    drive_date TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS applications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT NOT NULL,
                    company_id INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Applied',
                    UNIQUE(student_id, company_id),
                    FOREIGN KEY(student_id) REFERENCES students(student_id) ON DELETE CASCADE,
                    FOREIGN KEY(company_id) REFERENCES companies(id) ON DELETE CASCADE
                );
                """
            )

    def _seed_admin(self):
        with self.connect() as c:
            row = c.execute("SELECT COUNT(*) AS n FROM admins").fetchone()
            if row["n"] == 0:
                c.execute(
                    "INSERT INTO admins(username, password_hash) VALUES(?, ?)",
                    ("admin", hash_password("admin123")),
                )


def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()
