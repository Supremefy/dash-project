from dash import Input, Output, dcc, html

from src import queries
from src.pages.common import (
    data_table,
    dropdown,
    filter_rows,
    format_number,
    kpi_grid,
    option_values,
    page_header,
    panel,
    production_chart,
    shipment_status_chart,
)


def layout() -> html.Div:
    kpis = queries.get_dashboard_kpis()
    inventory = queries.get_inventory_overview()
    production = queries.get_production_by_site_and_commodity()
    shipments = queries.get_shipment_status()

    return html.Div(
        children=[
            page_header("Operations Dashboard", "Mine output, inventory, contracts, and shipments"),
            kpi_grid(
                [
                    ("Active sites", kpis.get("active_mine_sites", 0)),
                    ("Commodities", kpis.get("traded_commodities", 0)),
                    ("Active contracts", kpis.get("active_contracts", 0)),
                    ("Available inventory", format_number(kpis.get("available_inventory", 0))),
                    ("Reserved inventory", format_number(kpis.get("reserved_inventory", 0))),
                ]
            ),
            html.Section(
                className="control-row",
                children=[
                    dropdown("operations-site-filter", "Mine site", option_values(inventory, "mine_site")),
                    dropdown("operations-commodity-filter", "Commodity", option_values(inventory, "commodity_symbol")),
                    dropdown("operations-status-filter", "Status", option_values(inventory, "status")),
                ],
            ),
            html.Section(
                className="split-grid",
                children=[
                    panel(
                        "Production",
                        dcc.Graph(
                            id="operations-production-chart",
                            figure=production_chart(production),
                            config={"displayModeBar": False},
                        ),
                    ),
                    panel(
                        "Shipment Status",
                        dcc.Graph(
                            figure=shipment_status_chart(shipments),
                            config={"displayModeBar": False},
                        ),
                    ),
                ],
            ),
            panel(
                "Recent Inventory",
                data_table(
                    "operations-inventory-table",
                    inventory[:8],
                    [
                        "mine_site",
                        "commodity_symbol",
                        "batch_code",
                        "available_quantity",
                        "reserved_quantity",
                        "unit",
                        "status",
                    ],
                ),
            ),
        ]
    )


def register_callbacks(app) -> None:
    @app.callback(
        Output("operations-inventory-table", "rowData"),
        Output("operations-production-chart", "figure"),
        Input("operations-site-filter", "value"),
        Input("operations-commodity-filter", "value"),
        Input("operations-status-filter", "value"),
    )
    def update_operations(site: str, commodity: str, status: str):
        inventory = filter_rows(queries.get_inventory_overview(), site, commodity, status)
        production = filter_rows(queries.get_production_by_site_and_commodity(), site, commodity)
        return inventory[:8], production_chart(production)
