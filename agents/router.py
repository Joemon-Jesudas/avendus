"""Decide which data sources to consult for a given user question."""
import json
from core.llm import chat_json

SYSTEM = """You are a query router for an HR assistant.
The assistant has two data sources:

  pdf  - company policy documents (handbook, leave policy, benefits, code of conduct)
  sql  - HR database with tables: employees, departments, leave_balances, leave_requests, check_ins

Classify the user question into one of: "pdf", "sql", "both", "smalltalk".

Respond with JSON of the shape:
  {"route": "...", "reason": "<one short sentence>"}

Guidance:
- Questions about rules, eligibility, what's allowed, definitions -> pdf
- Questions about a specific person's leave balance, attendance, hours, recent leave requests -> sql
- Questions that mix policy + personal data ("am I allowed to roll over leave, and how many days do I have left") -> both
- Greetings or unrelated chat -> smalltalk
"""


def route(question):
    raw = chat_json(
        [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": question},
        ]
    )
    try:
        data = json.loads(raw)
        r = data.get("route", "pdf").lower()
        if r not in {"pdf", "sql", "both", "smalltalk"}:
            r = "both"
        return r, data.get("reason", "")
    except Exception:
        return "both", "router fallback"
