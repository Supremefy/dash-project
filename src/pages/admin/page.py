from time import time

from dash import Input, Output, State, ctx, dcc, html, no_update

from src import queries
from src.db import DB_PATH, fetch_all
from src.pages.common import data_table, kpi_grid, page_header, panel, with_row_ids


BATCH_COLUMNS = [
    "batch_code",
    "mine_site",
    "commodity_symbol",
    "commodity_name",
    "production_date",
    "quantity",
    "unit",
    "grade",
    "status",
]
COMBINATION_COLUMNS = [
    "mine_site",
    "commodity_symbol",
    "commodity_name",
    "unit",
    "batch_count",
    "produced_quantity",
    "first_production_date",
    "latest_production_date",
]
BATCH_STATUSES = {"available", "reserved", "in_transit", "closed"}


def layout() -> html.Div:
    batches = queries.get_production_batches()
    combinations = queries.get_production_batch_combinations()
    rows = table_counts()

    return html.Div(
        children=[
            dcc.Store(id="admin-refresh-token", data=0),
            page_header("Admin / Data Tools", "Database state and development checks"),
            kpi_grid([("Database", DB_PATH.name), ("Tables", len(rows)), ("Total rows", sum(row["row_count"] for row in rows))]),
            create_batch_modal(),
            delete_batch_modal(),
            panel(
                "Production Batch Combinations",
                data_table("admin-production-combinations-table", combinations, COMBINATION_COLUMNS),
            ),
            panel(
                "Production Batches",
                data_table(
                    "admin-production-batches-table",
                    batches,
                    BATCH_COLUMNS,
                    row_selectable="multi",
                    selected_rows_as_ids=True,
                ),
                actions=html.Div(
                    className="table-actions",
                    children=[
                        html.Button("Create Batch", id="admin-create-batch-button", className="primary-button compact-button"),
                        html.Button(
                            "Delete Selected",
                            id="admin-delete-batch-button",
                            className="danger-button compact-button",
                            disabled=True,
                        ),
                    ],
                ),
            ),
            panel("Table Counts", data_table("admin-table", rows, ["table_name", "row_count"])),
            html.Div(id="admin-action-output", className="action-output"),
        ]
    )


