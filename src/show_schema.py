"""Print every table and its columns, to build the LLM schema description."""
import duckdb
from load_data import DB_PATH

con = duckdb.connect(str(DB_PATH), read_only=True)
tables = [r[0] for r in con.execute("SHOW TABLES").fetchall()]
for t in tables:
    print(f"\n{t}")
    for col, dtype, *_ in con.execute(f"DESCRIBE {t}").fetchall():
        print(f"  {col:35s} {dtype}")
con.close()