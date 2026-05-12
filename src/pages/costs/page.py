from __future__ import annotations

from dash import Input, Output, State, dcc, html
import plotly.graph_objects as go

from src import queries
from src.pages.common import (
    cost_chart,
    data_table,
    dropdown,
    format_money,
    format_number,
    kpi_grid,
    number_input,
    option_values,
    page_header,
    panel,
    style_figure,
    with_row_ids,
)


def layout() -> html.Div:
    costs = queries.get_cost_summary()
    sites = option_values(costs, "mine_site")
    commodities = option_values(costs, "commodity_symbol")
    initial_price = first_market_price()
    initial_lines = queries.get_cost_lines("All", "All")
    initial_comparison = margin_comparison_rows("All", "All", initial_price, 0, 12.0, 0, 1.0, 5.0)

    return html.Div(
        children=[
            page_header("Costs & Margin", "Operating costs, benchmarks, scenarios, and margin"),
            html.Section(
                className="control-row dense-controls",
                children=[
                    dropdown("costs-site-filter", "Mine site", sites),
                    dropdown("costs-commodity-filter", "Commodity", commodities),
                    number_input("costs-market-price", "Market price", initial_price, 0, 1),
                    number_input("costs-fx-rate", "FX rate", 1.0, 0, 0.01),
                    number_input("costs-royalty-rate", "Royalty %", 5.0, 0, 0.1),
                    number_input("costs-freight-cost", "Freight / unit", 12.0, 0, 0.1),
                    html.Div(
                        className="control-field slider-field",
                        children=[
                            html.Label("Price shock"),
                            dcc.Slider(
                                id="costs-price-shock",
                                min=-30,
                                max=30,
                                step=5,
                                value=0,
                                marks={-30: "-30%", 0: "0%", 30: "30%"},
                            ),
                        ],
                    ),
                    html.Div(
                        className="control-field slider-field",
                        children=[
                            html.Label("Freight shock"),
                            dcc.Slider(
                                id="costs-freight-shock",
                                min=0,
                                max=50,
                                step=5,
                                value=0,
                                marks={0: "0%", 50: "50%"},
                            ),
                        ],
                    ),
                ],
            ),
            html.Section(
                className="split-grid",
                children=[
                    panel(
                        "Operating Cost",
                        dcc.Graph(id="costs-chart", figure=cost_chart(costs), config={"displayModeBar": False}),
                    ),
                    panel("Margin Simulator", html.Div(id="costs-margin-summary", className="summary-list")),
                ],
            ),
            html.Section(
                className="split-grid",
                children=[
                    panel(
                        "Cost Drilldown",
                        data_table(
                            "costs-drilldown-table",
                            initial_lines,
                            ["cost_date", "cost_type", "amount", "currency", "notes"],
                            page_size=8,
                        ),
                    ),
                    panel(
                        "Benchmark Comparison",
                        dcc.Graph(id="costs-benchmark-chart", config={"displayModeBar": False}),
                    ),
                ],
            ),
            html.Section(
                className="split-grid",
                children=[
                    panel(
                        "Margin Comparison",
                        data_table(
                            "costs-margin-comparison-table",
                            initial_comparison,
                            [
                                "mine_site",
                                "commodity_symbol",
                                "production",
                                "market_price",
                                "estimated_revenue",
                                "royalty_total",
                                "operating_cost",
                                "freight_total",
                                "gross_margin",
                                "margin_pct",
                            ],
                            page_size=8,
                        ),
                    ),
                    panel(
                        "Gross Margin",
                        dcc.Graph(id="costs-margin-comparison-chart", config={"displayModeBar": False}),
                    ),
                ],
            ),
            html.Section(
                className="split-grid",
                children=[
                    panel(
                        "Variance Analysis",
                        data_table(
                            "costs-variance-table",
                            variance_rows(initial_lines),
                            ["cost_type", "current_amount", "baseline_amount", "variance_amount", "variance_pct"],
                            page_size=8,
                        ),
                    ),
                    panel(
                        "Cost Summary",
                        data_table(
                            "costs-table",
                            costs,
                            ["mine_site", "commodity_symbol", "currency", "total_operating_cost", "cost_line_count"],
                        ),
                    ),
                ],
            ),
        ]
    )


