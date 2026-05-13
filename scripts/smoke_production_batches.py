import sqlite3
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import queries  # noqa: E402


DB_PATH = ROOT / "database" / "mining_trading.db"
TEST_BATCH_CODE = "__SMOKE_PRODUCTION_BATCH__"
TEST_BLOCK_BATCH_CODE = "__SMOKE_PRODUCTION_BATCH_BLOCK__"
TEST_STORAGE_LOCATION = "__smoke_production_batch_block__"


def main() -> None:
    options = queries.get_production_batch_form_options()
    if not options["mine_sites"]:
        raise RuntimeError("No active mine sites available for production batch smoke test.")
    if not options["commodities"]:
        raise RuntimeError("No commodities available for production batch smoke test.")

    mine_site_id = int(options["mine_sites"][0]["id"])
    commodity = options["commodities"][0]
    commodity_id = int(commodity["id"])
    unit = str(commodity["unit"])

    cleanup_test_rows()

    created_id = queries.create_production_batch(
        mine_site_id,
        commodity_id,
        TEST_BATCH_CODE,
        "2026-05-13",
        123.45,
        unit,
        9.87,
        "available",
    )
    created = get_batch(created_id)
    assert created is not None, "Created production batch was not found."
    assert created["batch_code"] == TEST_BATCH_CODE
    assert float(created["quantity"]) == 123.45

    deleted, reason = queries.delete_production_batch(created_id)
    assert deleted == 1, f"Expected created batch to delete, got deleted={deleted}, reason={reason}"
    assert get_batch(created_id) is None, "Deleted production batch is still present."

    blocked_id = queries.create_production_batch(
        mine_site_id,
        commodity_id,
        TEST_BLOCK_BATCH_CODE,
        "2026-05-13",
        50,
        unit,
        None,
        "available",
    )
    lot_id = create_inventory_lot(blocked_id, unit)
    blocked_deleted, blocked_reason = queries.delete_production_batch(blocked_id)
    assert blocked_deleted == 0, "Batch with linked inventory should not be deleted."
    assert blocked_reason == "has inventory lots"

    cleanup_test_rows()
    print(
        {
            "created_batch_deleted": deleted,
            "blocked_batch_deleted": blocked_deleted,
            "blocked_reason": blocked_reason,
            "linked_lot_id": lot_id,
        }
    )


def get_batch(batch_id: int) -> dict[str, object] | None:
    for row in queries.get_production_batches():
        if int(row["production_batch_id"]) == batch_id:
            return row
    return None


def create_inventory_lot(batch_id: int, unit: str) -> int:
    with sqlite3.connect(DB_PATH) as conn:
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
            VALUES (?, ?, 1, 0, ?, 'in_stock')
            """,
            (batch_id, TEST_STORAGE_LOCATION, unit),
        )
        conn.commit()
        return int(cursor.lastrowid)


def cleanup_test_rows() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            DELETE FROM inventory_lots
            WHERE storage_location = ?
               OR production_batch_id IN (
                    SELECT id
                    FROM production_batches
                    WHERE batch_code IN (?, ?)
               )
            """,
            (TEST_STORAGE_LOCATION, TEST_BATCH_CODE, TEST_BLOCK_BATCH_CODE),
        )
        conn.execute(
            """
            DELETE FROM production_batches
            WHERE batch_code IN (?, ?)
            """,
            (TEST_BATCH_CODE, TEST_BLOCK_BATCH_CODE),
        )
        conn.commit()


if __name__ == "__main__":
    main()
