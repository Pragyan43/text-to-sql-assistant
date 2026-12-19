"""Build the DuckDB database from the Olist CSVs (local) or Parquet files (deployed)."""
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PARQUET_DIR = DATA_DIR / "parquet"
DB_PATH = DATA_DIR / "olist.duckdb"

# CSV file -> short table name (geolocation is left out: it is large and unused)
TABLES = {
    "olist_customers_dataset.csv": "customers",
    "olist_orders_dataset.csv": "orders",
    "olist_order_items_dataset.csv": "order_items",
    "olist_order_payments_dataset.csv": "order_payments",
    "olist_order_reviews_dataset.csv": "order_reviews",
    "olist_products_dataset.csv": "products",
    "olist_sellers_dataset.csv": "sellers",
    "product_category_name_translation.csv": "category_translation",
}


def build_database():
    """Local build from the raw CSVs."""
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = duckdb.connect(str(DB_PATH))
    for csv_name, table in TABLES.items():
        csv_path = DATA_DIR / csv_name
        con.execute(
            f"CREATE TABLE {table} AS "
            f"SELECT * FROM read_csv_auto('{csv_path.as_posix()}', header=true)"
        )
        rows = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"{table:22s} {rows:>10,} rows")
    con.close()
    print(f"\nDatabase created at {DB_PATH}")


def build_from_parquet():
    """Deployed build from the compressed Parquet files in data/parquet."""
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = duckdb.connect(str(DB_PATH))
    for f in sorted(PARQUET_DIR.glob("*.parquet")):
        con.execute(
            f"CREATE TABLE {f.stem} AS SELECT * FROM read_parquet('{f.as_posix()}')"
        )
    con.close()


def ensure_database():
    if not DB_PATH.exists():
        build_from_parquet()


if __name__ == "__main__":
    build_database()