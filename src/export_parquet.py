"""Export each table to compressed Parquet so the data can be committed to GitHub."""
from pathlib import Path
import duckdb
from load_data import DB_PATH

OUT = Path(__file__).resolve().parent.parent / "data" / "parquet"
OUT.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(str(DB_PATH), read_only=True)
for (t,) in con.execute("SHOW TABLES").fetchall():
    path = (OUT / f"{t}.parquet").as_posix()
    con.execute(f"COPY {t} TO '{path}' (FORMAT PARQUET, COMPRESSION ZSTD)")
    print("exported", t)
con.close()