from __future__ import annotations

from datetime import date, timedelta
import sqlite3

from src.db import execute, execute_write, fetch_all, fetch_one, get_connection


def get_dashboard_kpis() -> dict[str, object]:
    return fetch_one(
        """
        SELECT
            COUNT(DISTINCT mine_sites.id) AS active_mine_sites,
            COUNT(DISTINCT commodities.id) AS traded_commodities,
            COUNT(DISTINCT supply_contracts.id) AS active_contracts,
            ROUND(SUM(inventory_lots.available_quantity), 2) AS available_inventory,
            ROUND(SUM(inventory_lots.reserved_quantity), 2) AS reserved_inventory
        FROM mine_sites
        LEFT JOIN production_batches
            ON production_batches.mine_site_id = mine_sites.id
        LEFT JOIN commodities
            ON commodities.id = production_batches.commodity_id
        LEFT JOIN inventory_lots
            ON inventory_lots.production_batch_id = production_batches.id
        LEFT JOIN supply_contracts
            ON supply_contracts.mine_site_id = mine_sites.id
           AND supply_contracts.status = 'active'
        WHERE mine_sites.status = 'active'
        """
    ) or {}


def get_inventory_overview() -> list[dict[str, object]]:
    return fetch_all(
        """
        SELECT
            inventory_lots.id AS inventory_lot_id,
            mine_sites.name AS mine_site,
            mine_sites.country,
            commodities.symbol AS commodity_symbol,
            commodities.name AS commodity_name,
            production_batches.batch_code,
            production_batches.production_date,
            production_batches.grade AS batch_grade,
            assay_results.grade AS assay_grade,
            assay_results.moisture_pct,
            assay_results.impurity_pct,
            inventory_lots.storage_location,
            inventory_lots.available_quantity,
            inventory_lots.reserved_quantity,
            inventory_lots.unit,
            inventory_lots.status
        FROM inventory_lots
        JOIN production_batches
            ON production_batches.id = inventory_lots.production_batch_id
        JOIN mine_sites
            ON mine_sites.id = production_batches.mine_site_id
        JOIN commodities
            ON commodities.id = production_batches.commodity_id
        LEFT JOIN assay_results
            ON assay_results.production_batch_id = production_batches.id
        ORDER BY production_batches.production_date DESC, mine_sites.name
        """
    )


def get_inventory_batch_options() -> list[dict[str, object]]:
    return fetch_all(
        """
        SELECT
            production_batches.id,
            production_batches.batch_code,
            production_batches.production_date,
            production_batches.unit,
            mine_sites.name AS mine_site,
            commodities.symbol AS commodity_symbol
        FROM production_batches
        JOIN mine_sites
            ON mine_sites.id = production_batches.mine_site_id
        JOIN commodities
            ON commodities.id = production_batches.commodity_id
        ORDER BY production_batches.production_date DESC, mine_sites.name
        """
    )


def get_production_batches() -> list[dict[str, object]]:
    return fetch_all(
        """
        SELECT
            production_batches.id AS production_batch_id,
            production_batches.batch_code,
            mine_sites.name AS mine_site,
            commodities.symbol AS commodity_symbol,
            commodities.name AS commodity_name,
            production_batches.production_date,
            production_batches.quantity,
            production_batches.unit,
            production_batches.grade,
            production_batches.status
        FROM production_batches
        JOIN mine_sites
            ON mine_sites.id = production_batches.mine_site_id
        JOIN commodities
            ON commodities.id = production_batches.commodity_id
        ORDER BY production_batches.production_date DESC, mine_sites.name, commodities.symbol
        """
    )


def get_production_batch_combinations() -> list[dict[str, object]]:
    return fetch_all(
        """
        SELECT
            mine_sites.name AS mine_site,
            commodities.symbol AS commodity_symbol,
            commodities.name AS commodity_name,
            production_batches.unit,
            COUNT(production_batches.id) AS batch_count,
            ROUND(SUM(production_batches.quantity), 2) AS produced_quantity,
            MIN(production_batches.production_date) AS first_production_date,
            MAX(production_batches.production_date) AS latest_production_date
        FROM production_batches
        JOIN mine_sites
            ON mine_sites.id = production_batches.mine_site_id
        JOIN commodities
            ON commodities.id = production_batches.commodity_id
        GROUP BY
            mine_sites.id,
            commodities.id,
            production_batches.unit
        ORDER BY mine_sites.name, commodities.symbol
        """
    )


def get_production_batch_form_options() -> dict[str, list[dict[str, object]]]:
    return {
        "mine_sites": fetch_all(
            """
            SELECT id, name, country
            FROM mine_sites
            WHERE status = 'active'
            ORDER BY name
            """
        ),
        "commodities": fetch_all(
            """
            SELECT id, symbol, name, unit
            FROM commodities
            ORDER BY symbol
            """
        ),
    }


