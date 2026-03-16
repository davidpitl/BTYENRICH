import psycopg2
from psycopg2 import sql, OperationalError

import src.BTYENRICH.utils.querys as querys
from src.BTYENRICH.utils.config import config
from src.BTYENRICH.utils.logger import get_logger

logger = get_logger(__name__)


class DB_PostgreSQL:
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

    def _crear_conexion(self):
        """
        Crea y devuelve una conexión a la base de datos PostgreSQL
        leyendo las credenciales desde variables de entorno.
        """
        try:
            self.conexion = psycopg2.connect(
                host=self.db_host,
                port=self.db_port,
                dbname=self.db_name,
                user=self.db_user,
                password=self.db_password,
            )

        except OperationalError as e:
            logger.debug(f"No se pudo conectar a la base de datos: {e}")
            raise e

    def _cerrar_conexion(self):
        """
        Cierra la conexión a la base de datos.
        """
        if self.conexion:
            self.conexion.close()

    def _ejecutar_consulta(self, consulta, parametros=None):
        """
        Ejecuta una consulta SQL y devuelve los resultados (si los hay).
        """
        try:
            self._crear_conexion()
            with self.conexion.cursor() as cursor:
                cursor.execute(sql.SQL(consulta), parametros)
                if cursor.description:
                    resultados = cursor.fetchall()
                    return resultados
                self.conexion.commit()
                return None

        except Exception as e:
            logger.debug(f"Error al ejecutar consulta: {e}")
            self.conexion.rollback()
            return None

        finally:
            self._cerrar_conexion()

    def get_maestra_from_metadata(self, sistema, subsistema):
        sql = querys.GET_MAESTRO_FROM_METADATA
        resultado = self._ejecutar_consulta(sql, (sistema, subsistema))

        if not resultado:
            raise RuntimeError(
                f"No se encontró la configuración maestra para el sistema {sistema} y subsistema {subsistema}"
            )

        return {
            "id_maestra": resultado[0][0],
            "sistema": resultado[0][1],
            "subsistema": resultado[0][2],
            "tipo": resultado[0][3],
        }

    def get_chunk_config(self, id_maestra):
        sql = querys.GET_CHUNK_CONFIG_ACTIVO
        resultado = self._ejecutar_consulta(sql, (id_maestra,))

        if not resultado:
            sql_default = querys.GET_CHUNK_CONFIG_DEFAULT
            resultado = self._ejecutar_consulta(sql_default, ())

        if not resultado:
            raise RuntimeError(
                f"No se encontró configuración de chunk activa para el id_maestra {id_maestra}"
            )

        return {
            "id_chunk": resultado[0][0],
            "algoritmo": resultado[0][1],
            "parametros": resultado[0][2],
        }

    def get_embedding_config(self, id_maestra):
        sql = querys.GET_EMBEDDING_CONFIG_ACTIVO
        resultado = self._ejecutar_consulta(sql, (id_maestra,))

        if not resultado:
            sql_default = querys.GET_EMBEDDING_CONFIG_DEFAULT
            resultado = self._ejecutar_consulta(sql_default, ())

        if not resultado:
            raise RuntimeError(
                f"No se encontró configuración de embedding activa para el id_maestra {id_maestra}"
            )

        return {
            "id_embedding": resultado[0][0],
            "modelo": resultado[0][1],
            "parametros": resultado[0][2],
        }

    def get_prompts_list(self, id_maestro):
        sql = querys.GET_PROMPTS_ACTIVOS
        resultado = self._ejecutar_consulta(sql, (id_maestro,))

        if not resultado:
            sql_default = querys.GET_PROMPTS_DEFAULT
            resultado = self._ejecutar_consulta(sql_default, ())

        if not resultado:
            raise RuntimeError(
                f"No se encontró configuración de chunk activa para el id_maestro {id_maestro}"
            )

        return [
            {
                "id_prompt": resultado[i][0],
                "modelo": resultado[i][1],
                "objetivo": resultado[i][2],
                "system_prompt": resultado[i][3],
                "user_prompt": resultado[i][4],
                "model_parameters": resultado[i][5],
            }
            for i in range(len(resultado))
        ]

    def get_texto_puro_from_historico(self, id_historico):
        sql = querys.GET_TEXTO_FROM_HIST
        resultado = self._ejecutar_consulta(sql, (id_historico,))
        if not resultado:
            raise RuntimeError(
                f"No se encontró el texto relacionado con el historico {id_historico}"
            )
        return resultado[0][0]

    def get_salida_ocr_from_historico(self, id_historico):
        sql = querys.GET_SALIDA_OCR_FROM_HIST
        resultado = self._ejecutar_consulta(sql, (id_historico,))
        if not resultado:
            return None
        return resultado[0][0]

    def get_diarizacion_from_historico(self, id_historico):
        sql = querys.GET_DIARIZACION_FROM_HIST
        resultado = self._ejecutar_consulta(sql, (id_historico,))
        if not resultado:
            return None
        return resultado[0][0]

    def get_maestra_from_historico(self, id_historico):
        sql = querys.GET_MAESTRO_FROM_HIST
        resultado = self._ejecutar_consulta(sql, (id_historico,))
        if not resultado:
            raise RuntimeError(
                f"No se encontró la configuración maestra del historico {id_historico}"
            )
        return resultado[0]

    def update_historico(self, id_historico, id_embedding, id_chunk):
        sql = querys.UPDATE_HISTORICO_ENRIQUECER
        self._ejecutar_consulta(sql, (id_embedding, id_chunk, id_historico))

    def insert_prompt_result(self, id_historico, id_prompt, resultado):
        sql = querys.INSERT_RESULTADO_PROMPT
        self._ejecutar_consulta(sql, (id_historico, id_prompt, resultado))
