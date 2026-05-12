import sqlite3
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "database" / "mining_trading.db"
SCRIPTS_DIR = ROOT / "scripts"

sys.path.insert(0, str(SCRIPTS_DIR))
from init_db import main as run_migrations  # noqa: E402


def get_or_create(
    conn: sqlite3.Connection,
    table: str,
    lookup: dict[str, object],
    values: dict[str, object],
) -> int:
    where_clause = " AND ".join(f"{column} = ?" for column in lookup)
    existing = conn.execute(
        f"SELECT id FROM {table} WHERE {where_clause}",
        tuple(lookup.values()),
    ).fetchone()

    if existing:
        return int(existing[0])

    row = {**lookup, **values}
    columns = ", ".join(row.keys())
    placeholders = ", ".join("?" for _ in row)
    cursor = conn.execute(
        f"INSERT INTO {table} ({columns}) VALUES ({placeholders})",
        tuple(row.values()),
    )
    return int(cursor.lastrowid)


def seed_mine_sites(conn: sqlite3.Connection) -> dict[str, int]:
    sites = [
        {
            "name": "Pilbara Iron Ridge",
            "country": "Australia",
            "region": "Western Australia",
            "latitude": -22.6939,
            "longitude": 118.7104,
            "status": "active",
            "operator_name": "Northwest Minerals",
        },
        {
            "name": "Goldfields Aurora",
            "country": "Australia",
            "region": "Western Australia",
            "latitude": -30.7490,
            "longitude": 121.4660,
            "status": "active",
            "operator_name": "Aurora Metals",
        },
        {
            "name": "Atacama Lithium Basin",
            "country": "Chile",
            "region": "Antofagasta",
            "latitude": -23.5000,
            "longitude": -68.2500,
            "status": "active",
            "operator_name": "Andes Lithium Co",
        },
        {
            "name": "Copperbelt Central",
            "country": "Zambia",
            "region": "Copperbelt",
            "latitude": -12.8050,
            "longitude": 28.2130,
            "status": "active",
            "operator_name": "Central Copper Mining",
        },
        {
            "name": "Quebec Nickel North",
            "country": "Canada",
            "region": "Quebec",
            "latitude": 52.9399,
            "longitude": -73.5491,
            "status": "active",
            "operator_name": "Boreal Battery Metals",
        },
        {
            "name": "Bowen Basin Coal South",
            "country": "Australia",
            "region": "Queensland",
            "latitude": -23.5200,
            "longitude": 148.1600,
            "status": "active",
            "operator_name": "Eastern Coal Resources",
        },
    ]

    return {
        site["name"]: get_or_create(
            conn,
            "mine_sites",
            {"name": site["name"], "country": site["country"]},
            {key: value for key, value in site.items() if key not in {"name", "country"}},
        )
        for site in sites
    }


def seed_commodities(conn: sqlite3.Connection) -> dict[str, int]:
    commodities = [
        {"symbol": "FE62", "name": "Iron Ore 62% Fe", "unit": "dmt", "category": "bulk"},
        {"symbol": "AU", "name": "Gold Doré", "unit": "oz", "category": "precious"},
        {"symbol": "LI2CO3", "name": "Lithium Carbonate", "unit": "t", "category": "battery"},
        {"symbol": "CU", "name": "Copper Concentrate", "unit": "t", "category": "base"},
        {"symbol": "NI", "name": "Nickel Sulphide Concentrate", "unit": "t", "category": "battery"},
        {"symbol": "HCC", "name": "Hard Coking Coal", "unit": "t", "category": "bulk"},
    ]

    return {
        commodity["symbol"]: get_or_create(
            conn,
            "commodities",
            {"symbol": commodity["symbol"]},
            {key: value for key, value in commodity.items() if key != "symbol"},
        )
        for commodity in commodities
    }


