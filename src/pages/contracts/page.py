from time import time

from dash import Input, Output, State, ctx, dcc, html, no_update

from src import queries
from src.pages.common import data_table, dropdown, option_values, page_header, panel, with_row_ids


CONTRACT_COLUMNS = [
    "contract_code",
    "buyer",
    "credit_rating",
    "mine_site",
    "commodity_symbol",
    "total_quantity",
    "unit",
    "benchmark_symbol",
    "premium_discount",
    "shipped_quantity",
    "allocated_quantity",
    "remaining_quantity",
    "status",
]
ALLOCATION_COLUMNS = [
    "contract_code",
    "buyer",
    "mine_site",
    "commodity_symbol",
    "batch_code",
    "storage_location",
    "allocated_quantity",
    "unit",
    "allocation_status",
    "inventory_status",
    "contract_status",
    "created_at",
]
CONTRACT_STATUSES = {"active", "draft", "closed"}
CURRENCIES = {"USD", "AUD", "CNY", "JPY", "EUR", "GBP", "CAD", "CHF", "KRW"}
PRICING_METHODS = {
    "benchmark_plus_premium",
    "fixed_discount_to_index",
    "spot_less_refining",
    "benchmark_less_penalty",
    "benchmark_plus_payable",
    "quarterly_benchmark",
    "fixed_price",
}


def layout() -> html.Div:
    contracts = queries.get_contract_exposure()
    allocations = queries.get_contract_allocations()
    return html.Div(
        children=[
            dcc.Store(id="contracts-refresh-token", data=0),
            page_header("Contracts & Buyers", "Contract exposure, pricing terms, and fulfillment"),
            html.Section(
                className="control-row",
                children=[
                    dropdown("contracts-buyer-filter", "Buyer", option_values(contracts, "buyer")),
                    dropdown("contracts-commodity-filter", "Commodity", option_values(contracts, "commodity_symbol")),
                    dropdown("contracts-status-filter", "Status", option_values(contracts, "status")),
                ],
            ),
            create_contract_modal(),
            delete_contract_modal(),
            panel(
                "Contract Exposure",
                data_table(
                    "contracts-table",
                    contracts,
                    CONTRACT_COLUMNS,
                    row_selectable="multi",
                    selected_rows_as_ids=True,
                ),
                actions=html.Div(
                    className="table-actions",
                    children=[
                        html.Button("Create Contract", id="contracts-create-button", className="primary-button compact-button"),
                        html.Button(
                            "Delete Selected",
                            id="contracts-delete-button",
                            className="danger-button compact-button",
                            disabled=True,
                        ),
                    ],
                ),
            ),
            panel(
                "Inventory Allocations",
                data_table(
                    "contract-allocations-table",
                    allocations,
                    ALLOCATION_COLUMNS,
                ),
            ),
            html.Div(id="contracts-action-output", className="action-output"),
        ]
    )


