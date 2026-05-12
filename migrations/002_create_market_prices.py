import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "database" / "mining_trading.db"


def table_exists(conn: sqlite3.Connection, table_name: str) -> bool:
    row = conn.execute(
        """
        SELECT 1
        FROM sqlite_master
        WHERE type = 'table'
          AND name = ?
        """,
        (table_name,),
    ).fetchone()
    return row is not None


def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = ON")

        if table_exists(conn, "market_prices"):
            print("Migration skipped: market_prices already exists.")
            return

        conn.execute(
            """
            CREATE TABLE market_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                commodity_id INTEGER NOT NULL,
                benchmark_symbol TEXT NOT NULL,
                price_date TEXT NOT NULL,
                price REAL NOT NULL CHECK (price >= 0),
                currency TEXT NOT NULL DEFAULT 'USD',
                unit TEXT NOT NULL,
                source TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (commodity_id) REFERENCES commodities (id)
                    ON UPDATE CASCADE
                    ON DELETE CASCADE,
                UNIQUE (commodity_id, benchmark_symbol, price_date)
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX idx_market_prices_commodity_benchmark_date
                ON market_prices (commodity_id, benchmark_symbol, price_date)
            """
        )

    print("Migration complete: market_prices created.")


if __name__ == "__main__":
    main()
