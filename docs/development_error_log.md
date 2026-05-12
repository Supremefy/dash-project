# Development Error Log

This file records notable errors and fixes from early development so future
sessions can understand what happened without rediscovering the same issues.

## Python Is Not On PATH

Symptom:
- `python` and `sqlite3` commands were not available from PowerShell.

Cause:
- Python was installed at `C:\Users\iore0\AppData\Local\Python\bin\python.exe`,
  but not on PATH.

Fix:
- Use the full Python executable path:

```powershell
& 'C:\Users\iore0\AppData\Local\Python\bin\python.exe' scripts\seed_db.py
```

## Folder Rename Failed

Symptom:
- Renaming `C:\Users\iore0\Documents\New project` failed because the folder was
  in use.

Cause:
- The Codex session and shell were running from inside that folder.

Fix:
- Continue development in the existing folder.
- Rename later after closing tools that are using the folder.

## Dash Debug Mode Fails On Python 3.14

Symptom:
- Running Dash with `debug=True` failed with:

```text
AttributeError: module 'pkgutil' has no attribute 'find_loader'
```

Cause:
- Dash 3.0.4 debug tooling touches `pkgutil.find_loader`, which is unavailable
  in Python 3.14.

Fix:
- Run Dash with `debug=False` in `app.py`.

## Plotly Express Required NumPy

Symptom:
- Importing `plotly.express` failed with:

```text
ImportError: Plotly Express requires numpy to be installed.
```

Cause:
- `plotly.express` depends on NumPy for the code path used.

Fix:
- Switched chart code to `plotly.graph_objects`.
- This avoided adding NumPy just for simple dashboard charts.

## Dash DataTable Null Prop Error

Symptom:
- Browser console showed:

```text
TypeError: Cannot read properties of null (reading 'forEach')
```

Cause:
- The shared DataTable helper passed optional selection props as `None` for
  tables that did not use row selection.

Fix:
- Avoid passing optional selection props unless row selection is enabled.
- Later, the app migrated from Dash DataTable to Dash AG Grid.

## Dash AG Grid Row ID Error

Symptom:
- Browser console showed:

```text
TypeError: Cannot read properties of undefined (reading 'id')
```
- A grid could report the correct row count, such as `Showing 8 of 8 shipments`,
  while visually rendering only one row after filtering or refreshing.

Cause:
- AG Grid needed stable row IDs.
- Some callback-updated rows did not include an internal row identifier.
- `data_table(...)` normalizes initial rows, but callback outputs bypass that
  helper unless they explicitly call `with_row_ids(...)`.

Fix:
- Added `with_row_ids()` in `src/pages/common.py`.
- Set AG Grid `getRowId` to use `params.data.row_id`.
- Ensured callback-updated grid rows are normalized with `with_row_ids(...)`.
- For pages with callbacks, define one shared columns constant and use it in both
  the initial `data_table(...)` call and the callback return, for example:
  `with_row_ids(rows, SHIPMENT_COLUMNS)`.
- For batch selection/delete, keep the database primary key in the row payload
  such as `shipment_id` or `inventory_lot_id`, because hidden IDs may still be
  needed by callbacks.

## Margin Comparison Filter Looked Broken

Symptom:
- The Costs page Margin Comparison AG Grid filter appeared not to work.
- The grid could show a stale `No Rows To Show` overlay even after rows loaded.

Cause:
- The grid was initially rendered with empty `rowData`, then populated by a
  callback after page load.
- This made AG Grid state and overlays feel unreliable.

Fix:
- Initialize Costs page grids with real data on first render:
  - `costs-drilldown-table`
  - `costs-margin-comparison-table`
  - `costs-variance-table`
- Keep callback-updated rows normalized with stable `__row_id` values.
- Current grid code uses `row_id`; older notes that mention `__row_id` refer to
  the same idea from before the naming was cleaned up.

Verification:
- Filtering Margin Comparison by `Pilbara` showed one row.
- `Bowen Basin Coal South` was hidden after the filter.
- Browser console had no new errors.

## Price Defaults Were Hardcoded

Symptom:
- Inventory and Costs pages had duplicated Python dictionaries for commodity
  prices.

Cause:
- Early UI development used local constants for fast prototyping.

Fix:
- Added `market_prices` table in `migrations/002_create_market_prices.py`.
- Seeded benchmark prices in `scripts/seed_db.py`.
- Added market price query helpers in `src/queries.py`.
- Inventory and Costs now read price defaults from SQLite.

## Generated `__pycache__` Folders

Symptom:
- `py_compile` and import checks generated `__pycache__` directories.

Fix:
- Clean generated cache folders after verification.
- These should not be committed.
