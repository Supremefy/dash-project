from dash import dcc, html

from src import queries
from src.pages.common import data_table, esg_chart, page_header, panel


def layout() -> html.Div:
    metrics = queries.get_environmental_summary()
    return html.Div(
        children=[
            page_header("ESG Metrics", "Water, energy, emissions, and waste by mine site"),
            html.Section(
                className="split-grid",
                children=[
                    panel(
                        "CO2 Emissions",
                        dcc.Graph(figure=esg_chart(metrics), config={"displayModeBar": False}),
                    ),
                    panel(
                        "Environmental Summary",
                        data_table(
                            "esg-table",
                            metrics,
                            [
                                "mine_site",
                                "country",
                                "metric_date",
                                "water_usage",
                                "energy_usage",
                                "co2_emissions",
                                "waste_generated",
                            ],
                        ),
                    ),
                ],
            ),
        ]
    )


def register_callbacks(app) -> None:
    return None
