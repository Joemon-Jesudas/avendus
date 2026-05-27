import streamlit as st
import pandas as pd

from core.db import run_query
from agents.orchestrator import handle

st.set_page_config(page_title="HR & Ops Assistant", page_icon=":briefcase:", layout="wide")


@st.cache_data
def load_employees():
    _, rows = run_query(
        "SELECT e.employee_id, e.full_name, d.name AS dept "
        "FROM employees e JOIN departments d ON e.department_id = d.department_id "
        "ORDER BY e.full_name"
    )
    return rows


with st.sidebar:
    st.header("Logged in as")
    emps = load_employees()
    options = {f"{e['full_name']} — {e['dept']}": e["employee_id"] for e in emps}
    label = st.selectbox("Employee", list(options.keys()), index=2)
    current_emp_id = options[label]
    st.caption(f"employee_id = {current_emp_id}")

    st.divider()
    st.markdown(
        "Ask things like:\n\n"
        "- *How many casual leaves do I have left?*\n"
        "- *Can I roll over earned leave to next year?*\n"
        "- *According to the handbook can I roll over leave, and how many days do I have?*\n"
        "- *Show my check-ins for the last week.*"
    )

    if st.button("Clear chat"):
        st.session_state.messages = []
        st.rerun()


st.title("HR & Ops Assistant")

if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("debug"):
            with st.expander("debug"):
                st.json(m["debug"])

prompt = st.chat_input("Ask anything about HR policy or your records...")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("thinking..."):
            try:
                result = handle(prompt, current_employee_id=current_emp_id)
            except Exception as e:
                st.error(f"Something went wrong: {e}")
                st.stop()

        st.markdown(result["answer"])

        if result.get("sources"):
            with st.expander("Policy sources"):
                for c in result["sources"]:
                    st.markdown(f"**{c['source']}** — page {c['page']}")
                    st.caption(c["text"][:400] + ("..." if len(c["text"]) > 400 else ""))

        if result.get("sql"):
            with st.expander("SQL used"):
                st.code(result["sql"], language="sql")
                if result["rows"]:
                    st.dataframe(pd.DataFrame(result["rows"]))

        debug = {"route": result["route"], "reason": result["reason"]}
        st.session_state.messages.append(
            {"role": "assistant", "content": result["answer"], "debug": debug}
        )
