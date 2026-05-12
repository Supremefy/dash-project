import runpy
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = ROOT / "migrations"


def main() -> None:
    migration_files = sorted(MIGRATIONS_DIR.glob("*.py"))

    if not migration_files:
        print("No database migrations found.")
        return

    for migration_file in migration_files:
        print(f"Running migration: {migration_file.name}")
        runpy.run_path(str(migration_file), run_name="__main__")

    print("Database initialization complete.")


if __name__ == "__main__":
    main()
