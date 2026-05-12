PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS mine_sites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    country TEXT NOT NULL,
    region TEXT,
    latitude REAL,
    longitude REAL,
    status TEXT NOT NULL DEFAULT 'active',
    operator_name TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS commodities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    unit TEXT NOT NULL,
    category TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS mining_assets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mine_site_id INTEGER NOT NULL,
    asset_name TEXT NOT NULL,
    asset_type TEXT NOT NULL,
    manufacturer TEXT,
    model TEXT,
    serial_number TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    acquired_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (mine_site_id) REFERENCES mine_sites (id)
        ON UPDATE CASCADE
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS production_batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mine_site_id INTEGER NOT NULL,
    commodity_id INTEGER NOT NULL,
    batch_code TEXT NOT NULL UNIQUE,
    production_date TEXT NOT NULL,
    quantity REAL NOT NULL CHECK (quantity >= 0),
    unit TEXT NOT NULL,
    grade REAL,
    status TEXT NOT NULL DEFAULT 'available',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (mine_site_id) REFERENCES mine_sites (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    FOREIGN KEY (commodity_id) REFERENCES commodities (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS assay_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    production_batch_id INTEGER NOT NULL,
    lab_name TEXT NOT NULL,
    sample_date TEXT NOT NULL,
    grade REAL,
    moisture_pct REAL CHECK (moisture_pct IS NULL OR moisture_pct >= 0),
    impurity_pct REAL CHECK (impurity_pct IS NULL OR impurity_pct >= 0),
    certificate_url TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (production_batch_id) REFERENCES production_batches (id)
        ON UPDATE CASCADE
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS inventory_lots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    production_batch_id INTEGER NOT NULL,
    storage_location TEXT NOT NULL,
    available_quantity REAL NOT NULL DEFAULT 0 CHECK (available_quantity >= 0),
    reserved_quantity REAL NOT NULL DEFAULT 0 CHECK (reserved_quantity >= 0),
    unit TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'in_stock',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (production_batch_id) REFERENCES production_batches (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS buyers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    country TEXT NOT NULL,
    buyer_type TEXT NOT NULL,
    credit_rating TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS shipments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    inventory_lot_id INTEGER NOT NULL,
    buyer_id INTEGER NOT NULL,
    shipment_date TEXT NOT NULL,
    destination_port TEXT NOT NULL,
    quantity REAL NOT NULL CHECK (quantity > 0),
    unit TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'planned',
    tracking_reference TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (inventory_lot_id) REFERENCES inventory_lots (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    FOREIGN KEY (buyer_id) REFERENCES buyers (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS supply_contracts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    buyer_id INTEGER NOT NULL,
    mine_site_id INTEGER NOT NULL,
    commodity_id INTEGER NOT NULL,
    contract_code TEXT NOT NULL UNIQUE,
    start_date TEXT NOT NULL,
    end_date TEXT,
    total_quantity REAL NOT NULL CHECK (total_quantity > 0),
    pricing_method TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (buyer_id) REFERENCES buyers (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    FOREIGN KEY (mine_site_id) REFERENCES mine_sites (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    FOREIGN KEY (commodity_id) REFERENCES commodities (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS contract_pricing_terms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    contract_id INTEGER NOT NULL,
    benchmark_symbol TEXT NOT NULL,
    premium_discount REAL NOT NULL DEFAULT 0,
    currency TEXT NOT NULL DEFAULT 'USD',
    unit TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (contract_id) REFERENCES supply_contracts (id)
        ON UPDATE CASCADE
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS inventory_offers (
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
);

CREATE TABLE IF NOT EXISTS contract_allocations (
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
);

CREATE TABLE IF NOT EXISTS royalties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mine_site_id INTEGER NOT NULL,
    commodity_id INTEGER NOT NULL,
    royalty_type TEXT NOT NULL,
    rate REAL NOT NULL CHECK (rate >= 0),
    jurisdiction TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (mine_site_id) REFERENCES mine_sites (id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    FOREIGN KEY (commodity_id) REFERENCES commodities (id)
        ON UPDATE CASCADE
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS operating_costs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mine_site_id INTEGER NOT NULL,
    commodity_id INTEGER,
    cost_date TEXT NOT NULL,
    cost_type TEXT NOT NULL,
    amount REAL NOT NULL CHECK (amount >= 0),
    currency TEXT NOT NULL DEFAULT 'USD',
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (mine_site_id) REFERENCES mine_sites (id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    FOREIGN KEY (commodity_id) REFERENCES commodities (id)
        ON UPDATE CASCADE
        ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS environmental_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mine_site_id INTEGER NOT NULL,
    metric_date TEXT NOT NULL,
    water_usage REAL CHECK (water_usage IS NULL OR water_usage >= 0),
    energy_usage REAL CHECK (energy_usage IS NULL OR energy_usage >= 0),
    co2_emissions REAL CHECK (co2_emissions IS NULL OR co2_emissions >= 0),
    waste_generated REAL CHECK (waste_generated IS NULL OR waste_generated >= 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (mine_site_id) REFERENCES mine_sites (id)
        ON UPDATE CASCADE
        ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_mining_assets_site
    ON mining_assets (mine_site_id);

CREATE INDEX IF NOT EXISTS idx_production_batches_site_commodity_date
    ON production_batches (mine_site_id, commodity_id, production_date);

CREATE INDEX IF NOT EXISTS idx_assay_results_batch
    ON assay_results (production_batch_id);

CREATE INDEX IF NOT EXISTS idx_inventory_lots_batch_status
    ON inventory_lots (production_batch_id, status);

CREATE INDEX IF NOT EXISTS idx_shipments_buyer_date
    ON shipments (buyer_id, shipment_date);

CREATE INDEX IF NOT EXISTS idx_supply_contracts_buyer_site_commodity
    ON supply_contracts (buyer_id, mine_site_id, commodity_id);

CREATE INDEX IF NOT EXISTS idx_inventory_offers_lot_buyer
    ON inventory_offers (inventory_lot_id, buyer_id);

CREATE INDEX IF NOT EXISTS idx_contract_allocations_contract_lot
    ON contract_allocations (contract_id, inventory_lot_id);

CREATE INDEX IF NOT EXISTS idx_operating_costs_site_commodity_date
    ON operating_costs (mine_site_id, commodity_id, cost_date);

CREATE INDEX IF NOT EXISTS idx_environmental_metrics_site_date
    ON environmental_metrics (mine_site_id, metric_date);
