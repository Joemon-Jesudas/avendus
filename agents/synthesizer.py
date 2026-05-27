"""Merge a policy answer and a database answer into a single coherent reply."""
from core.llm import chat

SYSTEM = """You are an HR assistant composing a final answer from two sources:
1. A policy excerpt answer (from company PDFs)
2. A database answer (from the HR SQL system)

Combine them clearly. If the two sources contradict, note the contradiction and trust the policy
text for rules and the database for personal data. Cite policy sources inline like [handbook.pdf p.3].
Keep it concise.
"""


def merge(question, policy_answer, db_answer):
    user = (
        f"Question: {question}\n\n"
        f"Policy answer:\n{policy_answer}\n\n"
        f"Database answer:\n{db_answer}\n\n"
        "Write the final response."
    )
    return chat(
        [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
        temperature=0.2,
        max_tokens=600,
    )
