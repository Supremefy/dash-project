from __future__ import annotations

from dash import Input, Output, State, ctx, dcc, html, no_update

from src import queries
from src.pages.common import (
    data_table,
    dropdown,
    filter_rows,
    format_money,
    format_number,
    kpi_grid,
    number_input,
    option_values,
    page_header,
    panel,
    text_input,
)


INVENTORY_STATUSES = {"in_stock", "reserved", "planned_shipping", "in_transit", "shipped", "quality_hold"}
EDITABLE_INVENTORY_FIELDS = {
    "storage_location",
    "available_quantity",
    "unit",
    "status",
}


def layout() -> html.Div:
    inventory = enrich_inventory(queries.get_inventory_overview())
    return html.Div(
        children=[
            dcc.Store(id="inventory-refresh-token", data=0),
            page_header("Inventory & Quality", "Tradable lots, assays, storage, and batch status"),
            html.Section(
                className="control-row dense-controls inventory-controls",
                children=[
                    dropdown("inventory-site-filter", "Mine site", option_values(inventory, "mine_site")),
                    dropdown("inventory-commodity-filter", "Commodity", option_values(inventory, "commodity_symbol")),
                    dropdown("inventory-status-filter", "Status", option_values(inventory, "status")),
                    text_input("inventory-search", "Search", "Batch or storage"),
                    number_input("inventory-grade-min", "Min grade", None, 0, 0.1),
                    number_input("inventory-moisture-max", "Max moisture", None, 0, 0.1),
                    number_input("inventory-quantity-min", "Min available", None, 0, 100),
                    number_input("inventory-price-input", "Benchmark price", first_market_price(inventory), 0, 1),
                    number_input("inventory-premium-input", "Premium / discount", 0, None, 1),
                ],
            ),
            create_inventory_modal(),
            delete_inventory_modal(),
            html.Section(
                className="split-grid inventory-workbench",
                children=[
                    panel(
                        "Inventory Lots",
                        data_table(
                            "inventory-table",
                            inventory,
                            [
                                "mine_site",
                                "country",
                                "commodity_symbol",
                                "batch_code",
                                "production_date",
                                "storage_location",
                                "assay_grade",
                                "moisture_pct",
                                "impurity_pct",
                                "available_quantity",
                                "reserved_quantity",
                                "unit",
                                "status",
                                "tradability_score",
                            ],
                            row_selectable="multi",
                            editable_columns={
                                "storage_location",
                                "available_quantity",
                                "unit",
                                "status",
                            },
                            select_options={"status": sorted(INVENTORY_STATUSES)},
                        ),
                        "wide-panel",
                        actions=html.Div(
                            className="table-actions",
                            children=[
                                html.Button("Create Lot", id="inventory-create-button", className="primary-button compact-button"),
                                html.Button(
                                    "Delete Selected",
                                    id="inventory-delete-button",
                                    className="danger-button compact-button",
                                    disabled=True,
                                ),
                            ],
                        ),
                    ),
                    html.Div(
                        children=[
                            panel("Selected Lots", html.Div(id="inventory-selected-summary", className="summary-list")),
                            panel("Lot Details", html.Div(id="inventory-lot-details", className="detail-list")),
                            panel(
                                "Actions",
                                html.Div(
                                    className="action-panel",
                                    children=[
                                        dcc.Dropdown(
                                            id="inventory-action-type",
                                            value="reserve",
                                            clearable=False,
                                            options=[
                                                {"label": "Reserve inventory", "value": "reserve"},
                                                {"label": "Release reserved stock", "value": "release"},
                                                {"label": "Create shipment", "value": "shipment"},
                                                {"label": "Create offer", "value": "offer"},
                                                {"label": "Attach to contract", "value": "contract"},
                                            ],
                                        ),
                                        html.Div(
                                            id="inventory-action-quantity-wrapper",
                                            className="hidden",
                                            children=[
                                                number_input(
                                                    "inventory-action-quantity",
                                                    "Action quantity per lot",
                                                    None,
                                                    0,
                                                    None,
                                                    0.01,
                                                    True,
                                                ),
                                                html.Div(id="inventory-action-quantity-hint", className="field-hint"),
                                            ],
                                        ),
                                        html.Div(
                                            id="inventory-contract-wrapper",
                                            className="hidden",
                                            children=[
                                                html.Label("Contract"),
                                                dcc.Dropdown(
                                                    id="inventory-contract-select",
                                                    placeholder="Select a matching contract",
                                                    clearable=False,
                                                ),
                                                html.Div(id="inventory-contract-hint", className="field-hint"),
                                            ],
                                        ),
                                        html.Button("Run Action", id="inventory-action-button", className="primary-button"),
                                        html.Div(id="inventory-action-output", className="action-output"),
                                        html.Div(id="inventory-grid-output", className="action-output"),
                                    ],
                                ),
                            ),
                        ]
                    ),
                ],
            ),
        ]
    )