def register_callbacks(app) -> None:
    @app.callback(
        Output("costs-chart", "figure"),
        Output("costs-drilldown-table", "rowData"),
        Output("costs-margin-summary", "children"),
        Output("costs-benchmark-chart", "figure"),
        Output("costs-variance-table", "rowData"),
        Output("costs-margin-comparison-table", "rowData"),
        Output("costs-margin-comparison-chart", "figure"),
        Input("costs-site-filter", "value"),
        Input("costs-commodity-filter", "value"),
        Input("costs-market-price", "value"),
        Input("costs-price-shock", "value"),
        Input("costs-freight-cost", "value"),
        Input("costs-freight-shock", "value"),
        Input("costs-fx-rate", "value"),
        Input("costs-royalty-rate", "value"),
    )
    def update_costs(site, commodity, price, price_shock, freight, freight_shock, fx_rate, royalty_rate):
        summaries = queries.get_cost_summary()
        filtered_summaries = [
            row
            for row in summaries
            if (site == "All" or row["mine_site"] == site)
            and (commodity == "All" or row["commodity_symbol"] == commodity)
        ]

        lines = queries.get_cost_lines(site, commodity)
        production = production_quantity(site, commodity)
        total_cost = sum(float(row["amount"]) for row in lines)
        cost_per_unit = total_cost / production if production else 0
        adjusted_price = float(price or 0) * (1 + float(price_shock or 0) / 100) * float(fx_rate or 1)
        adjusted_freight = float(freight or 0) * (1 + float(freight_shock or 0) / 100)
        royalty_per_unit = adjusted_price * (float(royalty_rate or 0) / 100)
        margin_per_unit = adjusted_price - cost_per_unit - adjusted_freight - royalty_per_unit
        estimated_revenue = adjusted_price * production
        royalty_total = royalty_per_unit * production
        freight_total = adjusted_freight * production
        gross_margin = margin_per_unit * production
        comparison_rows = margin_comparison_rows(
            site,
            commodity,
            price,
            price_shock,
            freight,
            freight_shock,
            fx_rate,
            royalty_rate,
        )

        return (
            cost_chart(filtered_summaries),
            with_row_ids(lines, ["cost_date", "cost_type", "amount", "currency", "notes"]),
            kpi_grid(
                [
                    ("Production", format_number(production)),
                    ("Est. revenue", format_money(estimated_revenue)),
                    ("Royalty", format_money(royalty_total)),
                    ("Operating cost", format_money(total_cost)),
                    ("Freight", format_money(freight_total)),
                    ("Cost / unit", format_money(cost_per_unit)),
                    ("Price / unit", format_money(adjusted_price)),
                    ("Margin / unit", format_money(margin_per_unit)),
                    ("Gross margin", format_money(gross_margin)),
                ]
            ),
            benchmark_chart(adjusted_price, cost_per_unit, adjusted_freight, royalty_per_unit, margin_per_unit),
            with_row_ids(
                variance_rows(lines),
                ["cost_type", "current_amount", "baseline_amount", "variance_amount", "variance_pct"],
            ),
            with_row_ids(
                comparison_rows,
                [
                    "mine_site",
                    "commodity_symbol",
                    "production",
                    "market_price",
                    "estimated_revenue",
                    "royalty_total",
                    "operating_cost",
                    "freight_total",
                    "gross_margin",
                    "margin_pct",
                ],
            ),
            margin_comparison_chart(comparison_rows),
        )

    @app.callback(
        Output("costs-market-price", "value"),
        Input("costs-commodity-filter", "value"),
    )
    def update_cost_price_default(commodity):
        if not commodity or commodity == "All":
            return first_market_price()
        return queries.get_default_market_price(commodity)


def production_quantity(site: str, commodity: str) -> float:
    rows = queries.get_production_by_site_and_commodity()
    matched = [
        row
        for row in rows
        if (site == "All" or row["mine_site"] == site)
        and (commodity == "All" or row["commodity_symbol"] == commodity)
    ]
    return sum(float(row["produced_quantity"] or 0) for row in matched)


