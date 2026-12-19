"""Question -> SQL -> safety check -> run -> (retry once on error)."""
import sys

import duckdb

from load_data import DB_PATH
from llm import generate_sql
from sql_guard import UnsafeSQLError, validate_sql


def run_query(safe_sql: str):
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        return con.execute(safe_sql).df()
    finally:
        con.close()


def ask(question: str) -> dict:
    result = {"question": question, "sql": None, "df": None,
              "error": None, "retried": False}

    sql = generate_sql(question)
    if sql.upper().startswith("CANNOT_ANSWER"):
        result["error"] = "This question can't be answered from the available data."
        return result

    for attempt in range(2):
        result["sql"] = sql
        try:
            result["df"] = run_query(validate_sql(sql))
            result["error"] = None
            return result
        except UnsafeSQLError as e:
            result["error"] = f"Blocked for safety: {e}"
            return result
        except Exception as e:
            result["error"] = str(e)
            if attempt == 0:
                result["retried"] = True
                sql = generate_sql(question, previous_sql=sql, error=str(e))
    return result


if __name__ == "__main__":
    questions = sys.argv[1:] or [
        "What are the top 5 product categories by revenue?",
        "Do late deliveries get lower review scores?",
        "What share of customers ordered more than once?",
    ]
    for q in questions:
        print("=" * 70)
        print("Q:", q)
        r = ask(q)
        print("SQL:\n", r["sql"])
        print("Retried:", r["retried"])
        if r["error"]:
            print("ERROR:", r["error"])
        else:
            print(r["df"].head(10).to_string(index=False))