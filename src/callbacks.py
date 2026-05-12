from dash import Input, Output

from src.pages.admin import page as admin_page
from src.pages.contracts import page as contracts_page
from src.pages.costs import page as costs_page
from src.pages.esg import page as esg_page
from src.pages.inventory import page as inventory_page
from src.pages.operations import page as operations_page
from src.pages.shipments import page as shipments_page


def register_callbacks(app) -> None:
    @app.callback(Output("page-content", "children"), Input("url", "pathname"))
    def render_page(pathname: str):
        if pathname == "/inventory":
            return inventory_page.layout()
        if pathname == "/contracts":
            return contracts_page.layout()
        if pathname == "/shipments":
            return shipments_page.layout()
        if pathname == "/costs":
            return costs_page.layout()
        if pathname == "/esg":
            return esg_page.layout()
        if pathname == "/admin":
            return admin_page.layout()
        return operations_page.layout()

    operations_page.register_callbacks(app)
    inventory_page.register_callbacks(app)
    contracts_page.register_callbacks(app)
    shipments_page.register_callbacks(app)
    costs_page.register_callbacks(app)
    esg_page.register_callbacks(app)
    admin_page.register_callbacks(app)