def register_callbacks(app) -> None:
    @app.callback(
        Output("inventory-table", "rowData"),
        Input("inventory-site-filter", "value"),
        Input("inventory-commodity-filter", "value"),
        Input("inventory-status-filter", "value"),
        Input("inventory-search", "value"),
        Input("inventory-grade-min", "value"),
        Input("inventory-moisture-max", "value"),
        Input("inventory-quantity-min", "value"),
        Input("inventory-refresh-token", "data"),
    )
    def update_inventory(site, commodity, status, search, grade_min, moisture_max, quantity_min, refresh_token):
        rows = enrich_inventory(queries.get_inventory_overview())
        rows = filter_rows(rows, site, commodity, status)

        if search:
            needle = search.casefold()
            rows = [
                row
                for row in rows
                if needle in str(row["batch_code"]).casefold()
                or needle in str(row["storage_location"]).casefold()
            ]
        if grade_min is not None:
            rows = [row for row in rows if float(row.get("assay_grade") or 0) >= float(grade_min)]
        if moisture_max is not None:
            rows = [row for row in rows if float(row.get("moisture_pct") or 0) <= float(moisture_max)]
        if quantity_min is not None:
            rows = [row for row in rows if float(row.get("available_quantity") or 0) >= float(quantity_min)]
        return rows

    @app.callback(
        Output("inventory-create-unit", "value"),
        Input("inventory-create-batch", "value"),
    )
    def update_create_unit(batch_id):
        if not batch_id:
            return ""
        batch = queries.get_production_batch(int(batch_id))
        return str(batch.get("unit") or "") if batch else ""

    @app.callback(
        Output("inventory-create-modal", "className"),
        Output("inventory-create-feedback", "children"),
        Output("inventory-create-feedback", "className"),
        Output("inventory-create-batch", "value"),
        Output("inventory-create-location", "value"),
        Output("inventory-create-available", "value"),
        Output("inventory-create-reserved", "value"),
        Output("inventory-create-status", "value"),
        Output("inventory-refresh-token", "data"),
        Input("inventory-create-button", "n_clicks"),
        Input("inventory-create-cancel", "n_clicks"),
        Input("inventory-save-button", "n_clicks"),
        State("inventory-create-batch", "value"),
        State("inventory-create-location", "value"),
        State("inventory-create-available", "value"),
        State("inventory-create-reserved", "value"),
        State("inventory-create-unit", "value"),
        State("inventory-create-status", "value"),
        prevent_initial_call=True,
    )
    def manage_create_modal(
        open_clicks,
        cancel_clicks,
        save_clicks,
        batch_id,
        location,
        available_quantity,
        reserved_quantity,
        unit,
        status,
    ):
        trigger = ctx.triggered_id
        if trigger == "inventory-create-button":
            return "modal-backdrop", "", "form-feedback", no_update, no_update, no_update, no_update, no_update, no_update
        if trigger == "inventory-create-cancel":
            return "modal-backdrop hidden", "", "form-feedback", None, "", None, 0, "in_stock", no_update

        errors = validate_inventory_lot(batch_id, location, available_quantity, reserved_quantity, unit, status)
        if errors:
            return (
                "modal-backdrop",
                " ".join(errors),
                "form-feedback error",
                no_update,
                no_update,
                no_update,
                no_update,
                no_update,
                no_update,
            )

        lot_id = queries.create_inventory_lot(
            int(batch_id),
            str(location).strip(),
            float(available_quantity or 0),
            float(reserved_quantity or 0),
            str(unit).strip(),
            str(status),
        )
        return (
            "modal-backdrop hidden",
            f"Inventory lot {lot_id} saved.",
            "form-feedback success",
            None,
            "",
            None,
            0,
            "in_stock",
            lot_id,
        )

    @app.callback(
        Output("inventory-delete-button", "disabled"),
        Input("inventory-table", "selectedRows"),
    )
    def toggle_delete_button(selected_rows):
        return not bool(selected_records(selected_rows))

    @app.callback(
        Output("inventory-delete-modal", "className"),
        Output("inventory-delete-message", "children"),
        Input("inventory-delete-button", "n_clicks"),
        Input("inventory-delete-cancel", "n_clicks"),
        Input("inventory-delete-confirm-button", "n_clicks"),
        State("inventory-table", "selectedRows"),
        prevent_initial_call=True,
    )
    def manage_delete_modal(open_clicks, cancel_clicks, confirm_clicks, selected_rows):
        trigger = ctx.triggered_id
        selected = selected_records(selected_rows)
        if trigger == "inventory-delete-button":
            if not selected:
                return "modal-backdrop hidden", ""
            return "modal-backdrop", delete_confirmation_text(selected)
        return "modal-backdrop hidden", ""

    @app.callback(
        Output("inventory-grid-output", "children", allow_duplicate=True),
        Output("inventory-refresh-token", "data", allow_duplicate=True),
        Input("inventory-table", "cellValueChanged"),
        prevent_initial_call=True,
    )
    def persist_grid_edit(changes):
        if not changes:
            return no_update, no_update
        change = changes[0]
        field = str(change.get("colId") or "")
        row = change.get("data") or {}
        lot_id = row.get("inventory_lot_id")
        old_value = change.get("oldValue")
        new_value = row.get(field, change.get("newValue"))

        if old_value == new_value:
            return no_update, no_update
        error = validate_grid_edit(field, new_value, lot_id)
        if error:
            return error, row.get("row_id") or lot_id

        normalized_value = normalize_grid_value(field, new_value)
        try:
            updated = queries.update_inventory_lot_field(int(lot_id), field, normalized_value)
        except Exception as exc:
            return f"Update failed: {exc}", row.get("row_id") or lot_id
        if not updated:
            return "No matching inventory lot was updated.", row.get("row_id") or lot_id
        return f"Saved {human_edit_label(field)} for lot {lot_id}.", f"edit-{lot_id}-{field}-{change.get('timestamp', '')}"

    @app.callback(
        Output("inventory-grid-output", "children", allow_duplicate=True),
        Output("inventory-refresh-token", "data", allow_duplicate=True),
        Output("inventory-delete-modal", "className", allow_duplicate=True),
        Input("inventory-delete-confirm-button", "n_clicks"),
        State("inventory-table", "selectedRows"),
        prevent_initial_call=True,
    )
    def delete_selected_lots(n_clicks, selected_rows):
        selected = selected_records(selected_rows)
        if not selected:
            return "Select one or more lots first.", no_update, "modal-backdrop hidden"

        deleted = 0
        blocked = []
        for row in selected:
            lot_id = int(row["inventory_lot_id"])
            try:
                deleted += queries.delete_inventory_lot(lot_id)
            except Exception:
                blocked.append(str(lot_id))
        if blocked:
            message = f"Deleted {deleted} lots. Could not delete lots with linked records: {', '.join(blocked)}."
        else:
            message = f"Deleted {deleted} selected lots."
        return message, f"delete-{deleted}-{'-'.join(blocked)}", "modal-backdrop hidden"

    @app.callback(
        Output("inventory-price-input", "value"),
        Input("inventory-commodity-filter", "value"),
    )
    def update_inventory_price_default(commodity):
        return default_market_price(commodity)

    @app.callback(
        Output("inventory-action-quantity-wrapper", "className"),
        Output("inventory-action-quantity", "disabled"),
        Output("inventory-action-quantity", "max"),
        Output("inventory-action-quantity", "value"),
        Output("inventory-action-quantity-hint", "children"),
        Input("inventory-action-type", "value"),
        Input("inventory-table", "selectedRows"),
    )
    def configure_action_quantity(action, selected_rows):
        if action not in {"reserve", "release"}:
            return "hidden", True, None, None, ""

        selected = selected_records(selected_rows)
        if not selected:
            label = "available" if action == "reserve" else "reserved"
            return (
                "action-quantity-block",
                False,
                None,
                no_update,
                f"Select inventory lots to validate against {label} quantity.",
            )

        quantity_field = "available_quantity" if action == "reserve" else "reserved_quantity"
        quantities = [float(row.get(quantity_field) or 0) for row in selected]
        max_quantity = min(quantities) if quantities else 0
        total_quantity = sum(quantities)
        action_label = "reserve" if action == "reserve" else "release"
        source_label = "available" if action == "reserve" else "reserved"
        hint = (
            f"Can {action_label} up to {format_number(max_quantity)} per selected lot "
            f"({format_number(total_quantity)} total {source_label})."
        )
        if max_quantity <= 0:
            return "action-quantity-block", True, max_quantity, None, hint
        return "action-quantity-block", False, max_quantity, None, hint

    @app.callback(
        Output("inventory-contract-wrapper", "className"),
        Output("inventory-contract-select", "options"),
        Output("inventory-contract-select", "value"),
        Output("inventory-contract-hint", "children"),
        Input("inventory-action-type", "value"),
        Input("inventory-table", "selectedRows"),
    )
    def configure_contract_select(action, selected_rows):
        if action != "contract":
            return "hidden", [], None, ""
        selected = selected_records(selected_rows)
        if not selected:
            return "action-contract-block", [], None, "Select inventory lots to see matching active contracts."

        lot_ids = [int(row["inventory_lot_id"]) for row in selected]
        contracts = queries.get_contract_options_for_lots(lot_ids)
        options = [
            {
                "label": (
                    f'{row["contract_code"]} - {row["buyer"]} '
                    f'({row["mine_site"]}, {row["commodity_symbol"]}, '
                    f'{format_number(row["remaining_quantity"])} {row["unit"]} remaining)'
                ),
                "value": row["contract_id"],
            }
            for row in contracts
        ]
        if not options:
            return "action-contract-block", [], None, "No matching active contracts for the selected lots."
        return "action-contract-block", options, options[0]["value"], f"{len(options)} matching contract option{'s' if len(options) != 1 else ''}."

    @app.callback(
        Output("inventory-selected-summary", "children"),
        Input("inventory-table", "selectedRows"),
        Input("inventory-price-input", "value"),
        Input("inventory-premium-input", "value"),
    )
    def update_selection_summary(selected_rows, price, premium):
        selected = selected_records(selected_rows)
        valuation = estimate_value(selected, price, premium)
        return kpi_grid(
            [
                ("Lots", len(selected)),
                ("Available", format_number(sum_float(selected, "available_quantity"))),
                ("Reserved", format_number(sum_float(selected, "reserved_quantity"))),
                ("Est. value", format_money(valuation)),
            ]
        )

    @app.callback(
        Output("inventory-lot-details", "children"),
        Input("inventory-table", "rowData"),
        Input("inventory-table", "cellClicked"),
    )
    def update_lot_details(rows, cell_clicked):
        if not rows:
            return html.Div("No lots")
        row = clicked_record(rows, cell_clicked)
        return html.Div(
            className="detail-grid",
            children=[
                detail_item("Batch", row["batch_code"]),
                detail_item("Mine site", row["mine_site"]),
                detail_item("Commodity", row["commodity_symbol"]),
                detail_item("Storage", row["storage_location"]),
                detail_item("Assay grade", row["assay_grade"]),
                detail_item("Moisture", f'{row["moisture_pct"]}%'),
                detail_item("Impurity", f'{row["impurity_pct"]}%'),
                detail_item("Tradability", row["tradability_score"]),
            ],
        )

    @app.callback(
        Output("inventory-action-output", "children"),
        Output("inventory-refresh-token", "data", allow_duplicate=True),
        Input("inventory-action-button", "n_clicks"),
        State("inventory-action-type", "value"),
        State("inventory-table", "selectedRows"),
        State("inventory-price-input", "value"),
        State("inventory-premium-input", "value"),
        State("inventory-action-quantity", "value"),
        State("inventory-contract-select", "value"),
        prevent_initial_call=True,
    )
    def run_inventory_action(n_clicks, action, selected_rows, price, premium, action_quantity, contract_id):
        selected = selected_records(selected_rows)
        if not selected:
            return "Select one or more lots first.", no_update
        if action in {"reserve", "release"}:
            try:
                quantity = float(action_quantity or 0)
            except (TypeError, ValueError):
                return "Enter a valid action quantity.", no_update
            if quantity <= 0:
                return "Enter a positive action quantity.", no_update
        else:
            quantity = None
        selected_contract_id = None
        if action == "contract":
            if not contract_id:
                return "Select a matching contract first.", no_update
            selected_contract_id = int(contract_id)
        lot_ids = [int(row["inventory_lot_id"]) for row in selected]
        try:
            result = queries.apply_inventory_action(
                str(action),
                lot_ids,
                float(price or 0),
                float(premium or 0),
                quantity,
                selected_contract_id,
            )
        except Exception as exc:
            return f"Action failed: {exc}", no_update
        labels = {
            "reserve": "Reserved inventory",
            "release": "Released reserved stock",
            "shipment": "Created shipment",
            "offer": "Created offer",
            "contract": "Attached to contract",
        }
        changed = int(result["changed"])
        references = ", ".join(str(reference) for reference in result["references"][:4])
        skipped = result["skipped"]
        message = f"{labels[action]} for {changed} lot{'s' if changed != 1 else ''}."
        if references:
            message = f"{message} References: {references}."
        if skipped:
            message = f"{message} Skipped: {'; '.join(str(item) for item in skipped[:3])}."
        return message, f"action-{action}-{changed}-{'-'.join(map(str, lot_ids))}"