def register_callbacks(app) -> None:
    @app.callback(
        Output("contracts-table", "rowData"),
        Output("contract-allocations-table", "rowData"),
        Input("contracts-buyer-filter", "value"),
        Input("contracts-commodity-filter", "value"),
        Input("contracts-status-filter", "value"),
        Input("contracts-refresh-token", "data"),
    )
    def update_contracts(buyer: str, commodity: str, status: str, refresh_token):
        rows = queries.get_contract_exposure()
        allocations = queries.get_contract_allocations()
        if buyer != "All":
            rows = [row for row in rows if row["buyer"] == buyer]
            allocations = [row for row in allocations if row["buyer"] == buyer]
        if commodity != "All":
            rows = [row for row in rows if row["commodity_symbol"] == commodity]
            allocations = [row for row in allocations if row["commodity_symbol"] == commodity]
        if status != "All":
            rows = [row for row in rows if row["status"] == status]
            allocations = [row for row in allocations if row["contract_status"] == status]
        return with_row_ids(rows, CONTRACT_COLUMNS), with_row_ids(allocations, ALLOCATION_COLUMNS)

    @app.callback(
        Output("contracts-delete-button", "disabled"),
        Input("contracts-table", "selectedRows"),
    )
    def toggle_delete_button(selected_rows):
        return not bool(selected_contracts(selected_rows))

    @app.callback(
        Output("contracts-delete-modal", "className"),
        Output("contracts-delete-message", "children"),
        Input("contracts-delete-button", "n_clicks"),
        Input("contracts-delete-cancel", "n_clicks"),
        Input("contracts-delete-confirm-button", "n_clicks"),
        State("contracts-table", "selectedRows"),
        State("contracts-table", "rowData"),
        prevent_initial_call=True,
    )
    def manage_delete_modal(open_clicks, cancel_clicks, confirm_clicks, selected_rows, rows):
        if ctx.triggered_id != "contracts-delete-button":
            return "modal-backdrop hidden", ""
        selected = selected_contracts(selected_rows, rows)
        if not selected:
            return "modal-backdrop hidden", ""
        return "modal-backdrop", delete_confirmation_text(selected)

    @app.callback(
        Output("contracts-action-output", "children"),
        Output("contracts-refresh-token", "data"),
        Output("contracts-delete-modal", "className", allow_duplicate=True),
        Input("contracts-delete-confirm-button", "n_clicks"),
        State("contracts-table", "selectedRows"),
        State("contracts-table", "rowData"),
        prevent_initial_call=True,
    )
    def delete_selected_contracts(n_clicks, selected_rows, rows):
        selected = selected_contracts(selected_rows, rows)
        if not selected:
            return "Select one or more contracts first.", no_update, "modal-backdrop hidden"

        deleted = 0
        blocked = []
        for row in selected:
            contract_id = row.get("contract_id")
            if contract_id is None:
                blocked.append(str(row.get("contract_code") or "unknown contract"))
                continue
            row_deleted, reason = queries.delete_contract(int(contract_id))
            deleted += row_deleted
            if reason:
                blocked.append(f'{row.get("contract_code")}: {reason}')

        message = f"Deleted {deleted} selected contract{'s' if deleted != 1 else ''}."
        if blocked:
            message = f"{message} Could not delete: {'; '.join(blocked)}."
        return message, f"delete-contracts-{time()}", "modal-backdrop hidden"

    @app.callback(
        Output("contracts-create-modal", "className"),
        Output("contracts-create-feedback", "children"),
        Output("contracts-create-feedback", "className"),
        Output("contracts-create-code", "value"),
        Output("contracts-create-buyer", "value"),
        Output("contracts-create-site", "value"),
        Output("contracts-create-commodity", "value"),
        Output("contracts-create-start-date", "date"),
        Output("contracts-create-end-date", "date"),
        Output("contracts-create-total-quantity", "value"),
        Output("contracts-create-pricing-method", "value"),
        Output("contracts-create-status", "value"),
        Output("contracts-create-benchmark", "value"),
        Output("contracts-create-premium", "value"),
        Output("contracts-create-currency", "value"),
        Output("contracts-create-unit", "value"),
        Output("contracts-refresh-token", "data", allow_duplicate=True),
        Input("contracts-create-button", "n_clicks"),
        Input("contracts-create-cancel", "n_clicks"),
        Input("contracts-save-button", "n_clicks"),
        State("contracts-create-code", "value"),
        State("contracts-create-buyer", "value"),
        State("contracts-create-site", "value"),
        State("contracts-create-commodity", "value"),
        State("contracts-create-start-date", "date"),
        State("contracts-create-end-date", "date"),
        State("contracts-create-total-quantity", "value"),
        State("contracts-create-pricing-method", "value"),
        State("contracts-create-status", "value"),
        State("contracts-create-benchmark", "value"),
        State("contracts-create-premium", "value"),
        State("contracts-create-currency", "value"),
        State("contracts-create-unit", "value"),
        prevent_initial_call=True,
    )
    def manage_create_modal(
        open_clicks,
        cancel_clicks,
        save_clicks,
        code,
        buyer_id,
        site_id,
        commodity_id,
        start_date,
        end_date,
        total_quantity,
        pricing_method,
        status,
        benchmark,
        premium,
        currency,
        unit,
    ):
        trigger = ctx.triggered_id
        if trigger == "contracts-create-button":
            return open_create_contract_state()
        if trigger == "contracts-create-cancel":
            return empty_create_contract_state(no_update)

        errors = validate_contract_form(
            code,
            buyer_id,
            site_id,
            commodity_id,
            start_date,
            total_quantity,
            pricing_method,
            status,
            benchmark,
            currency,
            unit,
        )
        if errors:
            return create_contract_error(" ".join(errors))

        try:
            contract_id = queries.create_contract(
                int(buyer_id),
                int(site_id),
                int(commodity_id),
                str(code).strip(),
                str(start_date).strip(),
                str(end_date).strip() if str(end_date or "").strip() else None,
                float(total_quantity),
                str(pricing_method),
                str(status),
                str(benchmark).strip(),
                float(premium or 0),
                str(currency).strip().upper(),
                str(unit).strip(),
            )
        except Exception as exc:
            return create_contract_error(f"Could not create contract: {exc}")
        return empty_create_contract_state(f"create-contract-{contract_id}")

    @app.callback(
        Output("contracts-create-unit", "value", allow_duplicate=True),
        Input("contracts-create-commodity", "value"),
        prevent_initial_call=True,
    )
    def update_contract_unit(commodity_id):
        if not commodity_id:
            return no_update
        for row in queries.get_contract_form_options()["commodities"]:
            if int(row["id"]) == int(commodity_id):
                return row["unit"]
        return no_update