def seed_buyers(conn: sqlite3.Connection) -> dict[str, int]:
    buyers = [
        {
            "name": "Kobe Steel Procurement",
            "country": "Japan",
            "buyer_type": "steel mill",
            "credit_rating": "A",
        },
        {
            "name": "Shenzhen Battery Materials",
            "country": "China",
            "buyer_type": "processor",
            "credit_rating": "BBB+",
        },
        {
            "name": "Zurich Metals Trading",
            "country": "Switzerland",
            "buyer_type": "trading house",
            "credit_rating": "A-",
        },
        {
            "name": "Busan Smelting Group",
            "country": "South Korea",
            "buyer_type": "smelter",
            "credit_rating": "BBB",
        },
        {
            "name": "Toronto Battery Metals Desk",
            "country": "Canada",
            "buyer_type": "trading desk",
            "credit_rating": "A-",
        },
        {
            "name": "JFE Coal Procurement",
            "country": "Japan",
            "buyer_type": "steel mill",
            "credit_rating": "A",
        },
    ]

    return {
        buyer["name"]: get_or_create(
            conn,
            "buyers",
            {"name": buyer["name"], "country": buyer["country"]},
            {key: value for key, value in buyer.items() if key not in {"name", "country"}},
        )
        for buyer in buyers
    }


def seed_mining_assets(conn: sqlite3.Connection, site_ids: dict[str, int]) -> None:
    assets = [
        ("Pilbara Iron Ridge", "Haul Truck Fleet A", "haul truck", "Caterpillar", "793F", "PIR-HT-001", "active", "2022-05-18"),
        ("Pilbara Iron Ridge", "Crusher Line 2", "crusher", "Metso", "Superior MKIII", "PIR-CR-002", "active", "2021-09-10"),
        ("Goldfields Aurora", "Underground Drill Jumbo", "drill", "Sandvik", "DD422i", "GFA-DR-011", "maintenance", "2020-03-22"),
        ("Atacama Lithium Basin", "Evaporation Pond North", "processing pond", "In-house", "Pond-N", "ALB-EP-004", "active", "2019-11-04"),
        ("Copperbelt Central", "Flotation Circuit 1", "processing plant", "FLSmidth", "RC-300", "CBC-FL-001", "active", "2023-02-16"),
        ("Quebec Nickel North", "Mobile Crusher Unit", "crusher", "Sandvik", "UJ440i", "QNN-CR-009", "active", "2022-08-12"),
        ("Quebec Nickel North", "Concentrate Dryer", "processing plant", "Outotec", "CD-120", "QNN-DR-002", "active", "2021-06-29"),
        ("Bowen Basin Coal South", "Dragline East", "dragline", "Komatsu", "P&H 9020XPC", "BBC-DL-014", "active", "2018-10-05"),
        ("Bowen Basin Coal South", "Coal Wash Plant 1", "wash plant", "Sedgman", "CPP-450", "BBC-WP-001", "maintenance", "2020-01-17"),
    ]

    for site_name, asset_name, asset_type, manufacturer, model, serial_number, status, acquired_at in assets:
        get_or_create(
            conn,
            "mining_assets",
            {"serial_number": serial_number},
            {
                "mine_site_id": site_ids[site_name],
                "asset_name": asset_name,
                "asset_type": asset_type,
                "manufacturer": manufacturer,
                "model": model,
                "status": status,
                "acquired_at": acquired_at,
            },
        )


