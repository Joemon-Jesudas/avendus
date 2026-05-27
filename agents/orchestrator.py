from agents import router, rag, sql_agent, synthesizer
from core.llm import chat


def handle(question, current_employee_id=None):
    route, reason = router.route(question)

    result = {"route": route, "reason": reason, "answer": "", "sources": [], "sql": None, "rows": []}

    if route == "smalltalk":
        result["answer"] = chat(
            [
                {"role": "system", "content": "You are a friendly HR assistant. Reply briefly."},
                {"role": "user", "content": question},
            ],
            temperature=0.5,
            max_tokens=200,
        )
        return result

    if route == "pdf":
        text, ctxs = rag.answer(question)
        result["answer"] = text
        result["sources"] = ctxs
        return result

    if route == "sql":
        text, meta = sql_agent.answer(question, current_employee_id=current_employee_id)
        result["answer"] = text
        result["sql"] = meta["sql"]
        result["rows"] = meta["rows"]
        return result

    # both
    pdf_text, ctxs = rag.answer(question)
    try:
        sql_text, meta = sql_agent.answer(question, current_employee_id=current_employee_id)
    except Exception as e:
        sql_text, meta = f"(SQL step failed: {e})", {"sql": None, "rows": []}
    result["answer"] = synthesizer.merge(question, pdf_text, sql_text)
    result["sources"] = ctxs
    result["sql"] = meta.get("sql")
    result["rows"] = meta.get("rows", [])
    return result