def create_contract_modal() -> html.Div:
    options = queries.get_contract_form_options()
    buyer_options = [{"label": row["name"], "value": row["id"]} for row in options["buyers"]]
    site_options = [{"label": row["name"], "value": row["id"]} for row in options["mine_sites"]]
    commodity_options = [
        {"label": f'{row["symbol"]} - {row["name"]}', "value": row["id"]}
        for row in options["commodities"]
    ]
    return html.Div(
        id="contracts-create-modal",
        className="modal-backdrop hidden",
        children=[
            html.Div(
                className="modal-dialog",
                children=[
                    html.Div(
                        className="modal-header",
                        children=[
                            html.H2("Create Contract"),
                            html.Button("Close", id="contracts-create-cancel", className="secondary-button"),
                        ],
                    ),
                    html.Div(
                        className="form-grid",
                        children=[
                            form_input("contracts-create-code", "Contract code", "text"),
                            form_dropdown("contracts-create-buyer", "Buyer", buyer_options),
                            form_dropdown("contracts-create-site", "Mine site", site_options),
                            form_dropdown("contracts-create-commodity", "Commodity", commodity_options),
                            form_date("contracts-create-start-date", "Start date", "2026-05-12"),
                            form_date("contracts-create-end-date", "End date"),
                            form_input("contracts-create-total-quantity", "Total quantity", "number", None, 0, 0.01),
                            form_dropdown(
                                "contracts-create-pricing-method",
                                "Pricing method",
                                [{"label": value.replace("_", " ").title(), "value": value} for value in sorted(PRICING_METHODS)],
                                "benchmark_plus_premium",
                            ),
                            form_dropdown(
                                "contracts-create-status",
                                "Status",
                                [{"label": value.title(), "value": value} for value in sorted(CONTRACT_STATUSES)],
                                "active",
                            ),
                            form_input("contracts-create-benchmark", "Benchmark symbol", "text"),
                            form_input("contracts-create-premium", "Premium / discount", "number", 0, None, 0.01),
                            form_dropdown(
                                "contracts-create-currency",
                                "Currency",
                                [{"label": value, "value": value} for value in sorted(CURRENCIES)],
                                "USD",
                            ),
                            form_input("contracts-create-unit", "Unit", "text"),
                        ],
                    ),
                    html.Div(id="contracts-create-feedback", className="form-feedback"),
                    html.Div(
                        className="modal-actions",
                        children=[
                            html.Button("Save Contract", id="contracts-save-button", className="primary-button"),
                        ],
                    ),
                ],
            )
        ],
    )