def seed_production_batches(
    conn: sqlite3.Connection,
    site_ids: dict[str, int],
    commodity_ids: dict[str, int],
) -> dict[str, int]:
    batches = [
        ("PIR-FE62-2026-04-01", "Pilbara Iron Ridge", "FE62", "2026-04-01", 185000.0, "dmt", 62.4, "available"),
        ("PIR-FE62-2026-04-15", "Pilbara Iron Ridge", "FE62", "2026-04-15", 172500.0, "dmt", 61.9, "partially_reserved"),
        ("GFA-AU-2026-04-03", "Goldfields Aurora", "AU", "2026-04-03", 8200.0, "oz", 94.8, "available"),
        ("GFA-AU-2026-04-18", "Goldfields Aurora", "AU", "2026-04-18", 7600.0, "oz", 95.1, "reserved"),
        ("ALB-LI2CO3-2026-04-05", "Atacama Lithium Basin", "LI2CO3", "2026-04-05", 4200.0, "t", 99.2, "available"),
        ("ALB-LI2CO3-2026-04-20", "Atacama Lithium Basin", "LI2CO3", "2026-04-20", 3900.0, "t", 99.0, "partially_reserved"),
        ("CBC-CU-2026-04-07", "Copperbelt Central", "CU", "2026-04-07", 14500.0, "t", 28.6, "available"),
        ("CBC-CU-2026-04-21", "Copperbelt Central", "CU", "2026-04-21", 13200.0, "t", 29.1, "in_transit"),
        ("QNN-NI-2026-04-09", "Quebec Nickel North", "NI", "2026-04-09", 6800.0, "t", 13.4, "available"),
        ("QNN-NI-2026-04-24", "Quebec Nickel North", "NI", "2026-04-24", 7200.0, "t", 13.7, "partially_reserved"),
        ("BBC-HCC-2026-04-10", "Bowen Basin Coal South", "HCC", "2026-04-10", 96000.0, "t", 72.5, "available"),
        ("BBC-HCC-2026-04-25", "Bowen Basin Coal South", "HCC", "2026-04-25", 104000.0, "t", 73.1, "reserved"),
    ]

    batch_ids = {}
    for batch_code, site_name, symbol, production_date, quantity, unit, grade, status in batches:
        batch_ids[batch_code] = get_or_create(
            conn,
            "production_batches",
            {"batch_code": batch_code},
            {
                "mine_site_id": site_ids[site_name],
                "commodity_id": commodity_ids[symbol],
                "production_date": production_date,
                "quantity": quantity,
                "unit": unit,
                "grade": grade,
                "status": status,
            },
        )
    return batch_ids