def create_production_batch(
    mine_site_id: int,
    commodity_id: int,
    batch_code: str,
    production_date: str,
    quantity: float,
    unit: str,
    grade: float | None,
    status: str,
) -> int:
    return execute(
        """
        INSERT INTO production_batches (
            mine_site_id,
            commodity_id,
            batch_code,
            production_date,
            quantity,
            unit,
            grade,
            status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            mine_site_id,
            commodity_id,
            batch_code,
            production_date,
            quantity,
            unit,
            grade,
            status,
        ),
    )


def delete_production_batch(batch_id: int) -> tuple[int, str | None]:
    inventory_count = fetch_one(
        """
        SELECT COUNT(*) AS row_count
        FROM inventory_lots
        WHERE production_batch_id = ?
        """,
        (batch_id,),
    )
    if inventory_count and int(inventory_count["row_count"]) > 0:
        return 0, "has inventory lots"
    return delete_production_batch_unlinked(batch_id), None


def delete_production_batch_unlinked(batch_id: int) -> int:
    return execute_write(
        """
        DELETE FROM production_batches
        WHERE id = ?
        """,
        (batch_id,),
    )


def get_production_batch(batch_id: int) -> dict[str, object] | None:
    return fetch_one(
        """
        SELECT id, batch_code, unit
        FROM production_batches
        WHERE id = ?
        """,
        (batch_id,),
    )


def create_inventory_lot(
    production_batch_id: int,
    storage_location: str,
    available_quantity: float,
    reserved_quantity: float,
    unit: str,
    status: str,
) -> int:
    return execute(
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
            production_batch_id,
            storage_location,
            available_quantity,
            reserved_quantity,
            unit,
            status,
        ),
    )


def get_contract_form_options() -> dict[str, list[dict[str, object]]]:
    return {
        "buyers": fetch_all(
            """
            SELECT id, name, country, credit_rating
            FROM buyers
            ORDER BY name
            """
        ),
        "mine_sites": fetch_all(
            """
            SELECT id, name, country
            FROM mine_sites
            WHERE status = 'active'
            ORDER BY name
            """
        ),
        "commodities": fetch_all(
            """
            SELECT id, symbol, name, unit
            FROM commodities
            ORDER BY symbol
            """
        ),
    }


def create_contract(
    buyer_id: int,
    mine_site_id: int,
    commodity_id: int,
    contract_code: str,
    start_date: str,
    end_date: str | None,
    total_quantity: float,
    pricing_method: str,
    status: str,
    benchmark_symbol: str,
    premium_discount: float,
    currency: str,
    unit: str,
) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO supply_contracts (
                buyer_id,
                mine_site_id,
                commodity_id,
                contract_code,
                start_date,
                end_date,
                total_quantity,
                pricing_method,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                buyer_id,
                mine_site_id,
                commodity_id,
                contract_code,
                start_date,
                end_date,
                total_quantity,
                pricing_method,
                status,
            ),
        )
        contract_id = int(cursor.lastrowid)
        conn.execute(
            """
            INSERT INTO contract_pricing_terms (
                contract_id,
                benchmark_symbol,
                premium_discount,
                currency,
                unit
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (contract_id, benchmark_symbol, premium_discount, currency, unit),
        )
        conn.commit()
        return contract_id


def delete_contract(contract_id: int) -> tuple[int, str | None]:
    with get_connection() as conn:
        allocation_count = conn.execute(
            """
            SELECT COUNT(*)
            FROM contract_allocations
            WHERE contract_id = ?
            """,
            (contract_id,),
        ).fetchone()[0]
        if allocation_count:
            return 0, "has allocated inventory"

        deleted = conn.execute(
            """
            DELETE FROM supply_contracts
            WHERE id = ?
            """,
            (contract_id,),
        ).rowcount
        conn.commit()
        return int(deleted), None


def update_inventory_lot_field(lot_id: int, field: str, value: object) -> int:
    allowed_fields = {
        "storage_location",
        "available_quantity",
        "unit",
        "status",
    }
    if field not in allowed_fields:
        raise ValueError(f"Unsupported inventory_lot field: {field}")
    return execute_write(
        f"""
        UPDATE inventory_lots
        SET {field} = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (value, lot_id),
    )


def delete_inventory_lot(lot_id: int) -> int:
    return execute_write(
        """
        DELETE FROM inventory_lots
        WHERE id = ?
        """,
        (lot_id,),
    )


def apply_inventory_action(
    action: str,
    lot_ids: list[int],
    price: float = 0,
    premium: float = 0,
    quantity: float | None = None,
    contract_id: int | None = None,
) -> dict[str, object]:
    if action not in {"reserve", "release", "shipment", "offer", "contract"}:
        raise ValueError(f"Unsupported inventory action: {action}")
    if not lot_ids:
        return {"changed": 0, "skipped": [], "references": []}

    changed = 0
    skipped = []
    references = []
    today = date.today().isoformat()
    shipment_date = (date.today() + timedelta(days=7)).isoformat()

    with get_connection() as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        for lot_id in lot_ids:
            lot = _get_lot_for_action(conn, lot_id)
            if lot is None:
                skipped.append(f"{lot_id}: missing lot")
                continue

            available = float(lot["available_quantity"] or 0)
            reserved = float(lot["reserved_quantity"] or 0)
            unit = str(lot["unit"])

            if action == "reserve":
                if available <= 0:
                    skipped.append(f"{lot_id}: no available quantity")
                    continue
                reserve_quantity = float(quantity or 0)
                if reserve_quantity <= 0:
                    skipped.append(f"{lot_id}: enter a positive reserve quantity")
                    continue
                if reserve_quantity > available:
                    skipped.append(f"{lot_id}: reserve quantity exceeds available quantity")
                    continue
                conn.execute(
                    """
                    UPDATE inventory_lots
                    SET available_quantity = available_quantity - ?,
                        reserved_quantity = reserved_quantity + ?,
                        status = 'reserved',
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (reserve_quantity, reserve_quantity, lot_id),
                )
                references.append(f"reserved {reserve_quantity:g} {unit} from lot {lot_id}")
                changed += 1
                continue

            if action == "release":
                if reserved <= 0:
                    skipped.append(f"{lot_id}: no reserved quantity")
                    continue
                release_quantity = float(quantity or 0)
                if release_quantity <= 0:
                    skipped.append(f"{lot_id}: enter a positive release quantity")
                    continue
                if release_quantity > reserved:
                    skipped.append(f"{lot_id}: release quantity exceeds reserved quantity")
                    continue
                conn.execute(
                    """
                    UPDATE inventory_lots
                    SET available_quantity = available_quantity + ?,
                        reserved_quantity = reserved_quantity - ?,
                        status = CASE
                            WHEN reserved_quantity - ? > 0 THEN 'reserved'
                            ELSE 'in_stock'
                        END,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (release_quantity, release_quantity, release_quantity, lot_id),
                )
                references.append(f"released {release_quantity:g} {unit} from lot {lot_id}")
                changed += 1
                continue

            contract = _get_contract_for_lot(conn, lot, contract_id) if action == "contract" else _get_matching_contract(conn, lot)
            buyer = contract or _get_first_buyer(conn)
            if buyer is None:
                skipped.append(f"{lot_id}: no buyer available")
                continue

            actionable_quantity = reserved if reserved > 0 else available
            if actionable_quantity <= 0:
                skipped.append(f"{lot_id}: no quantity available")
                continue

            if action == "shipment":
                existing_shipment = _get_open_shipment_for_lot(conn, lot_id)
                if existing_shipment is not None:
                    skipped.append(
                        f"{lot_id}: already has shipment {existing_shipment['tracking_reference']}"
                    )
                    continue
                reference = _next_reference(conn, "shipments", "tracking_reference", "SHIP-ACT")
                if reserved <= 0:
                    conn.execute(
                        """
                        UPDATE inventory_lots
                        SET available_quantity = available_quantity - ?,
                            reserved_quantity = reserved_quantity + ?,
                            status = 'reserved',
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                        """,
                        (actionable_quantity, actionable_quantity, lot_id),
                    )
                conn.execute(
                    """
                    INSERT INTO shipments (
                        inventory_lot_id,
                        buyer_id,
                        shipment_date,
                        destination_port,
                        quantity,
                        unit,
                        status,
                        tracking_reference
                    )
                    VALUES (?, ?, ?, ?, ?, ?, 'planned', ?)
                    """,
                    (
                        lot_id,
                        buyer["buyer_id"],
                        shipment_date,
                        _default_destination(buyer),
                        actionable_quantity,
                        unit,
                        reference,
                    ),
                )
                _sync_inventory_lot_status(conn, lot_id)
                references.append(reference)
                changed += 1
                continue

            if action == "offer":
                reference = _next_reference(conn, "inventory_offers", "offer_reference", "OFFER")
                conn.execute(
                    """
                    INSERT INTO inventory_offers (
                        inventory_lot_id,
                        buyer_id,
                        offer_date,
                        quantity,
                        unit,
                        price,
                        currency,
                        status,
                        offer_reference
                    )
                    VALUES (?, ?, ?, ?, ?, ?, 'USD', 'draft', ?)
                    """,
                    (
                        lot_id,
                        buyer["buyer_id"],
                        today,
                        actionable_quantity,
                        unit,
                        max(0.0, float(price or 0) + float(premium or 0)),
                        reference,
                    ),
                )
                references.append(reference)
                changed += 1
                continue

            if action == "contract":
                if contract is None:
                    skipped.append(f"{lot_id}: no matching active contract")
                    continue
                allocation_quantity = min(actionable_quantity, float(contract["remaining_quantity"] or actionable_quantity))
                if allocation_quantity <= 0:
                    skipped.append(f"{lot_id}: matching contract has no remaining quantity")
                    continue
                conn.execute(
                    """
                    INSERT INTO contract_allocations (
                        contract_id,
                        inventory_lot_id,
                        allocated_quantity,
                        unit,
                        status
                    )
                    VALUES (?, ?, ?, ?, 'allocated')
                    ON CONFLICT(contract_id, inventory_lot_id)
                    DO UPDATE SET
                        allocated_quantity = excluded.allocated_quantity,
                        unit = excluded.unit,
                        status = 'allocated'
                    """,
                    (
                        contract["contract_id"],
                        lot_id,
                        allocation_quantity,
                        unit,
                    ),
                )
                reserve_from_available = max(0.0, allocation_quantity - reserved)
                if reserve_from_available > 0:
                    conn.execute(
                        """
                        UPDATE inventory_lots
                        SET available_quantity = available_quantity - ?,
                            reserved_quantity = reserved_quantity + ?,
                            status = 'reserved',
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                        """,
                        (reserve_from_available, reserve_from_available, lot_id),
                    )
                _sync_inventory_lot_status(conn, lot_id)
                references.append(contract["contract_code"])
                changed += 1

        conn.commit()

    return {"changed": changed, "skipped": skipped, "references": references}


def _get_lot_for_action(conn: sqlite3.Connection, lot_id: int) -> sqlite3.Row | None:
    return conn.execute(
        """
        SELECT
            inventory_lots.*,
            production_batches.batch_code,
            production_batches.mine_site_id,
            production_batches.commodity_id,
            mine_sites.country AS mine_country,
            commodities.symbol AS commodity_symbol
        FROM inventory_lots
        JOIN production_batches
            ON production_batches.id = inventory_lots.production_batch_id
        JOIN mine_sites
            ON mine_sites.id = production_batches.mine_site_id
        JOIN commodities
            ON commodities.id = production_batches.commodity_id
        WHERE inventory_lots.id = ?
        """,
        (lot_id,),
    ).fetchone()


def _get_matching_contract(conn: sqlite3.Connection, lot: sqlite3.Row) -> sqlite3.Row | None:
    return conn.execute(
        """
        SELECT
            supply_contracts.id AS contract_id,
            supply_contracts.contract_code,
            supply_contracts.buyer_id,
            buyers.name AS buyer_name,
            buyers.country AS buyer_country,
            supply_contracts.total_quantity
                - COALESCE(SUM(contract_allocations.allocated_quantity), 0) AS remaining_quantity
        FROM supply_contracts
        JOIN buyers
            ON buyers.id = supply_contracts.buyer_id
        LEFT JOIN contract_allocations
            ON contract_allocations.contract_id = supply_contracts.id
        WHERE supply_contracts.mine_site_id = ?
          AND supply_contracts.commodity_id = ?
          AND supply_contracts.status = 'active'
        GROUP BY supply_contracts.id, buyers.id
        HAVING remaining_quantity > 0
        ORDER BY supply_contracts.start_date, supply_contracts.id
        LIMIT 1
        """,
        (lot["mine_site_id"], lot["commodity_id"]),
    ).fetchone()


def _get_contract_for_lot(
    conn: sqlite3.Connection,
    lot: sqlite3.Row,
    contract_id: int | None,
) -> sqlite3.Row | None:
    if contract_id is None:
        return _get_matching_contract(conn, lot)
    return conn.execute(
        """
        SELECT
            supply_contracts.id AS contract_id,
            supply_contracts.contract_code,
            supply_contracts.buyer_id,
            buyers.name AS buyer_name,
            buyers.country AS buyer_country,
            supply_contracts.total_quantity
                - COALESCE(SUM(contract_allocations.allocated_quantity), 0) AS remaining_quantity
        FROM supply_contracts
        JOIN buyers
            ON buyers.id = supply_contracts.buyer_id
        LEFT JOIN contract_allocations
            ON contract_allocations.contract_id = supply_contracts.id
        WHERE supply_contracts.id = ?
          AND supply_contracts.mine_site_id = ?
          AND supply_contracts.commodity_id = ?
          AND supply_contracts.status = 'active'
        GROUP BY supply_contracts.id, buyers.id
        HAVING remaining_quantity > 0
        """,
        (contract_id, lot["mine_site_id"], lot["commodity_id"]),
    ).fetchone()


def get_contract_options_for_lots(lot_ids: list[int]) -> list[dict[str, object]]:
    if not lot_ids:
        return []
    placeholders = ", ".join("?" for _ in lot_ids)
    return fetch_all(
        f"""
        WITH selected_lots AS (
            SELECT
                inventory_lots.id,
                production_batches.mine_site_id,
                production_batches.commodity_id
            FROM inventory_lots
            JOIN production_batches
                ON production_batches.id = inventory_lots.production_batch_id
            WHERE inventory_lots.id IN ({placeholders})
        ),
        selected_pairs AS (
            SELECT DISTINCT mine_site_id, commodity_id
            FROM selected_lots
        ),
        allocation_totals AS (
            SELECT contract_id, SUM(allocated_quantity) AS allocated_quantity
            FROM contract_allocations
            GROUP BY contract_id
        )
        SELECT
            supply_contracts.id AS contract_id,
            supply_contracts.contract_code,
            buyers.name AS buyer,
            mine_sites.name AS mine_site,
            commodities.symbol AS commodity_symbol,
            ROUND(
                supply_contracts.total_quantity - COALESCE(allocation_totals.allocated_quantity, 0),
                2
            ) AS remaining_quantity,
            commodities.unit
        FROM supply_contracts
        JOIN selected_pairs
            ON selected_pairs.mine_site_id = supply_contracts.mine_site_id
           AND selected_pairs.commodity_id = supply_contracts.commodity_id
        JOIN buyers
            ON buyers.id = supply_contracts.buyer_id
        JOIN mine_sites
            ON mine_sites.id = supply_contracts.mine_site_id
        JOIN commodities
            ON commodities.id = supply_contracts.commodity_id
        LEFT JOIN allocation_totals
            ON allocation_totals.contract_id = supply_contracts.id
        WHERE supply_contracts.status = 'active'
          AND supply_contracts.total_quantity - COALESCE(allocation_totals.allocated_quantity, 0) > 0
        ORDER BY mine_sites.name, commodities.symbol, supply_contracts.start_date, supply_contracts.id
        """,
        lot_ids,
    )


def _get_open_shipment_for_lot(conn: sqlite3.Connection, lot_id: int) -> sqlite3.Row | None:
    return conn.execute(
        """
        SELECT tracking_reference, status
        FROM shipments
        WHERE inventory_lot_id = ?
          AND status IN ('planned', 'loaded', 'in_transit', 'shipping')
        ORDER BY shipment_date DESC, id DESC
        LIMIT 1
        """,
        (lot_id,),
    ).fetchone()


def _get_first_buyer(conn: sqlite3.Connection) -> sqlite3.Row | None:
    return conn.execute(
        """
        SELECT
            buyers.id AS buyer_id,
            buyers.name AS buyer_name,
            buyers.country AS buyer_country
        FROM buyers
        ORDER BY buyers.id
        LIMIT 1
        """
    ).fetchone()


def _next_reference(conn: sqlite3.Connection, table: str, column: str, prefix: str) -> str:
    row = conn.execute(f"SELECT COALESCE(MAX(id), 0) + 1 FROM {table}").fetchone()
    sequence = int(row[0])
    while True:
        reference = f"{prefix}-{date.today():%y%m%d}-{sequence:04d}"
        exists = conn.execute(
            f"SELECT 1 FROM {table} WHERE {column} = ?",
            (reference,),
        ).fetchone()
        if not exists:
            return reference
        sequence += 1


def _default_destination(buyer: sqlite3.Row) -> str:
    country = str(buyer["buyer_country"] or "").strip()
    destinations = {
        "Japan": "Yokohama",
        "China": "Yantian",
        "Switzerland": "Zurich",
        "South Korea": "Busan",
        "Canada": "Montreal",
    }
    return destinations.get(country, country or "TBD")


def get_production_by_site_and_commodity() -> list[dict[str, object]]:
    return fetch_all(
        """
        SELECT
            mine_sites.name AS mine_site,
            commodities.symbol AS commodity_symbol,
            commodities.name AS commodity_name,
            production_batches.unit,
            COUNT(production_batches.id) AS batch_count,
            ROUND(SUM(production_batches.quantity), 2) AS produced_quantity,
            ROUND(AVG(production_batches.grade), 2) AS average_grade
        FROM production_batches
        JOIN mine_sites
            ON mine_sites.id = production_batches.mine_site_id
        JOIN commodities
            ON commodities.id = production_batches.commodity_id
        GROUP BY
            mine_sites.name,
            commodities.symbol,
            commodities.name,
            production_batches.unit
        ORDER BY produced_quantity DESC
        """
    )


def get_contract_exposure() -> list[dict[str, object]]:
    return fetch_all(
        """
        WITH shipment_totals AS (
            SELECT buyer_id, SUM(quantity) AS shipped_quantity
            FROM shipments
            GROUP BY buyer_id
        ),
        allocation_totals AS (
            SELECT contract_id, SUM(allocated_quantity) AS allocated_quantity
            FROM contract_allocations
            GROUP BY contract_id
        )
        SELECT
            supply_contracts.id AS contract_id,
            supply_contracts.contract_code,
            buyers.name AS buyer,
            buyers.country AS buyer_country,
            buyers.credit_rating,
            mine_sites.name AS mine_site,
            commodities.symbol AS commodity_symbol,
            supply_contracts.total_quantity,
            commodities.unit,
            supply_contracts.pricing_method,
            contract_pricing_terms.benchmark_symbol,
            contract_pricing_terms.premium_discount,
            contract_pricing_terms.currency,
            COALESCE(shipment_totals.shipped_quantity, 0) AS shipped_quantity,
            COALESCE(allocation_totals.allocated_quantity, 0) AS allocated_quantity,
            ROUND(
                supply_contracts.total_quantity - COALESCE(allocation_totals.allocated_quantity, 0),
                2
            ) AS remaining_quantity,
            supply_contracts.status
        FROM supply_contracts
        JOIN buyers
            ON buyers.id = supply_contracts.buyer_id
        JOIN mine_sites
            ON mine_sites.id = supply_contracts.mine_site_id
        JOIN commodities
            ON commodities.id = supply_contracts.commodity_id
        LEFT JOIN contract_pricing_terms
            ON contract_pricing_terms.contract_id = supply_contracts.id
        LEFT JOIN shipment_totals
            ON shipment_totals.buyer_id = buyers.id
        LEFT JOIN allocation_totals
            ON allocation_totals.contract_id = supply_contracts.id
        GROUP BY
            supply_contracts.id,
            buyers.id,
            mine_sites.id,
            commodities.id,
            contract_pricing_terms.id,
            shipment_totals.shipped_quantity,
            allocation_totals.allocated_quantity
        ORDER BY remaining_quantity DESC
        """
    )


def get_contract_allocations() -> list[dict[str, object]]:
    return fetch_all(
        """
        SELECT
            contract_allocations.id AS allocation_id,
            supply_contracts.contract_code,
            buyers.name AS buyer,
            mine_sites.name AS mine_site,
            commodities.symbol AS commodity_symbol,
            production_batches.batch_code,
            inventory_lots.storage_location,
            contract_allocations.allocated_quantity,
            contract_allocations.unit,
            contract_allocations.status AS allocation_status,
            inventory_lots.status AS inventory_status,
            supply_contracts.status AS contract_status,
            contract_allocations.created_at
        FROM contract_allocations
        JOIN supply_contracts
            ON supply_contracts.id = contract_allocations.contract_id
        JOIN buyers
            ON buyers.id = supply_contracts.buyer_id
        JOIN inventory_lots
            ON inventory_lots.id = contract_allocations.inventory_lot_id
        JOIN production_batches
            ON production_batches.id = inventory_lots.production_batch_id
        JOIN mine_sites
            ON mine_sites.id = production_batches.mine_site_id
        JOIN commodities
            ON commodities.id = production_batches.commodity_id
        ORDER BY contract_allocations.created_at DESC, contract_allocations.id DESC
        """
    )


def get_shipment_status() -> list[dict[str, object]]:
    return fetch_all(
        """
        SELECT
            shipments.id AS shipment_id,
            shipments.tracking_reference,
            shipments.shipment_date,
            shipments.status,
            buyers.name AS buyer,
            shipments.destination_port,
            mine_sites.name AS mine_site,
            commodities.symbol AS commodity_symbol,
            production_batches.batch_code,
            shipments.quantity,
            shipments.unit
        FROM shipments
        JOIN buyers
            ON buyers.id = shipments.buyer_id
        JOIN inventory_lots
            ON inventory_lots.id = shipments.inventory_lot_id
        JOIN production_batches
            ON production_batches.id = inventory_lots.production_batch_id
        JOIN mine_sites
            ON mine_sites.id = production_batches.mine_site_id
        JOIN commodities
            ON commodities.id = production_batches.commodity_id
        ORDER BY shipments.shipment_date DESC
        """
    )


def delete_shipment(shipment_id: int) -> int:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT inventory_lot_id FROM shipments WHERE id = ?",
            (shipment_id,),
        ).fetchone()
        deleted = conn.execute(
            """
            DELETE FROM shipments
            WHERE id = ?
            """,
            (shipment_id,),
        ).rowcount
        if row is not None:
            _sync_inventory_lot_status(conn, int(row["inventory_lot_id"]))
        conn.commit()
        return deleted


def delete_shipment_by_reference(tracking_reference: str) -> int:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT inventory_lot_id FROM shipments WHERE tracking_reference = ?",
            (tracking_reference,),
        ).fetchone()
        deleted = conn.execute(
            """
            DELETE FROM shipments
            WHERE tracking_reference = ?
            """,
            (tracking_reference,),
        ).rowcount
        if row is not None:
            _sync_inventory_lot_status(conn, int(row["inventory_lot_id"]))
        conn.commit()
        return deleted


def update_shipment_status(shipment_id: int, status: str) -> int:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT inventory_lot_id, status AS old_status
            FROM shipments
            WHERE id = ?
            """,
            (shipment_id,),
        ).fetchone()
        updated = conn.execute(
            """
            UPDATE shipments
            SET status = ?
            WHERE id = ?
            """,
            (status, shipment_id),
        ).rowcount
        if row is not None:
            if status in {"planned", "shipping"} and str(row["old_status"]) != "shipped":
                _apply_shipment_reservation(conn, shipment_id)
            if status == "shipped" and str(row["old_status"]) != "shipped":
                _apply_shipment_completion(conn, shipment_id)
            _sync_inventory_lot_status(conn, int(row["inventory_lot_id"]))
        conn.commit()
        return updated


def sync_inventory_lot_statuses() -> int:
    synced = 0
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT DISTINCT inventory_lot_id
            FROM shipments
            """
        ).fetchall()
        for row in rows:
            synced += _sync_inventory_lot_status(conn, int(row["inventory_lot_id"]))
        conn.commit()
    return synced


def _sync_inventory_lot_status(conn: sqlite3.Connection, lot_id: int) -> int:
    shipment_rows = conn.execute(
        """
        SELECT status
        FROM shipments
        WHERE inventory_lot_id = ?
        """,
        (lot_id,),
    ).fetchall()
    lot = conn.execute(
        """
        SELECT available_quantity, reserved_quantity, status
        FROM inventory_lots
        WHERE id = ?
        """,
        (lot_id,),
    ).fetchone()
    if lot is None:
        return 0

    shipment_statuses = {str(row["status"]) for row in shipment_rows}
    available = float(lot["available_quantity"] or 0)
    reserved = float(lot["reserved_quantity"] or 0)

    if shipment_statuses.intersection({"shipping", "in_transit", "loaded"}):
        next_status = "in_transit"
    elif "planned" in shipment_statuses:
        next_status = "planned_shipping"
    elif reserved > 0:
        next_status = "reserved"
    elif available <= 0:
        next_status = "shipped"
    else:
        next_status = "in_stock"

    if str(lot["status"]) == next_status:
        return 0
    return conn.execute(
        """
        UPDATE inventory_lots
        SET status = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (next_status, lot_id),
    ).rowcount


