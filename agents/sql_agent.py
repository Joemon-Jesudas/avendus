"""Natural-language to SQL over the HR SQLite DB."""
import re
from core.llm import chat
from core.db import run_query

SCHEMA_DOC = """
Tables (SQLite):

departments(department_id PK, name, location)

employees(employee_id PK, full_name, email UNIQUE, department_id FK->departments,
          manager_id FK->employees, role, join_date, employment_type)
  employment_type IN ('full_time','part_time','contractor')

leave_balances(employee_id PK->employees, casual_leave, sick_leave, earned_leave, as_of)

leave_requests(request_id PK, employee_id FK, leave_type, start_date, end_date, days,
               status IN ('pending','approved','rejected','cancelled'), requested_on)

check_ins(check_in_id PK, employee_id FK, check_in_at DATETIME, check_out_at DATETIME,
          work_mode IN ('office','remote','hybrid'))

Today's date is 2026-05-27.
"""

SQL_SYSTEM = f"""You translate HR questions into a single SQLite SELECT statement.

{SCHEMA_DOC}

Rules:
- Only SELECT queries. Never INSERT, UPDATE, DELETE, DROP, ATTACH, PRAGMA, etc.
- Always join to employees / departments to surface human-readable names instead of raw IDs.
- When the question is about "me" or "my", use the provided current_employee_id in the WHERE clause.
- Prefer aggregate-friendly answers: SUM, AVG, COUNT, GROUP BY.
- Limit broad listing queries to 50 rows.
- Output ONLY the SQL. No prose, no markdown fences.
"""

ANSWER_SYSTEM = """You are an HR assistant. Given a SQL query and its result rows, write a short,
direct answer to the user's question. If the result is empty, say so. Do not invent values.
Mention the employee's name when relevant. Keep it under 4 sentences.
"""

UNSAFE = re.compile(
    r"\b(insert|update|delete|drop|alter|attach|detach|pragma|create|replace|truncate|vacuum)\b",
    re.IGNORECASE,
)


def _clean_sql(s):
    s = s.strip()
    s = re.sub(r"^```(?:sql)?", "", s).strip()
    s = re.sub(r"```$", "", s).strip()
    s = s.rstrip(";").strip()
    return s


def generate_sql(question, current_employee_id=None):
    user = question
    if current_employee_id is not None:
        user = f"current_employee_id = {current_employee_id}\n\nQuestion: {question}"
    sql = chat(
        [{"role": "system", "content": SQL_SYSTEM}, {"role": "user", "content": user}],
        temperature=0.0,
        max_tokens=400,
    )
    return _clean_sql(sql)


def execute(sql):
    if UNSAFE.search(sql) or not re.match(r"(?is)^\s*select\b", sql):
        raise ValueError("Only SELECT queries are allowed.")
    return run_query(sql)


def answer(question, current_employee_id=None):
    sql = generate_sql(question, current_employee_id)
    cols, rows = execute(sql)

    preview = rows[:20]
    msg = [
        {"role": "system", "content": ANSWER_SYSTEM},
        {
            "role": "user",
            "content": (
                f"Question: {question}\n\nSQL:\n{sql}\n\n"
                f"Columns: {cols}\nRows ({len(rows)} total, showing first {len(preview)}): {preview}"
            ),
        },
    ]
    text = chat(msg, temperature=0.1, max_tokens=400)
    return text, {"sql": sql, "columns": cols, "rows": rows}
