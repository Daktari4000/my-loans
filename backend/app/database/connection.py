"""PostgreSQL transaction boundary for lending workflows."""

from contextlib import contextmanager

from app.config import get_settings
from app.database.repositories import LendingStore


@contextmanager
def lending_transaction(dsn=None):
    """Open one transaction. Exceptions roll back all changes in the workflow."""
    import psycopg
    connection_url = dsn or get_settings().database_url
    if not connection_url:
        raise ValueError("DATABASE_URL is required for lending transactions")
    with psycopg.connect(connection_url) as connection:
        yield LendingStore(connection)
