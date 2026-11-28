import json
import os
import sqlite3
from contextlib import closing

DB_PATH = "data/vendor_onboarding.db"


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    os.makedirs("data", exist_ok=True)
    with closing(_conn()) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                submission_id TEXT,
                company TEXT,
                status TEXT,
                reasons TEXT,
                checks TEXT,
                extracted TEXT,
                extraction_method TEXT,
                email TEXT,
                email_method TEXT
            )
        """)


def save_run(r):
    with closing(_conn()) as conn, conn:
        conn.execute(
            """INSERT INTO runs (timestamp, submission_id, company, status, reasons, checks,
                                 extracted, extraction_method, email, email_method)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (r["timestamp"], r["submission_id"], r["company"], r["status"],
             json.dumps(r["reasons"]), json.dumps(r["checks"]), json.dumps(r["extracted"]),
             r["extraction_method"], r["email"], r["email_method"]),
        )


def get_runs():
    with closing(_conn()) as conn:
        rows = conn.execute("SELECT * FROM runs ORDER BY id DESC").fetchall()
    out = []
    for row in rows:
        d = dict(row)
        for key in ("reasons", "checks", "extracted"):
            d[key] = json.loads(d[key])
        out.append(d)
    return out


def status_counts():
    with closing(_conn()) as conn:
        rows = conn.execute("SELECT status, COUNT(*) AS n FROM runs GROUP BY status").fetchall()
    return {row["status"]: row["n"] for row in rows}


def clear_runs():
    with closing(_conn()) as conn, conn:
        conn.execute("DELETE FROM runs")