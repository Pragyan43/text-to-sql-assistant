"""Validate LLM-generated SQL: read-only, single statement, row-limited."""
import re

BLOCKED = [
    "insert", "update", "delete", "drop", "alter", "create", "truncate",
    "attach", "detach", "copy", "export", "import", "install", "load",
    "pragma", "call", "set", "grant", "revoke", "vacuum", "replace",
    "read_csv", "read_csv_auto", "read_parquet", "read_json", "read_text",
    "glob", "httpfs",
]
MAX_ROWS = 1000


class UnsafeSQLError(ValueError):
    pass


def _strip_comments(sql: str) -> str:
    sql = re.sub(r"--[^\n]*", " ", sql)
    return re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)


def _strip_strings(sql: str) -> str:
    return re.sub(r"'(?:[^']|'')*'", "''", sql)


def validate_sql(sql: str) -> str:
    """Return a safe version of the SQL, or raise UnsafeSQLError."""
    if not sql or not sql.strip():
        raise UnsafeSQLError("Empty query.")

    cleaned = _strip_comments(sql).strip().rstrip(";").strip()

    if ";" in _strip_strings(cleaned):
        raise UnsafeSQLError("Only one statement is allowed.")

    if not re.match(r"(?is)^\s*(select|with)\b", cleaned):
        raise UnsafeSQLError("Only SELECT queries are allowed.")

    lowered = _strip_strings(cleaned).lower()
    for word in BLOCKED:
        if re.search(rf"\b{word}\b", lowered):
            raise UnsafeSQLError(f"Blocked keyword: {word}")

    # Cap the number of rows returned
    return f"SELECT * FROM ({cleaned}) AS q LIMIT {MAX_ROWS}"


if __name__ == "__main__":
    tests = [
        "SELECT COUNT(*) FROM orders",
        "WITH t AS (SELECT * FROM orders) SELECT * FROM t",
        "DROP TABLE orders",
        "SELECT * FROM orders; DELETE FROM orders",
        "SELECT * FROM read_csv('secret.csv')",
        "SELECT 'please delete this' AS note",
    ]
    for t in tests:
        try:
            print("OK     ", validate_sql(t))
        except UnsafeSQLError as e:
            print("BLOCKED", t, "->", e)