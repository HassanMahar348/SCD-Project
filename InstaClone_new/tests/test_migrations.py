from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory

from app import create_app
from config import TestConfig


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS_DIR = PROJECT_ROOT / "migrations"


def test_migrate_is_registered_with_test_app():
    app = create_app(TestConfig)

    assert "migrate" in app.extensions


def test_initial_migration_is_single_head():
    config = Config(str(MIGRATIONS_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(MIGRATIONS_DIR))

    script = ScriptDirectory.from_config(config)

    assert script.get_heads() == ["3f9659ab1444"]


def test_initial_migration_is_non_destructive_and_complete():
    migration = MIGRATIONS_DIR / "versions" / "3f9659ab1444_initial_schema.py"
    source = migration.read_text(encoding="utf-8")

    assert source.count("op.create_table(") == 14
    assert "op.drop_" not in source
    assert "DROP TABLE" not in source.upper()
    assert "DROP COLUMN" not in source.upper()