def register_callbacks(app) -> None:
    @app.callback(
        Output("admin-production-combinations-table", "rowData"),
        Output("admin-production-batches-table", "rowData"),
        Output("admin-table", "rowData"),
        Input("admin-refresh-token", "data"),
    )
    def refresh_admin_tables(refresh_token):
        combinations = queries.get_production_batch_combinations()
        batches = queries.get_production_batches()
        rows = table_counts()
        return (
            with_row_ids(combinations, COMBINATION_COLUMNS),
            with_row_ids(batches, BATCH_COLUMNS),
            with_row_ids(rows, ["table_name", "row_count"]),
        )

    @app.callback(
        Output("admin-delete-batch-button", "disabled"),
        Input("admin-production-batches-table", "selectedRows"),
    )
    def toggle_delete_button(selected_rows):
        return not bool(selected_batches(selected_rows))

    @app.callback(
        Output("admin-delete-batch-modal", "className"),
        Output("admin-delete-batch-message", "children"),
        Input("admin-delete-batch-button", "n_clicks"),
        Input("admin-delete-batch-cancel", "n_clicks"),
        Input("admin-delete-batch-confirm", "n_clicks"),
        State("admin-production-batches-table", "selectedRows"),
        State("admin-production-batches-table", "rowData"),
        prevent_initial_call=True,
    )
    def manage_delete_modal(open_clicks, cancel_clicks, confirm_clicks, selected_rows, rows):
        if ctx.triggered_id != "admin-delete-batch-button":
            return "modal-backdrop hidden", ""
        selected = selected_batches(selected_rows, rows)
        if not selected:
            return "modal-backdrop hidden", ""
        return "modal-backdrop", delete_confirmation_text(selected)

    @app.callback(
        Output("admin-action-output", "children"),
        Output("admin-refresh-token", "data"),
        Output("admin-delete-batch-modal", "className", allow_duplicate=True),
        Input("admin-delete-batch-confirm", "n_clicks"),
        State("admin-production-batches-table", "selectedRows"),
        State("admin-production-batches-table", "rowData"),
        prevent_initial_call=True,
    )
    def delete_selected_batches(n_clicks, selected_rows, rows):
        selected = selected_batches(selected_rows, rows)
        if not selected:
            return "Select one or more production batches first.", no_update, "modal-backdrop hidden"

        deleted = 0
        blocked = []
        for row in selected:
            batch_id = row.get("production_batch_id")
            batch_code = row.get("batch_code") or batch_id
            if batch_id is None:
                blocked.append(str(batch_code))
                continue
            row_deleted, reason = queries.delete_production_batch(int(batch_id))
            deleted += row_deleted
            if reason:
                blocked.append(f"{batch_code}: {reason}")

        message = f"Deleted {deleted} production batch{'es' if deleted != 1 else ''}."
        if blocked:
            message = f"{message} Could not delete: {'; '.join(blocked)}."
        return message, f"delete-batches-{time()}", "modal-backdrop hidden"

    @app.callback(
        Output("admin-create-batch-modal", "className"),
        Output("admin-create-batch-feedback", "children"),
        Output("admin-create-batch-feedback", "className"),
        Output("admin-create-batch-code", "value"),
        Output("admin-create-batch-site", "value"),
        Output("admin-create-batch-commodity", "value"),
        Output("admin-create-batch-date", "date"),
        Output("admin-create-batch-quantity", "value"),
        Output("admin-create-batch-unit", "value"),
        Output("admin-create-batch-grade", "value"),
        Output("admin-create-batch-status", "value"),
        Output("admin-refresh-token", "data", allow_duplicate=True),
        Input("admin-create-batch-button", "n_clicks"),
        Input("admin-create-batch-cancel", "n_clicks"),
        Input("admin-save-batch-button", "n_clicks"),
        State("admin-create-batch-code", "value"),
        State("admin-create-batch-site", "value"),
        State("admin-create-batch-commodity", "value"),
        State("admin-create-batch-date", "date"),
        State("admin-create-batch-quantity", "value"),
        State("admin-create-batch-unit", "value"),
        State("admin-create-batch-grade", "value"),
        State("admin-create-batch-status", "value"),
        prevent_initial_call=True,
    )
    def manage_create_modal(
        open_clicks,
        cancel_clicks,
        save_clicks,
        batch_code,
        site_id,
        commodity_id,
        production_date,
        quantity,
        unit,
        grade,
        status,
    ):
        trigger = ctx.triggered_id
        if trigger == "admin-create-batch-button":
            return open_create_state()
        if trigger == "admin-create-batch-cancel":
            return empty_create_state(no_update)

        errors = validate_batch_form(batch_code, site_id, commodity_id, production_date, quantity, unit, grade, status)
        if errors:
            return create_error(" ".join(errors))

        try:
            batch_id = queries.create_production_batch(
                int(site_id),
                int(commodity_id),
                str(batch_code).strip(),
                str(production_date).strip(),
                float(quantity),
                str(unit).strip(),
                float(grade) if grade not in (None, "") else None,
                str(status),
            )
        except Exception as exc:
            return create_error(f"Could not create production batch: {exc}")
        return empty_create_state(f"create-batch-{batch_id}")

    @app.callback(
        Output("admin-create-batch-unit", "value", allow_duplicate=True),
        Input("admin-create-batch-commodity", "value"),
        prevent_initial_call=True,
    )
    def update_batch_unit(commodity_id):
        if not commodity_id:
            return no_update
        for row in queries.get_production_batch_form_options()["commodities"]:
            if int(row["id"]) == int(commodity_id):
                return row["unit"]
        return no_update


def table_counts() -> list[dict[str, object]]:
    tables = fetch_all(
        """
        SELECT name AS table_name
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        ORDER BY name
        """
    )
    rows = []
    for table in tables:
        table_name = table["table_name"]
        count_row = fetch_all(f"SELECT COUNT(*) AS row_count FROM {table_name}")[0]
        rows.append({"table_name": table_name, "row_count": count_row["row_count"]})
    return rows


