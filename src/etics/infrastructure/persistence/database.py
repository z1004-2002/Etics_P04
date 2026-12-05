"""Connexion PostgreSQL et initialisation du schéma."""

import logging
from pathlib import Path

from sqlalchemy import Engine, create_engine, text

from etics.infrastructure.config import Settings
from etics.logging_config import configure_logging

logger = logging.getLogger(__name__)

SCHEMA_FILE = Path(__file__).resolve().parents[4] / "sql" / "schema_bd.sql"


def create_db_engine(database_url: str, schema: str | None = None) -> Engine:
    """Moteur SQLAlchemy (pilote psycopg 3) ; `schema` fixe le search_path (tests isolés)."""
    url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    options = f"-csearch_path={schema}" if schema else ""
    return create_engine(url, connect_args={"options": options} if options else {})


def init_schema(engine: Engine, schema_file: Path = SCHEMA_FILE) -> None:
    """Applique `schema_bd.sql` (idempotent, ne supprime aucune donnée)."""
    with engine.begin() as connection:
        connection.exec_driver_sql(schema_file.read_text(encoding="utf-8"))
    logger.info("Schéma appliqué depuis %s", schema_file)


def main() -> None:
    settings = Settings()
    configure_logging(settings.log_level)
    if not settings.database_url:
        raise SystemExit("DATABASE_URL n'est pas défini (voir .env.example).")
    engine = create_db_engine(settings.database_url)
    init_schema(engine)
    with engine.connect() as connection:
        tables = connection.execute(
            text(
                "SELECT count(*) FROM information_schema.tables "
                "WHERE table_schema = current_schema() AND table_type = 'BASE TABLE'"
            )
        ).scalar_one()
    logger.info("Base prête : %s tables.", tables)


if __name__ == "__main__":
    main()