def seed_assays_and_inventory(conn: sqlite3.Connection, batch_ids: dict[str, int]) -> None:
    assay_rows = [
        ("PIR-FE62-2026-04-01", "SGS Perth", "2026-04-02", 62.4, 7.8, 3.1),
        ("PIR-FE62-2026-04-15", "SGS Perth", "2026-04-16", 61.9, 8.1, 3.4),
        ("GFA-AU-2026-04-03", "ALS Kalgoorlie", "2026-04-04", 94.8, 0.4, 1.2),
        ("GFA-AU-2026-04-18", "ALS Kalgoorlie", "2026-04-19", 95.1, 0.3, 1.0),
        ("ALB-LI2CO3-2026-04-05", "Bureau Veritas Antofagasta", "2026-04-06", 99.2, 0.2, 0.5),
        ("ALB-LI2CO3-2026-04-20", "Bureau Veritas Antofagasta", "2026-04-21", 99.0, 0.2, 0.7),
        ("CBC-CU-2026-04-07", "Intertek Kitwe", "2026-04-08", 28.6, 9.4, 4.8),
        ("CBC-CU-2026-04-21", "Intertek Kitwe", "2026-04-22", 29.1, 9.1, 4.4),
        ("QNN-NI-2026-04-09", "Bureau Veritas Quebec", "2026-04-10", 13.4, 6.8, 5.3),
        ("QNN-NI-2026-04-24", "Bureau Veritas Quebec", "2026-04-25", 13.7, 6.5, 5.0),
        ("BBC-HCC-2026-04-10", "ALS Brisbane", "2026-04-11", 72.5, 8.9, 9.8),
        ("BBC-HCC-2026-04-25", "ALS Brisbane", "2026-04-26", 73.1, 8.4, 9.5),
    ]

    for batch_code, lab_name, sample_date, grade, moisture_pct, impurity_pct in assay_rows:
        get_or_create(
            conn,
            "assay_results",
            {
                "production_batch_id": batch_ids[batch_code],
                "lab_name": lab_name,
                "sample_date": sample_date,
            },
            {
                "grade": grade,
                "moisture_pct": moisture_pct,
                "impurity_pct": impurity_pct,
                "certificate_url": f"https://example.local/certificates/{batch_code}.pdf",
            },
        )

    inventory_rows = [
        ("PIR-FE62-2026-04-01", "Port Hedland Yard A", 120000.0, 65000.0, "dmt", "in_stock"),
        ("PIR-FE62-2026-04-15", "Port Hedland Yard B", 92500.0, 80000.0, "dmt", "reserved"),
        ("GFA-AU-2026-04-03", "Perth Secure Vault", 8200.0, 0.0, "oz", "in_stock"),
        ("GFA-AU-2026-04-18", "Perth Secure Vault", 1600.0, 6000.0, "oz", "reserved"),
        ("ALB-LI2CO3-2026-04-05", "Antofagasta Warehouse 3", 2400.0, 1800.0, "t", "in_stock"),
        ("ALB-LI2CO3-2026-04-20", "Antofagasta Warehouse 4", 2100.0, 1800.0, "t", "reserved"),
        ("CBC-CU-2026-04-07", "Dar es Salaam Bonded Store", 9400.0, 5100.0, "t", "in_stock"),
        ("CBC-CU-2026-04-21", "Rail Transfer Hub", 0.0, 13200.0, "t", "in_transit"),
        ("QNN-NI-2026-04-09", "Montreal Concentrate Shed", 4300.0, 2500.0, "t", "in_stock"),
        ("QNN-NI-2026-04-24", "Quebec Rail Terminal", 4700.0, 2500.0, "t", "reserved"),
        ("BBC-HCC-2026-04-10", "Gladstone Stockpile 2", 72000.0, 24000.0, "t", "in_stock"),
        ("BBC-HCC-2026-04-25", "Gladstone Stockpile 5", 18000.0, 86000.0, "t", "reserved"),
        ("PIR-FE62-2026-04-15", "Port Hedland Yard C", 58500.0, 12000.0, "dmt", "in_stock"),
        ("ALB-LI2CO3-2026-04-20", "Mejillones Export Warehouse", 950.0, 650.0, "t", "in_stock"),
    ]

    for batch_code, storage_location, available_quantity, reserved_quantity, unit, status in inventory_rows:
        get_or_create(
            conn,
            "inventory_lots",
            {
                "production_batch_id": batch_ids[batch_code],
                "storage_location": storage_location,
            },
            {
                "available_quantity": available_quantity,
                "reserved_quantity": reserved_quantity,
                "unit": unit,
                "status": status,
            },
        )


