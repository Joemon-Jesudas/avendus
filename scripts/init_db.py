"""Create the HR SQLite DB and seed it with sample data."""
import sqlite3
import sys
from datetime import date, timedelta, datetime
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.db import DB_PATH

SCHEMA = """
DROP TABLE IF EXISTS check_ins;
DROP TABLE IF EXISTS leave_requests;
DROP TABLE IF EXISTS leave_balances;
DROP TABLE IF EXISTS employees;
DROP TABLE IF EXISTS departments;

CREATE TABLE departments (
    department_id   INTEGER PRIMARY KEY,
    name            TEXT NOT NULL,
    location        TEXT
);

CREATE TABLE employees (
    employee_id     INTEGER PRIMARY KEY,
    full_name       TEXT NOT NULL,
    email           TEXT UNIQUE NOT NULL,
    department_id   INTEGER REFERENCES departments(department_id),
    manager_id      INTEGER REFERENCES employees(employee_id),
    role            TEXT,
    join_date       DATE NOT NULL,
    employment_type TEXT CHECK (employment_type IN ('full_time','part_time','contractor'))
);

CREATE TABLE leave_balances (
    employee_id     INTEGER PRIMARY KEY REFERENCES employees(employee_id),
    casual_leave    REAL NOT NULL DEFAULT 0,
    sick_leave      REAL NOT NULL DEFAULT 0,
    earned_leave    REAL NOT NULL DEFAULT 0,
    as_of           DATE NOT NULL
);

CREATE TABLE leave_requests (
    request_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id     INTEGER NOT NULL REFERENCES employees(employee_id),
    leave_type      TEXT NOT NULL,
    start_date      DATE NOT NULL,
    end_date        DATE NOT NULL,
    days            REAL NOT NULL,
    status          TEXT NOT NULL CHECK (status IN ('pending','approved','rejected','cancelled')),
    requested_on    DATE NOT NULL
);

CREATE TABLE check_ins (
    check_in_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id     INTEGER NOT NULL REFERENCES employees(employee_id),
    check_in_at     DATETIME NOT NULL,
    check_out_at    DATETIME,
    work_mode       TEXT CHECK (work_mode IN ('office','remote','hybrid'))
);
"""

DEPARTMENTS = [
    (1, "Engineering",   "Bengaluru"),
    (2, "People Ops",    "Bengaluru"),
    (3, "Finance",       "Mumbai"),
    (4, "Sales",         "Delhi"),
    (5, "Customer Success", "Bengaluru"),
]

EMPLOYEES = [
    # id, name, email, dept, manager, role, join_date, type
    (101, "Asha Menon",        "asha.menon@acme.io",   1, None, "VP Engineering",      "2018-04-02", "full_time"),
    (102, "Rohit Bhattacharya","rohit.b@acme.io",      1, 101,  "Staff Engineer",      "2019-09-15", "full_time"),
    (103, "Priya Iyer",        "priya.iyer@acme.io",   1, 102,  "Senior Engineer",     "2021-01-11", "full_time"),
    (104, "Daniel Saldanha",   "daniel.s@acme.io",     1, 102,  "Engineer",            "2023-07-03", "full_time"),
    (105, "Meera Krishnan",    "meera.k@acme.io",      2, None, "Head of People",      "2017-06-20", "full_time"),
    (106, "Imran Sheikh",      "imran.s@acme.io",      2, 105,  "HR Business Partner", "2022-02-14", "full_time"),
    (107, "Kabir Anand",       "kabir.a@acme.io",      3, None, "Finance Director",    "2016-03-01", "full_time"),
    (108, "Sneha Reddy",       "sneha.r@acme.io",      3, 107,  "Senior Accountant",   "2020-11-09", "full_time"),
    (109, "Tanvi Joshi",       "tanvi.j@acme.io",      4, None, "Sales Lead",          "2019-05-22", "full_time"),
    (110, "Rahul Verma",       "rahul.v@acme.io",      4, 109,  "Account Executive",   "2024-01-08", "full_time"),
    (111, "Fatima Khan",       "fatima.k@acme.io",     5, None, "CS Manager",          "2020-08-17", "full_time"),
    (112, "Arjun Pillai",      "arjun.p@acme.io",      5, 111,  "CS Specialist",       "2023-03-30", "full_time"),
    (113, "Nikhil Rao",        "nikhil.r@acme.io",     1, 102,  "Engineer (Contract)", "2024-09-01", "contractor"),
]

