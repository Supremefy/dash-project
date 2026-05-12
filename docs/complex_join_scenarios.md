# Complex Table Join Scenarios

This document maps the core mining trading platform screens to the SQLite
tables they need, the business question each join answers, and the query
function that should support it.

## 1. Operations KPI Dashboard

Business questions:
- How many active mine sites are operating?
- How many commodities are currently traded?
- How many active supply contracts exist?
- How much inventory is available versus reserved?

Tables:
- `mine_sites`
- `production_batches`
- `commodities`
- `inventory_lots`
- `supply_contracts`

Join path:

```text
mine_sites
LEFT JOIN production_batches ON production_batches.mine_site_id = mine_sites.id
LEFT JOIN commodities ON commodities.id = production_batches.commodity_id
LEFT JOIN inventory_lots ON inventory_lots.production_batch_id = production_batches.id
LEFT JOIN supply_contracts ON supply_contracts.mine_site_id = mine_sites.id
```

Implemented query:
- `get_dashboard_kpis()`

## 2. Inventory Quality Overview

Business questions:
- Which inventory lots are available for sale?
- Which mine and commodity produced each lot?
- What quality or assay data is attached to each batch?
- Which storage location holds the material?

Tables:
- `inventory_lots`
- `production_batches`
- `mine_sites`
- `commodities`
- `assay_results`

Join path:

```text
inventory_lots
JOIN production_batches ON production_batches.id = inventory_lots.production_batch_id
JOIN mine_sites ON mine_sites.id = production_batches.mine_site_id
JOIN commodities ON commodities.id = production_batches.commodity_id
LEFT JOIN assay_results ON assay_results.production_batch_id = production_batches.id
```

Implemented query:
- `get_inventory_overview()`

## 3. Production By Site And Commodity

Business questions:
- How much has each mine produced by commodity?
- How many batches were produced?
- What is the average grade by site and commodity?

Tables:
- `production_batches`
- `mine_sites`
- `commodities`

Join path:

```text
production_batches
JOIN mine_sites ON mine_sites.id = production_batches.mine_site_id
JOIN commodities ON commodities.id = production_batches.commodity_id
GROUP BY mine_sites, commodities
```

Implemented query:
- `get_production_by_site_and_commodity()`

## 4. Contract Exposure And Fulfillment

Business questions:
- Which buyers are exposed to which commodities and mine sites?
- What benchmark or pricing term applies to each contract?
- How much has already shipped?
- What quantity remains to be fulfilled?

Tables:
- `supply_contracts`
- `buyers`
- `mine_sites`
- `commodities`
- `contract_pricing_terms`
- `shipments`

Join path:

```text
supply_contracts
JOIN buyers ON buyers.id = supply_contracts.buyer_id
JOIN mine_sites ON mine_sites.id = supply_contracts.mine_site_id
JOIN commodities ON commodities.id = supply_contracts.commodity_id
LEFT JOIN contract_pricing_terms ON contract_pricing_terms.contract_id = supply_contracts.id
LEFT JOIN shipments ON shipments.buyer_id = buyers.id
GROUP BY supply_contracts
```

Implemented query:
- `get_contract_exposure()`

Important note:
The current shipment join is buyer-level. Later, for stricter contract
fulfillment accounting, we should add a `contract_id` column to `shipments` or
create a `contract_allocations` table so shipped quantity can be tied directly
to a specific contract.

## 5. Shipment Status Board

Business questions:
- Which shipments are planned, loaded, or in transit?
- Which buyer and destination are tied to each shipment?
- Which mine, commodity, and production batch supplied the shipment?

Tables:
- `shipments`
- `buyers`
- `inventory_lots`
- `production_batches`
- `mine_sites`
- `commodities`

Join path:

```text
shipments
JOIN buyers ON buyers.id = shipments.buyer_id
JOIN inventory_lots ON inventory_lots.id = shipments.inventory_lot_id
JOIN production_batches ON production_batches.id = inventory_lots.production_batch_id
JOIN mine_sites ON mine_sites.id = production_batches.mine_site_id
JOIN commodities ON commodities.id = production_batches.commodity_id
```

Implemented query:
- `get_shipment_status()`

## 6. Operating Cost Summary

Business questions:
- What is the total operating cost by mine and commodity?
- Which sites are highest cost?
- How many cost lines contribute to each total?

Tables:
- `operating_costs`
- `mine_sites`
- `commodities`

Join path:

```text
operating_costs
JOIN mine_sites ON mine_sites.id = operating_costs.mine_site_id
LEFT JOIN commodities ON commodities.id = operating_costs.commodity_id
GROUP BY mine_sites, commodities, currency
```

Implemented query:
- `get_cost_summary()`

## 7. Environmental / ESG Summary

Business questions:
- Which mine sites have the highest emissions?
- How much water, energy, CO2, and waste is reported per site?
- Which countries or regions carry the largest environmental footprint?

Tables:
- `environmental_metrics`
- `mine_sites`

Join path:

```text
environmental_metrics
JOIN mine_sites ON mine_sites.id = environmental_metrics.mine_site_id
```

Implemented query:
- `get_environmental_summary()`

## 8. Future Margin And Valuation View

Business questions:
- What is the estimated inventory value by commodity and site?
- What is the gross margin after operating costs and royalties?
- How does pricing differ by benchmark and premium or discount?

Tables needed:
- `inventory_lots`
- `production_batches`
- `mine_sites`
- `commodities`
- `assay_results`
- `contract_pricing_terms`
- `operating_costs`
- `royalties`
- future `market_prices`

Recommended next schema addition:

```text
market_prices
- id
- commodity_id
- benchmark_symbol
- price_date
- price
- currency
- unit
```

Reason:
The current schema has contract benchmark symbols, but it does not yet store
historical or current market prices. Adding `market_prices` will let the app
calculate inventory valuation and margin inside SQL joins.