def seed_contracts(
    conn: sqlite3.Connection,
    site_ids: dict[str, int],
    commodity_ids: dict[str, int],
    buyer_ids: dict[str, int],
) -> dict[str, int]:
    contracts = [
        ("SC-FE62-KOBE-2026", "Kobe Steel Procurement", "Pilbara Iron Ridge", "FE62", "2026-04-01", "2026-12-31", 600000.0, "benchmark_plus_premium", "active"),
        ("SC-LI-SBM-2026", "Shenzhen Battery Materials", "Atacama Lithium Basin", "LI2CO3", "2026-04-01", "2027-03-31", 18000.0, "fixed_discount_to_index", "active"),
        ("SC-AU-ZMT-2026", "Zurich Metals Trading", "Goldfields Aurora", "AU", "2026-04-01", "2026-09-30", 24000.0, "spot_less_refining", "active"),
        ("SC-CU-BSG-2026", "Busan Smelting Group", "Copperbelt Central", "CU", "2026-04-01", "2026-12-31", 42000.0, "benchmark_less_penalty", "active"),
        ("SC-NI-TBMD-2026", "Toronto Battery Metals Desk", "Quebec Nickel North", "NI", "2026-04-01", "2027-03-31", 22000.0, "benchmark_plus_payable", "active"),
        ("SC-HCC-JFE-2026", "JFE Coal Procurement", "Bowen Basin Coal South", "HCC", "2026-04-01", "2026-12-31", 360000.0, "quarterly_benchmark", "active"),
    ]

    contract_ids = {}
    for code, buyer_name, site_name, symbol, start_date, end_date, total_quantity, pricing_method, status in contracts:
        contract_ids[code] = get_or_create(
            conn,
            "supply_contracts",
            {"contract_code": code},
            {
                "buyer_id": buyer_ids[buyer_name],
                "mine_site_id": site_ids[site_name],
                "commodity_id": commodity_ids[symbol],
                "start_date": start_date,
                "end_date": end_date,
                "total_quantity": total_quantity,
                "pricing_method": pricing_method,
                "status": status,
            },
        )

    pricing_terms = [
        ("SC-FE62-KOBE-2026", "SGX-FE62", 2.75, "USD", "dmt"),
        ("SC-LI-SBM-2026", "FASTMARKETS-LI2CO3-CN", -450.0, "USD", "t"),
        ("SC-AU-ZMT-2026", "LBMA-AU-PM", -18.5, "USD", "oz"),
        ("SC-CU-BSG-2026", "LME-CU-CASH", -72.0, "USD", "t"),
        ("SC-NI-TBMD-2026", "LME-NI-CASH", 185.0, "USD", "t"),
        ("SC-HCC-JFE-2026", "PLATTS-HCC-FOB-AUS", 0.0, "USD", "t"),
    ]

    for contract_code, benchmark_symbol, premium_discount, currency, unit in pricing_terms:
        get_or_create(
            conn,
            "contract_pricing_terms",
            {
                "contract_id": contract_ids[contract_code],
                "benchmark_symbol": benchmark_symbol,
            },
            {
                "premium_discount": premium_discount,
                "currency": currency,
                "unit": unit,
            },
        )

    return contract_ids


def seed_shipments(conn: sqlite3.Connection, buyer_ids: dict[str, int]) -> None:
    inventory_lookup = {
        row[0]: row[1]
        for row in conn.execute(
            """
            SELECT production_batches.batch_code, inventory_lots.id
            FROM inventory_lots
            JOIN production_batches
              ON production_batches.id = inventory_lots.production_batch_id
            """
        ).fetchall()
    }

    shipments = [
        ("PIR-FE62-2026-04-01", "Kobe Steel Procurement", "2026-04-28", "Kobe", 65000.0, "dmt", "loaded", "SHIP-PIR-260428-KOBE"),
        ("ALB-LI2CO3-2026-04-05", "Shenzhen Battery Materials", "2026-05-02", "Yantian", 1800.0, "t", "planned", "SHIP-ALB-260502-YTN"),
        ("GFA-AU-2026-04-18", "Zurich Metals Trading", "2026-04-30", "Zurich", 6000.0, "oz", "in_transit", "SHIP-GFA-260430-ZRH"),
        ("CBC-CU-2026-04-21", "Busan Smelting Group", "2026-05-06", "Busan", 13200.0, "t", "planned", "SHIP-CBC-260506-BUS"),
        ("QNN-NI-2026-04-24", "Toronto Battery Metals Desk", "2026-05-08", "Montreal", 2500.0, "t", "planned", "SHIP-QNN-260508-MTL"),
        ("BBC-HCC-2026-04-25", "JFE Coal Procurement", "2026-05-12", "Yokohama", 86000.0, "t", "planned", "SHIP-BBC-260512-YOK"),
    ]

    for batch_code, buyer_name, shipment_date, destination_port, quantity, unit, status, tracking_reference in shipments:
        get_or_create(
            conn,
            "shipments",
            {"tracking_reference": tracking_reference},
            {
                "inventory_lot_id": inventory_lookup[batch_code],
                "buyer_id": buyer_ids[buyer_name],
                "shipment_date": shipment_date,
                "destination_port": destination_port,
                "quantity": quantity,
                "unit": unit,
                "status": status,
            },
        )


