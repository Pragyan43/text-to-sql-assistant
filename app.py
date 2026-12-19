import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))

from charts import make_chart, numeric_columns  # noqa: E402
from llm import summarize  # noqa: E402
from load_data import ensure_database  # noqa: E402
from pipeline import ask  # noqa: E402

st.set_page_config(page_title="Text-to-SQL Assistant", page_icon="📊", layout="wide")

EXAMPLES = [
    "What are the top 10 product categories by revenue?",
    "How does monthly revenue trend over time?",
    "Do late deliveries get lower review scores?",
    "Which 5 states have the most customers?",
    "What share of customers ordered more than once?",
    "Which payment methods are used most?",
]

st.title("📊 Text-to-SQL Analytics Assistant")
st.caption("Ask questions about Brazilian e-commerce data (Olist, ~100k orders) in plain English.")

@st.cache_resource
def _init_db():
    ensure_database()


_init_db()

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.header("Try an example")
    for q in EXAMPLES:
        if st.button(q, width="stretch"):
            st.session_state.pending = q
    st.divider()
    st.caption("Only read-only SELECT queries are executed. The generated SQL is always shown so you can verify it.")
    if st.button("Clear history"):
        st.session_state.messages = []
        st.rerun()


def render(r: dict, i: int):
    if r["error"]:
        st.error(r["error"])
    else:
        df = r["df"]
        if r.get("summary"):
            st.markdown(f"**{r['summary']}**")
        if df.shape == (1, 1):
            st.metric(df.columns[0], df.iloc[0, 0])
        else:
            nums = numeric_columns(df)
            y = None
            if len(nums) > 1:
                y = st.selectbox("Chart metric", nums, index=len(nums) - 1, key=f"y{i}")
            fig = make_chart(df, y)
            if fig is not None:
                st.plotly_chart(fig, width="stretch", key=f"chart{i}")
            st.dataframe(df, width="stretch")
    if r["sql"]:
        with st.expander("Show SQL" + (" (auto-corrected after one retry)" if r["retried"] else "")):
            st.code(r["sql"], language="sql")


for i, m in enumerate(st.session_state.messages):
    with st.chat_message("user"):
        st.write(m["question"])
    with st.chat_message("assistant"):
        render(m, i)

question = st.chat_input("Ask a question about the data...") or st.session_state.pop("pending", None)

if question and len(st.session_state.messages) >= 25:
    st.warning("Session limit reached (25 questions). Click 'Clear history' to continue.")
    question = None

if question:
    with st.chat_message("user"):
        st.write(question)
    with st.chat_message("assistant"):
        with st.spinner("Writing and running SQL..."):
            result = ask(question)
            if not result["error"]:
                try:
                    result["summary"] = summarize(question, result["df"])
                except Exception:
                    result["summary"] = None
    st.session_state.messages.append(result)
    st.rerun()