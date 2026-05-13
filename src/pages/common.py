from __future__ import annotations

from dash import dcc, html
import dash_ag_grid as dag
import plotly.graph_objects as go


def page_header(title: str, subtitle: str) -> html.Section:
    return html.Section(
        className="page-header",
        children=[
            html.H1(title),
            html.P(subtitle),
        ],
    )


def kpi_grid(items: list[tuple[str, object]]) -> html.Section:
    return html.Section(
        className="kpi-grid",
        children=[
            html.Div(
                className="kpi-card",
                children=[
                    html.Div(label, className="kpi-label"),
                    html.Div(value, className="kpi-value"),
                ],
            )
            for label, value in items
        ],
    )


def panel(title: str, child, class_name: str = "", actions=None) -> html.Section:
    classes = "panel"
    if class_name:
        classes = f"{classes} {class_name}"
    header_children = [html.Div(title, className="panel-title")]
    if actions is not None:
        header_children.append(html.Div(actions, className="panel-actions"))
    return html.Section(
        className=classes,
        children=[
            html.Div(header_children, className="panel-header"),
            child,
        ],
    )


def dropdown(component_id: str, label: str, values: list[str], value: str = "All") -> html.Div:
    return html.Div(
        className="control-field",
        children=[
            html.Label(label),
            dcc.Dropdown(
                id=component_id,
                value=value,
                clearable=False,
                options=[{"label": "All", "value": "All"}]
                + [{"label": item, "value": item} for item in values],
            ),
        ],
    )


def number_input(
    component_id: str,
    label: str,
    value: float | int | None = None,
    min_value: float | int | None = None,
    max_value: float | int | None = None,
    step: float | int | None = None,
    disabled: bool = False,
) -> html.Div:
    return html.Div(
        className="control-field",
        children=[
            html.Label(label),
            dcc.Input(
                id=component_id,
                className="text-input",
                type="number",
                value=value,
                min=min_value,
                max=max_value,
                step=step,
                disabled=disabled,
            ),
        ],
    )


def text_input(component_id: str, label: str, placeholder: str) -> html.Div:
    return html.Div(
        className="control-field control-field-wide",
        children=[
            html.Label(label),
            dcc.Input(
                id=component_id,
                className="text-input",
                placeholder=placeholder,
                type="text",
            ),
        ],
    )


