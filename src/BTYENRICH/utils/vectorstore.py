from langchain_postgres import PGVectorStore, PGEngine
from sqlalchemy.exc import ProgrammingError
import asyncpg
import psycopg2
from psycopg2 import sql
from decimal import Decimal

from src.BTYENRICH.utils.config import config
from src.BTYENRICH.utils.logger import get_logger

logger = get_logger(__name__)


class DB_VectorStore:
    """
    Clase para manejar la conexión a una base de datos PostgreSQL.
    Utiliza las credenciales almacenadas en variables de entorno.
    """

    def __init__(self):
        self.db_host = config.get("db", {}).get("PGHOST")
        self.db_port = config.get("db", {}).get("PGPORT")
        self.db_name = config.get("db", {}).get("PGDATABASE")
        self.db_user = config.get("db", {}).get("PGUSER")
        self.db_password = config.get("db", {}).get("PGPASSWORD")
        self.db_schema = config.get("db", {}).get("PGSCHEMA")

    def _infer_pg_type(self, value) -> str:
        """Inferencia simple de tipo PostgreSQL basada en el valor de ejemplo."""
        if isinstance(value, bool):
            return "boolean"
        if isinstance(value, int) and not isinstance(value, bool):
            return "integer"
        if isinstance(value, (float, Decimal)):
            return "numeric"
        return "text"

    def ensure_metadata_columns(
        self,
        table_name: str,
        metadata_example: dict,
        type_overrides: dict | None = None,
    ) -> list[str]:
        """
        Garantiza que existan las columnas listadas en `metadata_example.keys()`.
        - Si una columna no existe, la crea con un tipo inferido (o forzado vía `type_overrides`).
        - Devuelve la lista final de columnas comprobadas/creadas.
        """
        type_overrides = type_overrides or {}

        dsn = (
            f"host={self.db_host} port={self.db_port} dbname={self.db_name} "
            f"user={self.db_user} password={self.db_password} "
            f"options='-csearch_path={self.db_schema}'"
        )

        with psycopg2.connect(dsn) as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = %s AND table_name = %s
                """,
                (self.db_schema, table_name),
            )
            existing = {r[0] for r in cur.fetchall()}

            to_check = list(metadata_example.keys())
            created = []

            for col in to_check:
                if col in existing:
                    continue
                pg_type = type_overrides.get(
                    col, self._infer_pg_type(metadata_example[col])
                )
                stmt = sql.SQL(
                    "ALTER TABLE {}.{} ADD COLUMN IF NOT EXISTS {} {}"
                ).format(
                    sql.Identifier(self.db_schema),
                    sql.Identifier(table_name),
                    sql.Identifier(col),
                    sql.SQL(pg_type),
                )
                cur.execute(stmt)
                created.append(f"{col} {pg_type}")

        if created:
            logger.info(
                f"Columnas añadidas en {self.db_schema}.{table_name}: {created}"
            )
        else:
            logger.debug(f"Sin cambios en columnas de {self.db_schema}.{table_name}")

        return to_check

    def create_vectorstore(self, emb_dim, emb_model, sistema, subsistema, metadata):
        CONNECTION_STRING = (
            f"postgresql+asyncpg://{self.db_user}:{self.db_password}@{self.db_host}"
            f":{self.db_port}/{self.db_name}"
        )
        TABLE_NAME = f"{sistema}_{subsistema}_langchain_chunks"

        pg_engine = PGEngine.from_connection_string(url=CONNECTION_STRING)
        try:
            pg_engine.init_vectorstore_table(
                table_name=TABLE_NAME,
                vector_size=emb_dim,
                schema_name=self.db_schema,
            )
        except ProgrammingError as e:
            orig = getattr(e, "orig", None)
            if isinstance(orig, asyncpg.exceptions.DuplicateTableError):
                pass
            elif getattr(orig, "sqlstate", "") == "42P07":
                pass
            else:
                raise
        except Exception:
            raise

        self.ensure_metadata_columns(
            table_name=TABLE_NAME,
            metadata_example=metadata,
            type_overrides=None,
        )

        vectorstore = PGVectorStore.create_sync(
            engine=pg_engine,
            table_name=TABLE_NAME,
            schema_name=self.db_schema,
            embedding_service=emb_model,
            metadata_columns=list(metadata.keys()),
        )

        return vectorstore
