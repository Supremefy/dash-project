from time import time

from dash import Input, Output, State, ctx, dcc, html, no_update

from src import queries
from src.pages.common import data_table, dropdown, option_values, page_header, panel, with_row_ids


SHIPMENT_COLUMNS = [
    "tracking_reference",
    "shipment_date",
    "status",
    "buyer",
    "destination_port",
    "mine_site",
    "commodity_symbol",
    "batch_code",
    "quantity",
    "unit",
]
SHIPMENT_STATUSES = {"planned", "shipping", "shipped", "cancelled"}


def layout() -> html.Div:
    shipments = queries.get_shipment_status()
    return html.Div(
        children=[
            dcc.Store(id="shipments-refresh-token", data=0),
            page_header("Shipments", "Planned, loaded, and in-transit physical movements"),
            html.Section(
                className="control-row",
                children=[
                    dropdown("shipments-status-filter", "Status", option_values(shipments, "status")),
                    dropdown("shipments-buyer-filter", "Buyer", option_values(shipments, "buyer")),
                    dropdown("shipments-port-filter", "Destination", option_values(shipments, "destination_port")),
                    html.Div(
                        className="control-field",
                        children=[
                            html.Label("Filters"),
                            html.Button("Clear Filters", id="shipments-clear-filters", className="secondary-button full-button"),
                        ],
                    ),
                ],
            ),
            delete_shipment_modal(),
            panel(
                "Shipment Board",
                data_table(
                    "shipments-table",
                    shipments,
                    SHIPMENT_COLUMNS,
                    row_selectable="multi",
                    selected_rows_as_ids=True,
                    editable_columns={"status"},
                    select_options={"status": sorted(SHIPMENT_STATUSES)},
                ),
                actions=html.Div(
                    className="table-actions",
                    children=[
                        html.Button(
                            "Delete Selected",
                            id="shipments-delete-button",
                            className="danger-button compact-button",
                            disabled=True,
                        ),
                    ],
                ),
            ),
            html.Div(id="shipments-row-count", className="table-count"),
            html.Div(id="shipments-action-output", className="action-output"),
        ]
    )