def data_table(
    component_id: str,
    rows: list[dict[str, object]],
    columns: list[str],
    page_size: int = 10,
    row_selectable: str | None = None,
    selected_rows_as_ids: bool = False,
    editable_columns: set[str] | None = None,
    select_options: dict[str, list[str]] | None = None,
) -> dag.AgGrid:
    row_data = with_row_ids(rows, columns)
    editable_columns = editable_columns or set()
    select_options = select_options or {}
    column_defs = []
    for index, column in enumerate(columns):
        column_def = {
            "field": column,
            "headerName": humanize(column),
            "filter": column_filter(column),
            "minWidth": column_width(column),
            "wrapText": True,
            "autoHeight": True,
        }
        if column in editable_columns:
            column_def["editable"] = True
            column_def["cellClass"] = "editable-cell"
            if column in select_options:
                column_def["cellEditor"] = "agSelectCellEditor"
                column_def["cellEditorParams"] = {"values": select_options[column]}
        if index == 0:
            column_def["pinned"] = "left"
            column_def["lockPinned"] = True
        if column in {
            "available_quantity",
            "reserved_quantity",
            "total_quantity",
            "shipped_quantity",
            "remaining_quantity",
            "allocated_quantity",
            "amount",
            "total_operating_cost",
            "row_count",
            "production",
            "market_price",
            "estimated_revenue",
            "royalty_total",
            "operating_cost",
            "freight_total",
            "gross_margin",
        }:
            column_def["type"] = "rightAligned"
            column_def["valueFormatter"] = {"function": "d3.format(',.0f')(params.value)"}
        if column in {"assay_grade", "moisture_pct", "impurity_pct", "premium_discount", "variance_pct"}:
            column_def["type"] = "rightAligned"
            column_def["valueFormatter"] = {"function": "params.value == null ? '' : d3.format(',.2f')(params.value)"}
        column_defs.append(column_def)

    dash_grid_options = {
        "pagination": True,
        "paginationPageSize": page_size,
        "paginationPageSizeSelector": [8, 10, 20, 50],
        "animateRows": True,
        "suppressDragLeaveHidesColumns": True,
        "enableCellTextSelection": True,
        "ensureDomOrder": True,
    }
    if row_selectable:
        dash_grid_options["rowSelection"] = {
            "mode": "multiRow" if row_selectable == "multi" else "singleRow",
            "checkboxes": True,
            "headerCheckbox": row_selectable == "multi",
            "selectAll": "filtered",
            "enableClickSelection": True,
        }
    if editable_columns:
        dash_grid_options["stopEditingWhenCellsLoseFocus"] = True

    props = {
        "id": component_id,
        "className": "ag-theme-quartz ag-grid",
        "rowData": row_data,
        "columnDefs": column_defs,
        "defaultColDef": {
            "sortable": True,
            "filter": True,
            "resizable": True,
            "floatingFilter": True,
        },
        "dashGridOptions": dash_grid_options,
        "columnSize": "responsiveSizeToFit",
        "getRowId": "params.data.row_id",
        "getRowStyle": {
            "styleConditions": [
                {
                    "condition": "params.data.tradability_score >= 85",
                    "style": {"backgroundColor": "#e8f7f2"},
                },
                {
                    "condition": "params.data.moisture_pct >= 9",
                    "style": {"backgroundColor": "#fff6e5"},
                },
                {
                    "condition": "params.data.impurity_pct >= 8",
                    "style": {"backgroundColor": "#fff0ed"},
                },
            ],
            "defaultStyle": {},
        },
        "style": {"height": grid_height(page_size), "width": "100%"},
    }
    if row_selectable:
        props["selectedRows"] = {"ids": []} if selected_rows_as_ids else []

    return dag.AgGrid(**props)


def with_row_ids(rows: list[dict[str, object]], columns: list[str]) -> list[dict[str, object]]:
    result = []
    for index, row in enumerate(rows):
        item = dict(row)
        item["row_id"] = str(
            item.get("inventory_lot_id")
            or item.get("production_batch_id")
            or item.get("contract_id")
            or item.get("allocation_id")
            or item.get("shipment_id")
            or item.get("contract_code")
            or item.get("tracking_reference")
            or item.get("batch_code")
            or item.get("table_name")
            or "|".join(str(item.get(column, "")) for column in columns[:3])
            or index
        )
        result.append(item)
    return result


def column_filter(column: str) -> str:
    if column.endswith("_date") or column in {"created_at", "updated_at", "shipment_date"}:
        return "agDateColumnFilter"
    if column in {
        "available_quantity",
        "reserved_quantity",
        "total_quantity",
        "shipped_quantity",
        "remaining_quantity",
        "allocated_quantity",
        "assay_grade",
        "moisture_pct",
        "impurity_pct",
        "premium_discount",
        "row_count",
        "amount",
        "total_operating_cost",
        "production",
        "market_price",
        "estimated_revenue",
        "royalty_total",
        "operating_cost",
        "freight_total",
        "gross_margin",
        "variance_pct",
        "margin_pct",
    }:
        return "agNumberColumnFilter"
    return "agTextColumnFilter"


def column_width(column: str) -> int:
    if column in {"batch_code", "tracking_reference", "storage_location", "benchmark_symbol"}:
        return 180
    if column in {"mine_site", "buyer", "contract_code"}:
        return 170
    if column in {"notes"}:
        return 240
    return 130


def grid_height(page_size: int) -> str:
    return f"{min(680, max(360, 112 + page_size * 46))}px"


def filter_rows(
    rows: list[dict[str, object]],
    site: str | None = "All",
    commodity: str | None = "All",
    status: str | None = "All",
) -> list[dict[str, object]]:
    if site and site != "All":
        rows = [row for row in rows if row.get("mine_site") == site]
    if commodity and commodity != "All":
        rows = [row for row in rows if row.get("commodity_symbol") == commodity]
    if status and status != "All":
        rows = [row for row in rows if row.get("status") == status]
    return rows


