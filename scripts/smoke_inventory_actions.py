import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import queries


DB_PATH = ROOT / "database" / "mining_trading.db"


def main() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        batch = conn.execute(
            "SELECT id, unit FROM production_batches WHERE batch_code = ?",
            ("PIR-FE62-2026-04-15",),
        ).fetchone()
        if not batch:
            raise RuntimeError("Missing test production batch.")

        specs = [
            ("Action Test Reserve", 11, 0),
            ("Action Test Release", 0, 12),
            ("Action Test Shipment", 13, 0),
            ("Action Test Offer", 14, 0),
            ("Action Test Contract", 15, 0),
        ]
        lot_ids = []
        for location, available, reserved in specs:
            cursor = conn.execute(
                """
                INSERT INTO inventory_lots (
                    production_batch_id,
                    storage_location,
                    available_quantity,
                    reserved_quantity,
                    unit,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    batch[0],
                    location,
                    available,
                    reserved,
                    batch[1],
                    "reserved" if reserved else "in_stock",
                ),
            )
            lot_ids.append(cursor.lastrowid)
        conn.commit()

    results = {}
    for action, lot_id in zip(["reserve", "release", "shipment", "offer", "contract"], lot_ids):
        results[action] = queries.apply_inventory_action(action, [lot_id], 100, 5)

    placeholders = ",".join("?" for _ in lot_ids)
    with sqlite3.connect(DB_PATH) as conn:
        summary = {
            "results": results,
            "lots": conn.execute(
                f"""
                SELECT id, storage_location, available_quantity, reserved_quantity, status
                FROM inventory_lots
                WHERE id IN ({placeholders})
                ORDER BY id
                """,
                lot_ids,
            ).fetchall(),
            "shipments": conn.execute(
                f"""
                SELECT tracking_reference, inventory_lot_id, quantity, status
                FROM shipments
                WHERE inventory_lot_id IN ({placeholders})
                """,
                lot_ids,
            ).fetchall(),
            "offers": conn.execute(
                f"""
                SELECT offer_reference, inventory_lot_id, quantity, price, status
                FROM inventory_offers
                WHERE inventory_lot_id IN ({placeholders})
                """,
                lot_ids,
            ).fetchall(),
            "allocations": conn.execute(
                f"""
                SELECT contract_id, inventory_lot_id, allocated_quantity, status
                FROM contract_allocations
                WHERE inventory_lot_id IN ({placeholders})
                """,
                lot_ids,
            ).fetchall(),
        }
        print(summary)

        conn.execute(f"DELETE FROM shipments WHERE inventory_lot_id IN ({placeholders})", lot_ids)
        conn.execute(f"DELETE FROM inventory_offers WHERE inventory_lot_id IN ({placeholders})", lot_ids)
        conn.execute(f"DELETE FROM contract_allocations WHERE inventory_lot_id IN ({placeholders})", lot_ids)
        conn.execute(f"DELETE FROM inventory_lots WHERE id IN ({placeholders})", lot_ids)
        conn.commit()
        remaining = conn.execute(
            "SELECT COUNT(*) FROM inventory_lots WHERE storage_location LIKE 'Action Test%'"
        ).fetchone()[0]
        print(f"remaining_test_lots={remaining}")


if __name__ == "__main__":
    main()