def seed_costs_royalties_environment(
    conn: sqlite3.Connection,
    site_ids: dict[str, int],
    commodity_ids: dict[str, int],
) -> None:
    royalties = [
        ("Pilbara Iron Ridge", "FE62", "ad_valorem", 7.5, "Western Australia"),
        ("Goldfields Aurora", "AU", "ad_valorem", 2.5, "Western Australia"),
        ("Atacama Lithium Basin", "LI2CO3", "production", 4.0, "Chile"),
        ("Copperbelt Central", "CU", "ad_valorem", 6.0, "Zambia"),
        ("Quebec Nickel North", "NI", "ad_valorem", 3.8, "Quebec"),
        ("Bowen Basin Coal South", "HCC", "ad_valorem", 7.0, "Queensland"),
    ]

    for site_name, symbol, royalty_type, rate, jurisdiction in royalties:
        get_or_create(
            conn,
            "royalties",
            {
                "mine_site_id": site_ids[site_name],
                "commodity_id": commodity_ids[symbol],
                "royalty_type": royalty_type,
            },
            {"rate": rate, "jurisdiction": jurisdiction},
        )

    costs = [
        ("Pilbara Iron Ridge", "FE62", "2026-04-30", "mining", 18500000.0, "USD", "April pit operations"),
        ("Pilbara Iron Ridge", "FE62", "2026-04-30", "rail_freight", 6200000.0, "USD", "Mine to port haulage"),
        ("Goldfields Aurora", "AU", "2026-04-30", "processing", 3100000.0, "USD", "Milling and refining"),
        ("Atacama Lithium Basin", "LI2CO3", "2026-04-30", "reagents", 2250000.0, "USD", "Carbonation reagents"),
        ("Copperbelt Central", "CU", "2026-04-30", "power", 4100000.0, "USD", "Concentrator electricity"),
        ("Quebec Nickel North", "NI", "2026-04-30", "mining", 5400000.0, "USD", "Open pit and underground blending"),
        ("Quebec Nickel North", "NI", "2026-04-30", "processing", 2700000.0, "USD", "Drying and concentrate handling"),
        ("Bowen Basin Coal South", "HCC", "2026-04-30", "overburden", 7800000.0, "USD", "Dragline operations"),
        ("Bowen Basin Coal South", "HCC", "2026-04-30", "port_charges", 3600000.0, "USD", "Gladstone terminal handling"),
    ]

    for site_name, symbol, cost_date, cost_type, amount, currency, notes in costs:
        get_or_create(
            conn,
            "operating_costs",
            {
                "mine_site_id": site_ids[site_name],
                "commodity_id": commodity_ids[symbol],
                "cost_date": cost_date,
                "cost_type": cost_type,
            },
            {"amount": amount, "currency": currency, "notes": notes},
        )

    metrics = [
        ("Pilbara Iron Ridge", "2026-04-30", 410000.0, 1280000.0, 94000.0, 220000.0),
        ("Goldfields Aurora", "2026-04-30", 86000.0, 420000.0, 21000.0, 34000.0),
        ("Atacama Lithium Basin", "2026-04-30", 190000.0, 610000.0, 37000.0, 12000.0),
        ("Copperbelt Central", "2026-04-30", 245000.0, 780000.0, 52000.0, 76000.0),
        ("Quebec Nickel North", "2026-04-30", 132000.0, 540000.0, 31000.0, 26000.0),
        ("Bowen Basin Coal South", "2026-04-30", 365000.0, 920000.0, 118000.0, 185000.0),
    ]

    for site_name, metric_date, water_usage, energy_usage, co2_emissions, waste_generated in metrics:
        get_or_create(
            conn,
            "environmental_metrics",
            {"mine_site_id": site_ids[site_name], "metric_date": metric_date},
            {
                "water_usage": water_usage,
                "energy_usage": energy_usage,
                "co2_emissions": co2_emissions,
                "waste_generated": waste_generated,
            },
        )


