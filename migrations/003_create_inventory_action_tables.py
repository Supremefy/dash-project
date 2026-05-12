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

        if not table_exists(conn, "inventory_offers"):
            conn.execute(
                """
                CREATE TABLE inventory_offers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    inventory_lot_id INTEGER NOT NULL,
                    buyer_id INTEGER NOT NULL,
                    offer_date TEXT NOT NULL,
                    quantity REAL NOT NULL CHECK (quantity > 0),
                    unit TEXT NOT NULL,
                    price REAL NOT NULL DEFAULT 0 CHECK (price >= 0),
                    currency TEXT NOT NULL DEFAULT 'USD',
                    status TEXT NOT NULL DEFAULT 'draft',
                    offer_reference TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (inventory_lot_id) REFERENCES inventory_lots (id)
                        ON UPDATE CASCADE
                        ON DELETE RESTRICT,
                    FOREIGN KEY (buyer_id) REFERENCES buyers (id)
                        ON UPDATE CASCADE
                        ON DELETE RESTRICT
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX idx_inventory_offers_lot_buyer
                    ON inventory_offers (inventory_lot_id, buyer_id)
                """
            )

        if not table_exists(conn, "contract_allocations"):
            conn.execute(
                """
                CREATE TABLE contract_allocations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    contract_id INTEGER NOT NULL,
                    inventory_lot_id INTEGER NOT NULL,
                    allocated_quantity REAL NOT NULL CHECK (allocated_quantity > 0),
                    unit TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'allocated',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (contract_id) REFERENCES supply_contracts (id)
                        ON UPDATE CASCADE
                        ON DELETE CASCADE,
                    FOREIGN KEY (inventory_lot_id) REFERENCES inventory_lots (id)
                        ON UPDATE CASCADE
                        ON DELETE RESTRICT,
                    UNIQUE (contract_id, inventory_lot_id)
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX idx_contract_allocations_contract_lot
                    ON contract_allocations (contract_id, inventory_lot_id)
                """
            )

    print("Migration complete: inventory action tables ready.")


if __name__ == "__main__":
    main()