def create_batch_modal() -> html.Div:
    options = queries.get_production_batch_form_options()
    site_options = [{"label": row["name"], "value": row["id"]} for row in options["mine_sites"]]
    commodity_options = [
        {"label": f'{row["symbol"]} - {row["name"]}', "value": row["id"]}
        for row in options["commodities"]
    ]
    return html.Div(
        id="admin-create-batch-modal",
        className="modal-backdrop hidden",
        children=[
            html.Div(
                className="modal-dialog",
                children=[
                    html.Div(
                        className="modal-header",
                        children=[
                            html.H2("Create Production Batch"),
                            html.Button("Close", id="admin-create-batch-cancel", className="secondary-button"),
                        ],
                    ),
                    html.Div(
                        className="form-grid",
                        children=[
                            form_input("admin-create-batch-code", "Batch code", "text"),
                            form_dropdown("admin-create-batch-site", "Mine site", site_options),
                            form_dropdown("admin-create-batch-commodity", "Commodity", commodity_options),
                            form_date("admin-create-batch-date", "Production date", "2026-05-13"),
                            form_input("admin-create-batch-quantity", "Quantity", "number", None, 0, 0.01),
                            form_input("admin-create-batch-unit", "Unit", "text"),
                            form_input("admin-create-batch-grade", "Grade", "number", None, None, 0.01),
                            form_dropdown(
                                "admin-create-batch-status",
                                "Status",
                                [{"label": value.replace("_", " ").title(), "value": value} for value in sorted(BATCH_STATUSES)],
                                "available",
                            ),
                        ],
                    ),
                    html.Div(id="admin-create-batch-feedback", className="form-feedback"),
                    html.Div(
                        className="modal-actions",
                        children=[html.Button("Save Batch", id="admin-save-batch-button", className="primary-button")],
                    ),
                ],
            )
        ],
    )


def delete_batch_modal() -> html.Div:
    return html.Div(
        id="admin-delete-batch-modal",
        className="modal-backdrop hidden",
        children=[
            html.Div(
                className="modal-dialog confirm-dialog",
                children=[
                    html.Div(
                        className="modal-header",
                        children=[
                            html.H2("Delete Production Batches"),
                            html.Button("Cancel", id="admin-delete-batch-cancel", className="secondary-button"),
                        ],
                    ),
                    html.Div(id="admin-delete-batch-message", className="confirm-message"),
                    html.Div(
                        className="modal-actions",
                        children=[html.Button("Delete", id="admin-delete-batch-confirm", className="danger-button")],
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
        children=[html.Label(label), dcc.Dropdown(id=component_id, options=options, value=value, clearable=False)],
    )


def form_date(component_id, label, value=None) -> html.Div:
    return html.Div(
        className="form-field",
        children=[
            html.Label(label),
            dcc.DatePickerSingle(id=component_id, date=value, display_format="YYYY-MM-DD", className="date-input"),
        ],
    )


def validate_batch_form(batch_code, site_id, commodity_id, production_date, quantity, unit, grade, status) -> list[str]:
    errors = []
    if not str(batch_code or "").strip():
        errors.append("Enter a batch code.")
    if not site_id:
        errors.append("Select a mine site.")
    if not commodity_id:
        errors.append("Select a commodity.")
    if not str(production_date or "").strip():
        errors.append("Select a production date.")
    if not str(unit or "").strip():
        errors.append("Enter a unit.")
    if status not in BATCH_STATUSES:
        errors.append("Choose a valid status.")
    try:
        if float(quantity or 0) < 0:
            errors.append("Quantity cannot be negative.")
    except (TypeError, ValueError):
        errors.append("Quantity must be a number.")
    if grade not in (None, ""):
        try:
            float(grade)
        except (TypeError, ValueError):
            errors.append("Grade must be a number.")
    return errors


def open_create_state():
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
    )


def create_error(message):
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
    )


def empty_create_state(refresh_token):
    return (
        "modal-backdrop hidden",
        "",
        "form-feedback",
        "",
        None,
        None,
        "2026-05-13",
        None,
        "",
        None,
        "available",
        refresh_token,
    )


def selected_batches(selected_rows, rows: list[dict[str, object]] | None = None) -> list[dict[str, object]]:
    if not selected_rows:
        return []
    if isinstance(selected_rows, list):
        return selected_rows
    if isinstance(selected_rows, dict) and rows:
        selected_ids = {str(row_id) for row_id in selected_rows.get("ids", [])}
        return [row for row in rows if str(row.get("production_batch_id")) in selected_ids]
    return []


def delete_confirmation_text(selected: list[dict[str, object]]) -> str:
    count = len(selected)
    return f"Delete {count} selected production batch{'es' if count != 1 else ''}?"
