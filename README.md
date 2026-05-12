# Dash Mining Trading Platform

A Dash prototype for managing mining inventory, contracts, shipments, costs, and operational summaries.

## Features

- Inventory lots with filtering, inline edits, create/delete, reserve/release actions, and shipment/contract actions.
- Contract exposure dashboard with contract creation, guarded deletion, and inventory allocation details.
- Shipment board with status updates, batch deletion, and inventory quantity/status sync.
- Cost, ESG, operations, and admin pages backed by a local SQLite database.
- AG Grid tables with stable row IDs for filtering, selection, and batch actions.

## Data Flow

```text
Production Batch
  -> Inventory Lot
  -> Reserve Inventory
  -> Attach to Contract
  -> Create Shipment
  -> shipping / shipped
```

Inventory statuses currently represent this lifecycle:

```text
in_stock -> reserved -> planned_shipping -> in_transit -> shipped
```

`Inventory Allocations` is the bridge table between inventory lots and contracts. It shows which exact lots are committed to each contract.

## Setup

Install dependencies:

```powershell
pip install -r requirements.txt
```

Run the app:

```powershell
python app.py
```

Open:

```text
http://127.0.0.1:8050
```

## Database

The app uses SQLite:

```text
database/mining_trading.db
```

Schema and seed helpers live in:

```text
database/schema.sql
scripts/init_db.py
scripts/seed_db.py
```

## Useful Checks

Compile the Python files:

```powershell
python -m py_compile app.py src\db.py src\queries.py src\layout.py src\callbacks.py
```

Run smoke queries:

```powershell
python scripts\smoke_queries.py
```