# Leave balances roughly reflect a mid-year snapshot.
LEAVE_BALANCES = [
    (101, 4.0,  6.0,  10.5),
    (102, 3.5,  5.0,  8.0),
    (103, 6.0,  7.0,  4.5),
    (104, 8.0,  9.0,  2.0),
    (105, 2.0,  4.0,  12.0),
    (106, 5.5,  6.0,  6.5),
    (107, 1.0,  3.0,  14.0),
    (108, 4.0,  5.5,  5.0),
    (109, 7.0,  8.0,  3.0),
    (110, 9.5,  10.0, 0.5),
    (111, 5.0,  6.0,  7.5),
    (112, 6.0,  7.5,  3.0),
    (113, 0.0,  2.0,  0.0),
]

LEAVE_REQUESTS = [
    (103, "casual",  "2026-04-10", "2026-04-12", 3.0, "approved",  "2026-03-28"),
    (103, "earned",  "2026-06-01", "2026-06-07", 5.0, "pending",   "2026-05-12"),
    (104, "sick",    "2026-02-19", "2026-02-19", 1.0, "approved",  "2026-02-19"),
    (108, "casual",  "2026-05-04", "2026-05-05", 2.0, "approved",  "2026-04-22"),
    (110, "earned",  "2026-07-15", "2026-07-22", 6.0, "pending",   "2026-05-20"),
    (112, "sick",    "2026-05-18", "2026-05-19", 2.0, "approved",  "2026-05-18"),
    (106, "casual",  "2026-05-30", "2026-05-30", 1.0, "approved",  "2026-05-15"),
]


def _seed_check_ins(conn):
    # 30 days of check-ins for a handful of employees so the table feels real.
    rng = random.Random(7)
    today = date(2026, 5, 27)
    sample_emps = [102, 103, 104, 106, 108, 110, 112]
    rows = []
    for emp in sample_emps:
        for offset in range(30):
            d = today - timedelta(days=offset)
            if d.weekday() >= 5:
                continue
            in_h, in_m = 9, rng.randint(0, 50)
            out_h, out_m = 18, rng.randint(0, 55)
            ci = datetime(d.year, d.month, d.day, in_h, in_m)
            co = datetime(d.year, d.month, d.day, out_h, out_m)
            mode = rng.choice(["office", "remote", "hybrid"])
            rows.append((emp, ci.isoformat(sep=" "), co.isoformat(sep=" "), mode))
    conn.executemany(
        "INSERT INTO check_ins (employee_id, check_in_at, check_out_at, work_mode) VALUES (?,?,?,?)",
        rows,
    )


def main():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.executescript(SCHEMA)
        conn.executemany("INSERT INTO departments VALUES (?,?,?)", DEPARTMENTS)
        conn.executemany("INSERT INTO employees VALUES (?,?,?,?,?,?,?,?)", EMPLOYEES)
        conn.executemany(
            "INSERT INTO leave_balances VALUES (?,?,?,?,?)",
            [(e, c, s, l, "2026-05-27") for (e, c, s, l) in LEAVE_BALANCES],
        )
        conn.executemany(
            "INSERT INTO leave_requests (employee_id, leave_type, start_date, end_date, days, status, requested_on) VALUES (?,?,?,?,?,?,?)",
            LEAVE_REQUESTS,
        )
        _seed_check_ins(conn)
        conn.commit()
    finally:
        conn.close()
    print(f"DB ready at {DB_PATH}")


if __name__ == "__main__":
    main()
