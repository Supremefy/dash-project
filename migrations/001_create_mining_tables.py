import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "database" / "schema.sql"
DB_PATH = ROOT / "database" / "mining_trading.db"

REQUIRED_TABLES = {
    "assay_results",
    "buyers",
    "commodities",
    "contract_pricing_terms",
    "environmental_metrics",
    "inventory_lots",
    "mine_sites",
    "mining_assets",
    "operating_costs",
    "production_batches",
    "royalties",
    "shipments",
    "supply_contracts",
}


def get_existing_tables(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        """
    ).fetchall()
    return {name for (name,) in rows}


def main() -> None:
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as conn:
        existing_tables = get_existing_tables(conn)
        missing_tables = REQUIRED_TABLES - existing_tables

        if not missing_tables:
            print("Migration skipped: required mining tables already exist.")
            return

        conn.executescript(schema)
        remaining_missing_tables = REQUIRED_TABLES - get_existing_tables(conn)

    if remaining_missing_tables:
        missing = ", ".join(sorted(remaining_missing_tables))
        raise RuntimeError(f"Migration incomplete. Missing tables: {missing}")

    print("Migration complete: mining tables created.")


if __name__ == "__main__":
    main()