def delete_contract_modal() -> html.Div:
    return html.Div(
        id="contracts-delete-modal",
        className="modal-backdrop hidden",
        children=[
            html.Div(
                className="modal-dialog confirm-dialog",
                children=[
                    html.Div(
                        className="modal-header",
                        children=[
                            html.H2("Delete Contracts"),
                            html.Button("Cancel", id="contracts-delete-cancel", className="secondary-button"),
                        ],
                    ),
                    html.Div(id="contracts-delete-message", className="confirm-message"),
                    html.Div(
                        className="modal-actions",
                        children=[
                            html.Button("Delete", id="contracts-delete-confirm-button", className="danger-button"),
                        ],
                    ),
                ],
            )
        ],
    )


def form_input(component_id, label, input_type, value=None, min_value=None, step=None) -> html.Div:
    return html.Div(
        className="form-field",
        children=[
            html.Label(label),
            dcc.Input(
                id=component_id,
                className="text-input",
                type=input_type,
                value=value,
                min=min_value,
                step=step,
            ),
        ],
    )


def form_dropdown(component_id, label, options, value=None) -> html.Div:
    return html.Div(
        className="form-field",
        children=[
            html.Label(label),
            dcc.Dropdown(id=component_id, options=options, value=value, clearable=False),
        ],
    )


def form_date(component_id, label, value=None) -> html.Div:
    return html.Div(
        className="form-field",
        children=[
            html.Label(label),
            dcc.DatePickerSingle(
                id=component_id,
                date=value,
                display_format="YYYY-MM-DD",
                className="date-input",
            ),
        ],
    )


def validate_contract_form(
    code,
    buyer_id,
    site_id,
    commodity_id,
    start_date,
    total_quantity,
    pricing_method,
    status,
    benchmark,
    currency,
    unit,
) -> list[str]:
    errors = []
    if not str(code or "").strip():
        errors.append("Enter a contract code.")
    if not buyer_id:
        errors.append("Select a buyer.")
    if not site_id:
        errors.append("Select a mine site.")
    if not commodity_id:
        errors.append("Select a commodity.")
    if not str(start_date or "").strip():
        errors.append("Enter a start date.")
    if pricing_method not in PRICING_METHODS:
        errors.append("Choose a valid pricing method.")
    if status not in CONTRACT_STATUSES:
        errors.append("Choose a valid status.")
    if not str(benchmark or "").strip():
        errors.append("Enter a benchmark symbol.")
    if currency not in CURRENCIES:
        errors.append("Choose a valid currency.")
    if not str(unit or "").strip():
        errors.append("Enter a unit.")
    try:
        if float(total_quantity or 0) <= 0:
            errors.append("Total quantity must be positive.")
    except (TypeError, ValueError):
        errors.append("Total quantity must be a number.")
    return errors


def open_create_contract_state():
    return (
        "modal-backdrop",
        "",
        "form-feedback",
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
    )


def create_contract_error(message):
    return (
        "modal-backdrop",
        message,
        "form-feedback error",
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
        no_update,
    )


def empty_create_contract_state(refresh_token):
    return (
        "modal-backdrop hidden",
        "",
        "form-feedback",
        "",
        None,
        None,
        None,
        "2026-05-12",
        "",
        None,
        "benchmark_plus_premium",
        "active",
        "",
        0,
        "USD",
        "",
        refresh_token,
    )


def selected_contracts(selected_rows, rows: list[dict[str, object]] | None = None) -> list[dict[str, object]]:
    if not selected_rows:
        return []
    if isinstance(selected_rows, list):
        return selected_rows
    if isinstance(selected_rows, dict) and rows:
        selected_ids = {str(row_id) for row_id in selected_rows.get("ids", [])}
        return [row for row in rows if str(row.get("contract_id")) in selected_ids]
    return []


def delete_confirmation_text(selected: list[dict[str, object]]) -> str:
    count = len(selected)
    return f"Delete {count} selected contract{'s' if count != 1 else ''}?"