def _apply_shipment_completion(conn: sqlite3.Connection, shipment_id: int) -> int:
    shipment = conn.execute(
        """
        SELECT inventory_lot_id, quantity
        FROM shipments
        WHERE id = ?
        """,
        (shipment_id,),
    ).fetchone()
    if shipment is None:
        return 0

    lot = conn.execute(
        """
        SELECT available_quantity, reserved_quantity
        FROM inventory_lots
        WHERE id = ?
        """,
        (shipment["inventory_lot_id"],),
    ).fetchone()
    if lot is None:
        return 0

    quantity = max(0.0, float(shipment["quantity"] or 0))
    reserved = max(0.0, float(lot["reserved_quantity"] or 0))
    available = max(0.0, float(lot["available_quantity"] or 0))
    reserved_drawdown = min(reserved, quantity)
    remaining_drawdown = max(0.0, quantity - reserved_drawdown)
    next_reserved = reserved - reserved_drawdown
    next_available = max(0.0, available - remaining_drawdown)

    return conn.execute(
        """
        UPDATE inventory_lots
        SET available_quantity = ?,
            reserved_quantity = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (next_available, next_reserved, shipment["inventory_lot_id"]),
    ).rowcount


def _apply_shipment_reservation(conn: sqlite3.Connection, shipment_id: int) -> int:
    shipment = conn.execute(
        """
        SELECT inventory_lot_id, quantity
        FROM shipments
        WHERE id = ?
        """,
        (shipment_id,),
    ).fetchone()
    if shipment is None:
        return 0

    lot = conn.execute(
        """
        SELECT available_quantity, reserved_quantity
        FROM inventory_lots
        WHERE id = ?
        """,
        (shipment["inventory_lot_id"],),
    ).fetchone()
    if lot is None:
        return 0

    quantity = max(0.0, float(shipment["quantity"] or 0))
    reserved = max(0.0, float(lot["reserved_quantity"] or 0))
    available = max(0.0, float(lot["available_quantity"] or 0))
    reservation_shortfall = max(0.0, quantity - reserved)
    reserve_from_available = min(available, reservation_shortfall)
    if reserve_from_available <= 0:
        return 0

    return conn.execute(
        """
        UPDATE inventory_lots
        SET available_quantity = available_quantity - ?,
            reserved_quantity = reserved_quantity + ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (reserve_from_available, reserve_from_available, shipment["inventory_lot_id"]),
    ).rowcount