def register_callbacks(app) -> None:
    @app.callback(
        Output("shipments-table", "rowData"),
        Input("url", "pathname"),
        Input("shipments-status-filter", "value"),
        Input("shipments-buyer-filter", "value"),
        Input("shipments-port-filter", "value"),
        Input("shipments-refresh-token", "data"),
    )
    def update_shipments(pathname: str, status: str, buyer: str, port: str, refresh_token):
        rows = queries.get_shipment_status()
        if status != "All":
            rows = [row for row in rows if row["status"] == status]
        if buyer != "All":
            rows = [row for row in rows if row["buyer"] == buyer]
        if port != "All":
            rows = [row for row in rows if row["destination_port"] == port]
        return with_row_ids(rows, SHIPMENT_COLUMNS)

    @app.callback(
        Output("shipments-status-filter", "value"),
        Output("shipments-buyer-filter", "value"),
        Output("shipments-port-filter", "value"),
        Input("shipments-clear-filters", "n_clicks"),
        prevent_initial_call=True,
    )
    def clear_filters(n_clicks):
        return "All", "All", "All"

    @app.callback(
        Output("shipments-row-count", "children"),
        Input("shipments-table", "rowData"),
        Input("shipments-status-filter", "value"),
        Input("shipments-buyer-filter", "value"),
        Input("shipments-port-filter", "value"),
    )
    def update_row_count(rows, status, buyer, port):
        total = len(queries.get_shipment_status())
        visible = len(rows or [])
        active_filters = [
            label
            for label, value in {
                "status": status,
                "buyer": buyer,
                "destination": port,
            }.items()
            if value and value != "All"
        ]
        filter_text = f" Filters active: {', '.join(active_filters)}." if active_filters else ""
        return f"Showing {visible} of {total} shipments.{filter_text}"

    @app.callback(
        Output("shipments-delete-button", "disabled"),
        Input("shipments-table", "selectedRows"),
    )
    def toggle_delete_button(selected_rows):
        return not bool(selected_shipments(selected_rows))

    @app.callback(
        Output("shipments-delete-modal", "className"),
        Output("shipments-delete-message", "children"),
        Input("shipments-delete-button", "n_clicks"),
        Input("shipments-delete-cancel", "n_clicks"),
        Input("shipments-delete-confirm-button", "n_clicks"),
        State("shipments-table", "selectedRows"),
        State("shipments-table", "rowData"),
        prevent_initial_call=True,
    )
    def manage_delete_modal(open_clicks, cancel_clicks, confirm_clicks, selected_rows, rows):
        if ctx.triggered_id != "shipments-delete-button":
            return "modal-backdrop hidden", ""
        selected = selected_shipments(selected_rows, rows)
        if not selected:
            return "modal-backdrop hidden", ""
        return "modal-backdrop", delete_confirmation_text(selected)

    @app.callback(
        Output("shipments-action-output", "children"),
        Output("shipments-refresh-token", "data"),
        Output("shipments-delete-modal", "className", allow_duplicate=True),
        Input("shipments-delete-confirm-button", "n_clicks"),
        State("shipments-table", "selectedRows"),
        State("shipments-table", "rowData"),
        prevent_initial_call=True,
    )
    def delete_selected_shipments(n_clicks, selected_rows, rows):
        selected = selected_shipments(selected_rows, rows)
        if not selected:
            return "Select one or more shipments first.", no_update, "modal-backdrop hidden"

        deleted = 0
        blocked = []
        for row in selected:
            shipment_id = row.get("shipment_id")
            tracking_reference = row.get("tracking_reference")
            try:
                if shipment_id is not None:
                    row_deleted = queries.delete_shipment(int(shipment_id))
                elif tracking_reference:
                    row_deleted = queries.delete_shipment_by_reference(str(tracking_reference))
                else:
                    row_deleted = 0
                deleted += row_deleted
                if row_deleted == 0:
                    blocked.append(str(tracking_reference or shipment_id or "unknown shipment"))
            except Exception:
                blocked.append(str(tracking_reference or shipment_id))

        message = f"Deleted {deleted} selected shipment{'s' if deleted != 1 else ''}."
        if blocked:
            message = f"{message} Could not delete: {', '.join(blocked)}."
        return message, f"delete-shipments-{time()}", "modal-backdrop hidden"

    @app.callback(
        Output("shipments-action-output", "children", allow_duplicate=True),
        Output("shipments-refresh-token", "data", allow_duplicate=True),
        Input("shipments-table", "cellValueChanged"),
        prevent_initial_call=True,
    )
    def persist_shipment_status_edit(changes):
        if not changes:
            return no_update, no_update
        change = changes[0] if isinstance(changes, list) else changes
        field = str(change.get("colId") or "")
        row = change.get("data") or {}
        shipment_id = row.get("shipment_id")
        old_value = change.get("oldValue")
        new_value = row.get(field, change.get("newValue"))

        if old_value == new_value:
            return no_update, no_update
        if field != "status":
            return "Only shipment status can be edited from this table.", no_update
        if not shipment_id:
            return "Shipment id is missing, so the status was not saved.", no_update
        if new_value not in SHIPMENT_STATUSES:
            return "Choose a valid shipment status.", row.get("row_id") or shipment_id

        try:
            updated = queries.update_shipment_status(int(shipment_id), str(new_value))
        except Exception as exc:
            return f"Shipment status update failed: {exc}", row.get("row_id") or shipment_id
        if not updated:
            return "No matching shipment was updated.", row.get("row_id") or shipment_id
        return (
            f"Saved shipment {row.get('tracking_reference') or shipment_id} as {str(new_value).replace('_', ' ')}.",
            f"edit-shipment-{shipment_id}-status-{change.get('timestamp', time())}",
        )


def delete_shipment_modal() -> html.Div:
    return html.Div(
        id="shipments-delete-modal",
        className="modal-backdrop hidden",
        children=[
            html.Div(
                className="modal-dialog confirm-dialog",
                children=[
                    html.Div(
                        className="modal-header",
                        children=[
                            html.H2("Delete Shipments"),
                            html.Button("Cancel", id="shipments-delete-cancel", className="secondary-button"),
                        ],
                    ),
                    html.Div(id="shipments-delete-message", className="confirm-message"),
                    html.Div(
                        className="modal-actions",
                        children=[
                            html.Button(
                                "Delete",
                                id="shipments-delete-confirm-button",
                                className="danger-button",
                            ),
                        ],
                    ),
                ],
            )
        ],
    )


def selected_shipments(selected_rows, rows: list[dict[str, object]] | None = None) -> list[dict[str, object]]:
    if not selected_rows:
        return []
    if isinstance(selected_rows, list):
        return selected_rows
    if isinstance(selected_rows, dict) and rows:
        selected_ids = {str(row_id) for row_id in selected_rows.get("ids", [])}
        return [row for row in rows if str(row.get("shipment_id")) in selected_ids]
    return []


def delete_confirmation_text(selected_rows: list[dict[str, object]]) -> str:
    count = len(selected_rows)
    return f"Delete {count} selected shipment{'s' if count != 1 else ''}?"
