import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import queries  # noqa: E402


def preview(name: str, rows: list[dict[str, object]], limit: int = 3) -> None:
    print(f"{name}: {len(rows)} rows")
    for row in rows[:limit]:
        print(f"  {row}")


def main() -> None:
    print(f"Dashboard KPIs: {queries.get_dashboard_kpis()}")
    preview("Inventory overview", queries.get_inventory_overview())
    preview("Production by site and commodity", queries.get_production_by_site_and_commodity())
    preview("Contract exposure", queries.get_contract_exposure())
    preview("Shipment status", queries.get_shipment_status())
    preview("Cost summary", queries.get_cost_summary())
    preview("Environmental summary", queries.get_environmental_summary())


if __name__ == "__main__":
    main()
