# Page Structure

This document defines the first version of the mining trading platform UI for
Dash. The goal is to build operational trading screens first, then add deeper
analysis and data-management tools.

## Main Navigation

Primary pages:
- Operations Dashboard
- Inventory & Quality
- Contracts & Buyers
- Shipments
- Costs & Margin
- ESG Metrics
- Admin / Data Tools

## 1. Operations Dashboard

Purpose:
Give users a high-level view of current mine operations, tradable inventory,
active contracts, shipments, and production.

Data sources:
- `get_dashboard_kpis()`
- `get_production_by_site_and_commodity()`
- `get_inventory_overview()`
- `get_shipment_status()`

Main components:
- KPI cards for active sites, commodities, contracts, available inventory, and reserved inventory
- Bar chart for production quantity by mine site and commodity
- Shipment status summary
- Recent inventory table

User interactions:
- Filter by mine site
- Filter by commodity
- Filter by inventory status
- Refresh data

First-build priority:
High. This should be the first Dash page.

## 2. Inventory & Quality

Purpose:
Let users inspect tradable inventory, storage locations, production batches, and
assay quality metrics.

Data sources:
- `get_inventory_overview()`

Main components:
- Joined inventory table
- Assay quality columns: grade, moisture percentage, impurity percentage
- Inventory status badges
- Storage location column

User interactions:
- Filter by mine site
- Filter by commodity
- Filter by status
- Sort by available quantity
- Search by batch code or storage location

First-build priority:
High. This is the core operational table.

## 3. Contracts & Buyers

Purpose:
Show contract exposure, buyer details, pricing terms, shipped quantity, and
remaining fulfillment quantity.

Data sources:
- `get_contract_exposure()`

Main components:
- Contract exposure table
- Buyer credit rating
- Benchmark pricing symbol
- Premium or discount
- Shipped and remaining quantity

User interactions:
- Filter by buyer
- Filter by commodity
- Filter by contract status
- Sort by remaining quantity

First-build priority:
High.

Design note:
The current query estimates fulfillment through buyer-level shipments. For
production accuracy, add `contract_id` to `shipments` or create a
`contract_allocations` table.

## 4. Shipments

Purpose:
Track planned, loaded, and in-transit material movements.

Data sources:
- `get_shipment_status()`

Main components:
- Shipment status table
- Destination port
- Buyer
- Mine site
- Commodity
- Batch code

User interactions:
- Filter by status
- Filter by buyer
- Filter by destination port
- Sort by shipment date

First-build priority:
Medium.

## 5. Costs & Margin

Purpose:
Show operating cost by mine site and commodity. Later, calculate inventory value
and margin using market prices, royalties, and contract terms.

Data sources:
- `get_cost_summary()`
- future `get_margin_summary()`

Main components:
- Cost summary table
- Cost by site chart
- Cost by commodity chart
- Future gross margin table

User interactions:
- Filter by mine site
- Filter by commodity
- Filter by cost type
- Sort by total operating cost

First-build priority:
Medium.

Future dependency:
Add a `market_prices` table before implementing true valuation and margin.

## 6. ESG Metrics

Purpose:
Give users a simple environmental footprint view by mine site.

Data sources:
- `get_environmental_summary()`

Main components:
- ESG metrics table
- CO2 emissions chart
- Water usage chart
- Energy usage chart
- Waste generated chart

User interactions:
- Filter by mine site
- Filter by country
- Sort by CO2 emissions, water usage, or energy usage

First-build priority:
Medium.

## 7. Admin / Data Tools

Purpose:
Provide development and later admin-oriented database visibility.

Data sources:
- table-count query
- migration state
- seed state

Main components:
- Database path display
- Table counts
- Last seed/check result
- Future import/export tools

User interactions:
- Refresh table counts
- Future: run migration
- Future: run seed
- Future: upload CSV

First-build priority:
Low for production, useful during development.

## Recommended Build Order

1. Operations Dashboard shell
2. Inventory & Quality table with filters
3. Contracts & Buyers table
4. Shipment status table
5. Costs & ESG charts
6. Admin / Data Tools
7. Future valuation and margin after adding `market_prices`

## First Dash Screen Layout

The first screen should be the Operations Dashboard.

Desktop layout:
- Top navigation bar
- KPI row
- Two-column chart section
- Full-width joined inventory table

Mobile layout:
- Navigation collapses into a vertical stack
- KPI cards become a two-column or single-column grid
- Charts stack vertically
- Tables remain horizontally scrollable