def get_cost_summary() -> list[dict[str, object]]:
    return fetch_all(
        """
        SELECT
            mine_sites.name AS mine_site,
            commodities.symbol AS commodity_symbol,
            operating_costs.currency,
            ROUND(SUM(operating_costs.amount), 2) AS total_operating_cost,
            COUNT(operating_costs.id) AS cost_line_count
        FROM operating_costs
        JOIN mine_sites
            ON mine_sites.id = operating_costs.mine_site_id
        LEFT JOIN commodities
            ON commodities.id = operating_costs.commodity_id
        GROUP BY mine_sites.name, commodities.symbol, operating_costs.currency
        ORDER BY total_operating_cost DESC
        """
    )


def get_cost_lines(site: str = "All", commodity: str = "All") -> list[dict[str, object]]:
    filters = []
    params = []

    if site != "All":
        filters.append("mine_sites.name = ?")
        params.append(site)
    if commodity != "All":
        filters.append("commodities.symbol = ?")
        params.append(commodity)

    where_clause = ""
    if filters:
        where_clause = "WHERE " + " AND ".join(filters)

    return fetch_all(
        f"""
        SELECT
            operating_costs.cost_date,
            operating_costs.cost_type,
            operating_costs.amount,
            operating_costs.currency,
            operating_costs.notes,
            mine_sites.name AS mine_site,
            commodities.symbol AS commodity_symbol
        FROM operating_costs
        JOIN mine_sites
            ON mine_sites.id = operating_costs.mine_site_id
        LEFT JOIN commodities
            ON commodities.id = operating_costs.commodity_id
        {where_clause}
        ORDER BY operating_costs.amount DESC
        """,
        params,
    )


