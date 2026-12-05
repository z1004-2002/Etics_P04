"""Fixture partagée des tests PostgreSQL : un schéma temporaire par test."""

import uuid
from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, text

from etics.infrastructure.config import Settings
from etics.infrastructure.persistence.database import create_db_engine, init_schema

DATABASE_URL = Settings().database_url


@pytest.fixture
def engine() -> Iterator[Engine]:
    if not DATABASE_URL:
        pytest.skip("DATABASE_URL absent")
    schema = f"etics_test_{uuid.uuid4().hex[:8]}"
    admin = create_db_engine(DATABASE_URL)
    with admin.begin() as connection:
        connection.execute(text(f"CREATE SCHEMA {schema}"))
    scoped = create_db_engine(DATABASE_URL, schema=schema)
    init_schema(scoped)
    yield scoped
    scoped.dispose()
    with admin.begin() as connection:
        connection.execute(text(f"DROP SCHEMA {schema} CASCADE"))
    admin.dispose()
