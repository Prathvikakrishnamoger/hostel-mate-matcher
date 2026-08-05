"""
Database layer for the Roommate/Hostel-mate Matcher.
Uses SQLite so it's zero-setup and works on Streamlit Community Cloud.
"""
import sqlite3
import json
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "hostel_matcher.db")

# Soft-preference factors we vectorize + weight for matching
FACTORS = [
    "sleep_schedule",     # Early Riser (0) <-> Night Owl (1)
    "cleanliness",        # 1 (messy) - 5 (very clean), normalized 0-1
    "food_habit",         # Veg (0) <-> Non-Veg (1)
    "cooks_at_home",      # No (0) <-> Yes (1)
    "study_style",        # Silent (0) <-> Background noise/music (1)
    "study_time",         # Early studier (0) <-> Night studier (1)
    "noise_tolerance",    # 1 (low) - 5 (high), normalized 0-1
    "guest_frequency",    # 1 (rare) - 5 (often), normalized 0-1
    "smoking",            # No (0) <-> Yes (1)
]

HARD_CONSTRAINTS = ["gender", "hostel_block", "budget_range"]


def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            gender TEXT NOT NULL,
            hostel_block TEXT NOT NULL,
            budget_range TEXT NOT NULL,
            sleep_schedule TEXT NOT NULL,
            cleanliness INTEGER NOT NULL,
            food_habit TEXT NOT NULL,
            cooks_at_home TEXT NOT NULL,
            study_style TEXT NOT NULL,
            study_time TEXT NOT NULL,
            noise_tolerance INTEGER NOT NULL,
            guest_frequency INTEGER NOT NULL,
            smoking TEXT NOT NULL,
            home_state TEXT,
            weights TEXT NOT NULL,   -- JSON dict: factor -> importance (1-5)
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)
    conn.commit()
    conn.close()


def add_student(profile: dict) -> int:
    """profile must contain all columns above except id/created_at.
    profile['weights'] should be a dict, will be JSON-encoded."""
    conn = get_connection()
    cur = conn.cursor()
    weights_json = json.dumps(profile["weights"])
    cur.execute("""
        INSERT INTO students
        (name, gender, hostel_block, budget_range, sleep_schedule, cleanliness,
         food_habit, cooks_at_home, study_style, study_time, noise_tolerance,
         guest_frequency, smoking, home_state, weights)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        profile["name"], profile["gender"], profile["hostel_block"],
        profile["budget_range"], profile["sleep_schedule"], profile["cleanliness"],
        profile["food_habit"], profile["cooks_at_home"], profile["study_style"],
        profile["study_time"], profile["noise_tolerance"], profile["guest_frequency"],
        profile["smoking"], profile.get("home_state", ""), weights_json
    ))
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def get_all_students() -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM students ORDER BY id DESC")
    rows = cur.fetchall()
    conn.close()
    result = []
    for row in rows:
        d = dict(row)
        d["weights"] = json.loads(d["weights"])
        result.append(d)
    return result


def get_student(student_id: int) -> dict | None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM students WHERE id = ?", (student_id,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    d = dict(row)
    d["weights"] = json.loads(d["weights"])
    return d


def delete_student(student_id: int):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM students WHERE id = ?", (student_id,))
    conn.commit()
    conn.close()


def student_count() -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM students")
    n = cur.fetchone()[0]
    conn.close()
    return n