def get_latest_market_prices() -> list[dict[str, object]]:
    return fetch_all(
        """
        WITH latest_price_dates AS (
            SELECT
                commodity_id,
                benchmark_symbol,
                MAX(price_date) AS price_date
            FROM market_prices
            GROUP BY commodity_id, benchmark_symbol
        )
        SELECT
            commodities.symbol AS commodity_symbol,
            commodities.name AS commodity_name,
            market_prices.benchmark_symbol,
            market_prices.price_date,
            market_prices.price,
            market_prices.currency,
            market_prices.unit,
            market_prices.source
        FROM market_prices
        JOIN latest_price_dates
            ON latest_price_dates.commodity_id = market_prices.commodity_id
           AND latest_price_dates.benchmark_symbol = market_prices.benchmark_symbol
           AND latest_price_dates.price_date = market_prices.price_date
        JOIN commodities
            ON commodities.id = market_prices.commodity_id
        ORDER BY commodities.symbol
        """
    )


def get_latest_market_price_map() -> dict[str, dict[str, object]]:
    return {
        row["commodity_symbol"]: row
        for row in get_latest_market_prices()
    }


def get_default_market_price(commodity_symbol: str | None) -> float:
    if not commodity_symbol or commodity_symbol == "All":
        return 0

    row = fetch_one(
        """
        SELECT market_prices.price
        FROM market_prices
        JOIN commodities
            ON commodities.id = market_prices.commodity_id
        WHERE commodities.symbol = ?
        ORDER BY market_prices.price_date DESC
        LIMIT 1
        """,
        (commodity_symbol,),
    )
    return float(row["price"]) if row else 0


def get_environmental_summary() -> list[dict[str, object]]:
    return fetch_all(
        """
        SELECT
            mine_sites.name AS mine_site,
            mine_sites.country,
            environmental_metrics.metric_date,
            environmental_metrics.water_usage,
            environmental_metrics.energy_usage,
            environmental_metrics.co2_emissions,
            environmental_metrics.waste_generated
        FROM environmental_metrics
        JOIN mine_sites
            ON mine_sites.id = environmental_metrics.mine_site_id
        ORDER BY environmental_metrics.co2_emissions DESC
        """
    )