def seed_market_prices(conn: sqlite3.Connection, commodity_ids: dict[str, int]) -> None:
    prices = [
        ("FE62", "SGX-FE62", "2026-05-10", 112.0, "USD", "dmt", "Sample benchmark feed"),
        ("FE62", "SGX-FE62", "2026-04-30", 108.5, "USD", "dmt", "Sample benchmark feed"),
        ("AU", "LBMA-AU-PM", "2026-05-10", 2350.0, "USD", "oz", "Sample benchmark feed"),
        ("AU", "LBMA-AU-PM", "2026-04-30", 2315.0, "USD", "oz", "Sample benchmark feed"),
        ("LI2CO3", "FASTMARKETS-LI2CO3-CN", "2026-05-10", 13200.0, "USD", "t", "Sample benchmark feed"),
        ("LI2CO3", "FASTMARKETS-LI2CO3-CN", "2026-04-30", 12850.0, "USD", "t", "Sample benchmark feed"),
        ("CU", "LME-CU-CASH", "2026-05-10", 9200.0, "USD", "t", "Sample benchmark feed"),
        ("CU", "LME-CU-CASH", "2026-04-30", 9010.0, "USD", "t", "Sample benchmark feed"),
        ("NI", "LME-NI-CASH", "2026-05-10", 18250.0, "USD", "t", "Sample benchmark feed"),
        ("NI", "LME-NI-CASH", "2026-04-30", 17840.0, "USD", "t", "Sample benchmark feed"),
        ("HCC", "PLATTS-HCC-FOB-AUS", "2026-05-10", 285.0, "USD", "t", "Sample benchmark feed"),
        ("HCC", "PLATTS-HCC-FOB-AUS", "2026-04-30", 278.0, "USD", "t", "Sample benchmark feed"),
    ]

    for symbol, benchmark_symbol, price_date, price, currency, unit, source in prices:
        get_or_create(
            conn,
            "market_prices",
            {
                "commodity_id": commodity_ids[symbol],
                "benchmark_symbol": benchmark_symbol,
                "price_date": price_date,
            },
            {
                "price": price,
                "currency": currency,
                "unit": unit,
                "source": source,
            },
        )


def print_summary(conn: sqlite3.Connection) -> None:
    tables = [
        "mine_sites",
        "commodities",
        "buyers",
        "mining_assets",
        "production_batches",
        "assay_results",
        "inventory_lots",
        "supply_contracts",
        "contract_pricing_terms",
        "shipments",
        "royalties",
        "operating_costs",
        "environmental_metrics",
        "market_prices",
    ]

    print("Seed summary:")
    for table in tables:
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"- {table}: {count}")


def main() -> None:
    run_migrations()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = ON")

        site_ids = seed_mine_sites(conn)
        commodity_ids = seed_commodities(conn)
        buyer_ids = seed_buyers(conn)
        seed_mining_assets(conn, site_ids)
        batch_ids = seed_production_batches(conn, site_ids, commodity_ids)
        seed_assays_and_inventory(conn, batch_ids)
        seed_contracts(conn, site_ids, commodity_ids, buyer_ids)
        seed_shipments(conn, buyer_ids)
        seed_costs_royalties_environment(conn, site_ids, commodity_ids)
        seed_market_prices(conn, commodity_ids)

        conn.commit()
        print_summary(conn)


if __name__ == "__main__":
    main()