def enrich_inventory(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    price_map = queries.get_latest_market_price_map()
    enriched = []
    for row in rows:
        item = dict(row)
        item["row_id"] = str(item["inventory_lot_id"])
        item["tradability_score"] = quality_score(item)
        price = price_map.get(str(item["commodity_symbol"]), {})
        item["benchmark_price"] = price.get("price", 0)
        item["benchmark_symbol"] = price.get("benchmark_symbol", "")
        enriched.append(item)
    return enriched


def create_inventory_modal() -> html.Div:
    batch_options = [
        {
            "label": (
                f'{row["batch_code"]} - {row["mine_site"]} '
                f'({row["commodity_symbol"]}, {row["production_date"]})'
            ),
            "value": row["id"],
        }
        for row in queries.get_inventory_batch_options()
    ]
    return html.Div(
        id="inventory-create-modal",
        className="modal-backdrop hidden",
        children=[
            html.Div(
                className="modal-dialog",
                children=[
                    html.Div(
                        className="modal-header",
                        children=[
                            html.H2("Create Inventory Lot"),
                            html.Button("Close", id="inventory-create-cancel", className="secondary-button"),
                        ],
                    ),
                    html.Div(
                        className="form-grid",
                        children=[
                            html.Div(
                                className="form-field form-field-wide",
                                children=[
                                    html.Label("Production batch"),
                                    dcc.Dropdown(
                                        id="inventory-create-batch",
                                        options=batch_options,
                                        placeholder="Select a production batch",
                                    ),
                                ],
                            ),
                            form_input("inventory-create-location", "Storage location", "text"),
                            form_input("inventory-create-available", "Available quantity", "number", min_value=0, step=0.01),
                            form_input("inventory-create-reserved", "Reserved quantity", "number", value=0, min_value=0, step=0.01),
                            form_input("inventory-create-unit", "Unit", "text"),
                            html.Div(
                                className="form-field",
                                children=[
                                    html.Label("Status"),
                                    dcc.Dropdown(
                                        id="inventory-create-status",
                                        value="in_stock",
                                        clearable=False,
                                        options=[
                                            {"label": status.replace("_", " ").title(), "value": status}
                                            for status in sorted(INVENTORY_STATUSES)
                                        ],
                                    ),
                                ],
                            ),
                        ],
                    ),
                    html.Div(id="inventory-create-feedback", className="form-feedback"),
                    html.Div(
                        className="modal-actions",
                        children=[
                            html.Button("Save Lot", id="inventory-save-button", className="primary-button"),
                        ],
                    ),
                ],
            )
        ],
    )


def delete_inventory_modal() -> html.Div:
    return html.Div(
        id="inventory-delete-modal",
        className="modal-backdrop hidden",
        children=[
            html.Div(
                className="modal-dialog confirm-dialog",
                children=[
                    html.Div(
                        className="modal-header",
                        children=[
                            html.H2("Delete Inventory Lots"),
                            html.Button("Cancel", id="inventory-delete-cancel", className="secondary-button"),
                        ],
                    ),
                    html.Div(id="inventory-delete-message", className="confirm-message"),
                    html.Div(
                        className="modal-actions",
                        children=[
                            html.Button(
                                "Delete",
                                id="inventory-delete-confirm-button",
                                className="danger-button",
                            ),
                        ],
                    ),
                ],
            )
        ],
    )


def form_input(
    component_id: str,
    label: str,
    input_type: str,
    value: object | None = None,
    min_value: float | int | None = None,
    step: float | int | None = None,
) -> html.Div:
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


def validate_inventory_lot(
    batch_id,
    location,
    available_quantity,
    reserved_quantity,
    unit,
    status,
) -> list[str]:
    errors = []
    if not batch_id:
        errors.append("Select a production batch.")
    elif not queries.get_production_batch(int(batch_id)):
        errors.append("Selected production batch no longer exists.")
    if not str(location or "").strip():
        errors.append("Enter a storage location.")
    if not str(unit or "").strip():
        errors.append("Enter a unit.")
    if status not in INVENTORY_STATUSES:
        errors.append("Choose a valid status.")
    for label, value in {
        "Available quantity": available_quantity,
        "Reserved quantity": reserved_quantity,
    }.items():
        try:
            numeric_value = float(value or 0)
        except (TypeError, ValueError):
            errors.append(f"{label} must be a number.")
            continue
        if numeric_value < 0:
            errors.append(f"{label} cannot be negative.")
    return errors


def validate_grid_edit(field: str, value: object, lot_id: object) -> str | None:
    if field not in EDITABLE_INVENTORY_FIELDS:
        return f"{human_edit_label(field)} is read-only."
    if not lot_id:
        return "Inventory lot id is missing."
    if field in {"storage_location", "unit"} and not str(value or "").strip():
        return f"{human_edit_label(field)} cannot be blank."
    if field == "available_quantity":
        try:
            numeric_value = float(value or 0)
        except (TypeError, ValueError):
            return f"{human_edit_label(field)} must be a number."
        if numeric_value < 0:
            return f"{human_edit_label(field)} cannot be negative."
    if field == "status" and value not in INVENTORY_STATUSES:
        return "Choose a valid inventory status."
    return None


def normalize_grid_value(field: str, value: object) -> object:
    if field == "available_quantity":
        return float(value or 0)
    return str(value or "").strip()


def human_edit_label(field: str) -> str:
    return field.replace("_", " ").title()


def delete_confirmation_text(selected: list[dict[str, object]]) -> str:
    count = len(selected)
    labels = [str(row.get("batch_code") or row.get("inventory_lot_id")) for row in selected[:3]]
    suffix = "" if count <= 3 else f", +{count - 3} more"
    return f"Delete {count} selected inventory lot{'s' if count != 1 else ''}: {', '.join(labels)}{suffix}?"


def first_market_price(rows: list[dict[str, object]]) -> float:
    for row in rows:
        price = float(row.get("benchmark_price") or 0)
        if price:
            return price
    return 0


def default_market_price(commodity: str | None) -> float:
    if not commodity or commodity == "All":
        return first_market_price(enrich_inventory(queries.get_inventory_overview()))
    return queries.get_default_market_price(commodity)


def quality_score(row: dict[str, object]) -> int:
    grade = float(row.get("assay_grade") or row.get("batch_grade") or 0)
    moisture = float(row.get("moisture_pct") or 0)
    impurity = float(row.get("impurity_pct") or 0)
    status = str(row.get("status") or "")

    grade_score = min(45, grade * 0.7)
    moisture_penalty = moisture * 1.8
    impurity_penalty = impurity * 2.2
    status_bonus = 12 if status == "in_stock" else 6 if status in {"reserved", "planned_shipping"} else 2
    return max(0, min(100, round(48 + grade_score - moisture_penalty - impurity_penalty + status_bonus)))


def selected_records(selected_rows: list[dict[str, object]] | None) -> list[dict[str, object]]:
    return selected_rows or []


def clicked_record(rows: list[dict[str, object]], cell_clicked: dict[str, object] | None) -> dict[str, object]:
    if not cell_clicked:
        return rows[0]

    row_id = str(cell_clicked.get("rowId", ""))
    if row_id:
        for row in rows:
            candidate_id = str(row.get("inventory_lot_id") or row.get("batch_code") or "")
            if candidate_id == row_id:
                return row

    row_index = int(cell_clicked.get("rowIndex") or 0)
    if row_index >= len(rows):
        row_index = 0
    return rows[row_index]


def estimate_value(rows: list[dict[str, object]], price: float | None, premium: float | None) -> float:
    base_price = float(price or 0) + float(premium or 0)
    return sum(float(row.get("available_quantity") or 0) * base_price for row in rows)


def sum_float(rows: list[dict[str, object]], key: str) -> float:
    return sum(float(row.get(key) or 0) for row in rows)


def detail_item(label: str, value: object) -> html.Div:
    return html.Div(
        className="detail-item",
        children=[html.Span(label), html.Strong(value)],
    )