def option_values(rows: list[dict[str, object]], key: str) -> list[str]:
    return sorted({str(row[key]) for row in rows if row.get(key) not in (None, "")})


def production_chart(rows: list[dict[str, object]]):
    if not rows:
        return empty_figure("No production data")
    figure = go.Figure()
    for commodity in option_values(rows, "commodity_symbol"):
        commodity_rows = [row for row in rows if row["commodity_symbol"] == commodity]
        figure.add_bar(
            x=[row["mine_site"] for row in commodity_rows],
            y=[row["produced_quantity"] for row in commodity_rows],
            name=commodity,
            text=[commodity for _ in commodity_rows],
        )
    return style_figure(figure, y_title="Produced quantity")


def shipment_status_chart(rows: list[dict[str, object]]):
    if not rows:
        return empty_figure("No shipment data")
    summary = {}
    for row in rows:
        summary[row["status"]] = summary.get(row["status"], 0) + 1
    figure = go.Figure(
        data=[
            go.Bar(
                x=list(summary.keys()),
                y=list(summary.values()),
                text=list(summary.values()),
                marker_color=["#0f766e", "#b44d12", "#d6a62d", "#5f6f52"][: len(summary)],
            )
        ]
    )
    return style_figure(figure, y_title="Shipments")


def cost_chart(rows: list[dict[str, object]]):
    if not rows:
        return empty_figure("No cost data")
    figure = go.Figure()
    for commodity in option_values(rows, "commodity_symbol"):
        commodity_rows = [row for row in rows if row["commodity_symbol"] == commodity]
        figure.add_bar(
            x=[row["mine_site"] for row in commodity_rows],
            y=[row["total_operating_cost"] for row in commodity_rows],
            name=commodity,
        )
    return style_figure(figure, y_title="Operating cost")


def esg_chart(rows: list[dict[str, object]]):
    if not rows:
        return empty_figure("No ESG data")
    figure = go.Figure()
    for country in option_values(rows, "country"):
        country_rows = [row for row in rows if row["country"] == country]
        figure.add_bar(
            x=[row["mine_site"] for row in country_rows],
            y=[row["co2_emissions"] for row in country_rows],
            name=country,
        )
    return style_figure(figure, y_title="CO2 emissions")


def horizontal_bar(rows: list[dict[str, object]], x_key: str, y_key: str, name: str):
    if not rows:
        return empty_figure("No data")
    figure = go.Figure(
        data=[go.Bar(x=[row[x_key] for row in rows], y=[row[y_key] for row in rows], orientation="h", name=name)]
    )
    return style_figure(figure, y_title="")


def style_figure(figure, y_title: str):
    figure.update_layout(
        margin={"l": 32, "r": 18, "t": 12, "b": 72},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Inter, Segoe UI, Arial, sans-serif", "color": "#24343a"},
        legend_title_text="",
        xaxis_title="",
        yaxis_title=y_title,
        colorway=["#0f766e", "#b44d12", "#d6a62d", "#2563eb", "#7c3aed", "#0891b2"],
    )
    figure.update_xaxes(tickangle=-20, gridcolor="#edf1f2")
    figure.update_yaxes(gridcolor="#edf1f2")
    return figure


def empty_figure(message: str):
    figure = go.Figure()
    figure.update_layout(
        annotations=[
            {
                "text": message,
                "xref": "paper",
                "yref": "paper",
                "x": 0.5,
                "y": 0.5,
                "showarrow": False,
            }
        ],
        xaxis={"visible": False},
        yaxis={"visible": False},
        margin={"l": 20, "r": 20, "t": 20, "b": 20},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return figure


def format_number(value: object) -> str:
    try:
        return f"{float(value):,.0f}"
    except (TypeError, ValueError):
        return "0"


def format_money(value: object, currency: str = "USD") -> str:
    try:
        return f"{currency} {float(value):,.0f}"
    except (TypeError, ValueError):
        return f"{currency} 0"


def humanize(value: str) -> str:
    return value.replace("_", " ").title()
