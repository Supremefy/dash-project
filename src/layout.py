from dash import dcc, html


NAV_ITEMS = [
    ("Operations", "/"),
    ("Inventory", "/inventory"),
    ("Contracts", "/contracts"),
    ("Shipments", "/shipments"),
    ("Costs", "/costs"),
    ("ESG", "/esg"),
    ("Admin", "/admin"),
]


def create_layout() -> html.Div:
    return html.Div(
        className="app-shell",
        children=[
            dcc.Location(id="url"),
            html.Header(
                className="topbar",
                children=[
                    html.Div(
                        className="brand-block",
                        children=[
                            html.Div("Mining Trading Platform", className="brand-title"),
                            html.Div("Physical commodities operations", className="brand-subtitle"),
                        ],
                    ),
                    html.Nav(
                        className="nav-links",
                        children=[
                            dcc.Link(label, href=href, className="nav-link")
                            for label, href in NAV_ITEMS
                        ],
                    ),
                ],
            ),
            html.Main(id="page-content", className="page-content"),
        ],
    )
