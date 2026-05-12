from dash import html

from src.db import DB_PATH, fetch_all
from src.pages.common import data_table, kpi_grid, page_header, panel


def layout() -> html.Div:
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

    return html.Div(
        children=[
            page_header("Admin / Data Tools", "Database state and development checks"),
            kpi_grid([("Database", DB_PATH.name), ("Tables", len(rows)), ("Total rows", sum(row["row_count"] for row in rows))]),
            panel("Table Counts", data_table("admin-table", rows, ["table_name", "row_count"])),
        ]
    )


def register_callbacks(app) -> None:
    return None
