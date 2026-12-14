"""Check enum additions in an isolated schema, without touching shared types."""
import importlib.util
import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, text


def test_fit_consent_enum_upgrade_is_idempotent():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL not set")
    engine = create_engine(url)
    schema = "fit_test_" + uuid4().hex
    try:
        with engine.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
            connection.execute(text(f'SET LOCAL search_path TO "{schema}"'))
            connection.execute(text("CREATE TYPE consentpurpose AS ENUM ('portfolio_tracking_analytics')"))
            connection.execute(text("CREATE TYPE consentdocumenttype AS ENUM ('privacy_policy')"))
            spec = importlib.util.spec_from_file_location("fit_migration", Path(__file__).parents[2] / "alembic/versions/0077_x1_fit_consent.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            module.op = Operations(MigrationContext.configure(connection))
            module.upgrade()
            module.upgrade()
            module.downgrade()
            labels = connection.execute(text("SELECT t.typname, e.enumlabel FROM pg_enum e JOIN pg_type t ON t.oid=e.enumtypid JOIN pg_namespace n ON n.oid=t.typnamespace WHERE n.nspname=:schema"), {"schema": schema}).all()
            assert ("consentpurpose", "explore_portfolio_fit") in labels
            assert ("consentdocumenttype", "explore_portfolio_fit") in labels
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
    finally:
        engine.dispose()