def margin_comparison_rows(
    site: str,
    commodity: str,
    price: float | None,
    price_shock: float | None,
    freight: float | None,
    freight_shock: float | None,
    fx_rate: float | None,
    royalty_rate: float | None,
) -> list[dict[str, object]]:
    production_rows = queries.get_production_by_site_and_commodity()
    cost_rows = queries.get_cost_summary()
    price_map = queries.get_latest_market_price_map()

    cost_map = {
        (row["mine_site"], row["commodity_symbol"]): float(row["total_operating_cost"] or 0)
        for row in cost_rows
    }
    adjusted_freight = float(freight or 0) * (1 + float(freight_shock or 0) / 100)
    shock_multiplier = (1 + float(price_shock or 0) / 100) * float(fx_rate or 1)
    royalty_pct = float(royalty_rate or 0) / 100
    rows = []

    for row in production_rows:
        if site != "All" and row["mine_site"] != site:
            continue
        if commodity != "All" and row["commodity_symbol"] != commodity:
            continue

        production = float(row["produced_quantity"] or 0)
        if commodity != "All":
            base_price = float(price or 0)
        else:
            base_price = float(price_map.get(row["commodity_symbol"], {}).get("price") or 0)
        market_price = base_price * shock_multiplier
        operating_cost = cost_map.get((row["mine_site"], row["commodity_symbol"]), 0)
        estimated_revenue = market_price * production
        royalty_total = estimated_revenue * royalty_pct
        freight_total = adjusted_freight * production
        gross_margin = estimated_revenue - royalty_total - operating_cost - freight_total
        margin_pct = (gross_margin / estimated_revenue) * 100 if estimated_revenue else 0

        rows.append(
            {
                "mine_site": row["mine_site"],
                "commodity_symbol": row["commodity_symbol"],
                "production": round(production, 2),
                "market_price": round(market_price, 2),
                "estimated_revenue": round(estimated_revenue, 2),
                "royalty_total": round(royalty_total, 2),
                "operating_cost": round(operating_cost, 2),
                "freight_total": round(freight_total, 2),
                "gross_margin": round(gross_margin, 2),
                "margin_pct": round(margin_pct, 2),
            }
        )

    return sorted(rows, key=lambda item: float(item["gross_margin"]), reverse=True)


def first_market_price() -> float:
    prices = queries.get_latest_market_prices()
    if not prices:
        return 0
    return float(prices[0]["price"] or 0)


def margin_comparison_chart(rows: list[dict[str, object]]):
    if not rows:
        return style_figure(go.Figure(), "Gross margin")

    figure = go.Figure()
    for commodity in sorted({row["commodity_symbol"] for row in rows}):
        commodity_rows = [row for row in rows if row["commodity_symbol"] == commodity]
        figure.add_bar(
            x=[row["mine_site"] for row in commodity_rows],
            y=[row["gross_margin"] for row in commodity_rows],
            name=commodity,
        )
    return style_figure(figure, "Gross margin")


def benchmark_chart(price: float, cost: float, freight: float, royalty: float, margin: float):
    rows = [
        {"label": "Market price", "value": price},
        {"label": "Operating cost", "value": cost},
        {"label": "Freight", "value": freight},
        {"label": "Royalty", "value": royalty},
        {"label": "Margin", "value": margin},
    ]
    figure = go.Figure(
        data=[
            go.Bar(
                x=[row["label"] for row in rows],
                y=[row["value"] for row in rows],
                marker_color=["#0f766e", "#b44d12", "#d6a62d", "#2563eb", "#111827"],
            )
        ]
    )
    return style_figure(figure, "USD / unit")


def variance_rows(lines: list[dict[str, object]]) -> list[dict[str, object]]:
    rows = []
    for line in lines:
        current = float(line["amount"] or 0)
        baseline = current * 0.94
        variance = current - baseline
        rows.append(
            {
                "cost_type": line["cost_type"],
                "current_amount": round(current, 2),
                "baseline_amount": round(baseline, 2),
                "variance_amount": round(variance, 2),
                "variance_pct": round((variance / baseline) * 100, 2) if baseline else 0,
            }
        )
    return rows
