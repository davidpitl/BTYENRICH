import io
import os
import uuid
import signal
import threading
from pathlib import Path
from threading import Event
from typing import Any, Dict
from confluent_kafka import Consumer, KafkaError, KafkaException
import avro.io
import avro.schema
from time import time, strftime, localtime

from src.BTYENRICH.kafka_producer import KafkaProducerClient
from src.BTYENRICH.graph import create_process_graph
from src.BTYENRICH.utils.states import IngestState
from src.BTYENRICH.utils.config import config
from src.BTYENRICH.utils.langfuse_handler import LangfuseHandlerSingleton
from src.BTYENRICH.utils.logger import get_logger, setup_logger, logging


SSII = os.environ.get("TOPIC_SSII")
if not SSII:
    raise EnvironmentError("La variable de entorno TOPIC_SSII no está definida")


setup_logger(log_level=logging.DEBUG)
logger = get_logger(__name__)


logger.info("Creando el agente de enriquecimiento")
process_graph = create_process_graph()


def enriquecer(data: Dict[str, Any]) -> Dict[str, Any]:
    state = IngestState(input_data=data)

    langfuse_handler = LangfuseHandlerSingleton.get_instance(config)
    thread_id = str(uuid.uuid4())
    metadatos_origen = data.get("metadatos_origen", {})
    run_config = {
        "configurable": {
            "thread_id": thread_id,
            "sistema": metadatos_origen.get("sistema"),
            "subsistema": metadatos_origen.get("subsistema"),
            "tipo": metadatos_origen.get("tipo"),
        },
        "callbacks": [langfuse_handler] if langfuse_handler else None,
        "metadata": {
            "langfuse_session_id": thread_id,
            "id_archivo_ext": data.get("id_archivo_ext"),
            "sistema": metadatos_origen.get("sistema"),
            "subsistema": metadatos_origen.get("subsistema"),
            "tipo": metadatos_origen.get("tipo"),
        },
    }

    try:
        final_state = process_graph.invoke(state, config=run_config)

        archivo = final_state["archivo"]
        maestro = final_state["maestro"]
        return {
            "exito": "OK",
            "id_archivo_ext": archivo.id_externo
            if archivo.id_externo
            else data.get("id_archivo_ext", -1),
            "id_historico": final_state["id_historico"]
            if final_state["id_historico"]
            else data.get("id_historico", -1),
            "mensaje": "Enriquecimiento completado",
            "salida_extra": final_state["salida_extra"],
            "hash_archivo": archivo.hash_archivo,
            "sistema": maestro.sistema,
            "subsistema": maestro.subsistema,
            "tipo": maestro.tipo,
            "fecha": strftime("%Y-%m-%d %H:%M:%S", localtime(time())),
        }

    except Exception as e:
        return {
            "exito": "KO",
            "id_archivo_ext": state.archivo.id_externo
            if state.archivo.id_externo
            else data.get("id_archivo_ext", -1),
            "id_historico": state.id_historico
            if state.id_historico
            else data.get("id_historico", -1),
            "mensaje": f"Enriquecimiento fallido: {e}",
            "salida_extra": data.get("salida_extra"),
            "hash_archivo": state.archivo.hash_archivo,
            "sistema": state.maestro.sistema,
            "subsistema": state.maestro.subsistema,
            "tipo": state.maestro.tipo,
            "fecha": strftime("%Y-%m-%d %H:%M:%S", localtime(time())),
        }


class KafkaAvroConsumer:
    def __init__(self, config_topic):
        bundle = config["CONFLUENT"]["HTTPS_CA_LOCATION"]
        if not os.path.exists(bundle):
            logger.error("CA bundle no existe: %s", bundle)
        else:
            logger.info(
                "Usando CA bundle: %s (size=%d)", bundle, os.path.getsize(bundle)
            )

        kafka_conf = {
            "bootstrap.servers": config["CONFLUENT"]["HOST"],
            "security.protocol": "SASL_SSL",
            "sasl.mechanisms": "OAUTHBEARER",
            "sasl.oauthbearer.token.endpoint.url": config["CONFLUENT"]["ENDPOINT_URL"],
            "sasl.oauthbearer.client.id": config["CONFLUENT"]["CLIENT_ID"],
            "sasl.oauthbearer.client.secret": config["CONFLUENT"]["CLIENT_SECRET"],
            "sasl.oauthbearer.scope": config["CONFLUENT"]["SCOPE"],
            "sasl.oauthbearer.method": "oidc",
            "ssl.ca.location": config["CONFLUENT"]["SSL_CA_LOCATION"],
            "https.ca.location": config["CONFLUENT"]["HTTPS_CA_LOCATION"],
            "ssl.endpoint.identification.algorithm": "https",
            "group.id": config["CONFLUENT"].get("GROUP_ID", "app.iapip"),
            "auto.offset.reset": "earliest",
        }

        try:
            self.consumer = Consumer(kafka_conf)
        except Exception:
            raise

        self.topic = config_topic["TOPIC"].format(ssii=SSII)

        schema_path = (
            Path(__file__).parent.parent.parent
            / "schemas"
            / f"{config_topic['SCHEMA']}.avsc"
        )
        self.schema = avro.schema.from_path(schema_path)
        self.reader = avro.io.DatumReader(self.schema)

        self.should_stop = Event()
        if threading.current_thread() is threading.main_thread():
            signal.signal(signal.SIGINT, lambda s, f: self.should_stop.set())
            signal.signal(signal.SIGTERM, lambda s, f: self.should_stop.set())

    def stop(self):
        self.should_stop.set()

    def _deserialize(self, data) -> Dict[str, Any]:
        if len(data) >= 5 and data[0] == 0:
            payload = data[5:]
        else:
            payload = data

        buf = io.BytesIO(payload)
        decoder = avro.io.BinaryDecoder(buf)
        return self.reader.read(decoder)

    def process_record(self, record: Dict[str, Any]) -> None:
        logger.info("Procesando payload: %s", record)
        try:
            resultado = enriquecer(record)
            logger.info("Resultado del enriquecimiento: %s", resultado)

        except ValueError as e:
            logger.error("Error en el procesamiento de enriquecimiento: %s", e)
            resultado = {
                "exito": "KO",
                "id_archivo_ext": record.get("id_archivo_ext", None),
                "id_historico": record.get("id_historico", None),
                "sistema": record.get("metadatos_origen").get("sistema", None),
                "subsistema": record.get("metadatos_origen").get("subsistema", None),
                "tipo": record.get("metadatos_origen").get("tipo", None),
                "hash_archivo": record.get("hash_archivo", None),
                "mensaje": f"Enriquecimiento fallido: {e}",
                "salida_extra": record.get("salida_extra", {}),
            }

        try:
            logger.info("Enviando mensaje de notificación final")
            producer = KafkaProducerClient(config["NOTIFICAR"])
            producer.send_avro_message(
                config["NOTIFICAR"]["TOPIC"].format(ssii=SSII),
                config["NOTIFICAR"]["KEY"],
                resultado,
            )
        except Exception as e:
            logger.error("Error al enviar mensaje de notificación: %s", e)

    def run(self) -> None:
        logger.info("Suscribiendose al topic: %s", self.topic)
        try:
            self.consumer.subscribe([self.topic])
        except KafkaException as e:
            kerr: KafkaError = e.args[0] if e.args else None
            if kerr is not None and kerr.fatal():
                logger.critical("Error fatal en subscribe(): %s", kerr)
                try:
                    self.consumer.close()
                finally:
                    return
            logger.error("KafkaException no fatal en subscribe(): %s", kerr)
        except Exception as e:
            logger.exception("Excepción inesperada en subscribe(): %s", e)
            try:
                self.consumer.close()
            finally:
                return

        logger.info("Suscripcion completada al topic: %s", self.topic)

        try:
            while not self.should_stop.is_set():
                try:
                    msg = self.consumer.poll(timeout=1.0)
                except KafkaException as e:
                    kerr: KafkaError = e.args[0] if e.args else None
                    if kerr is not None and kerr.fatal():
                        logger.critical("Error fatal en poll(): %s", kerr)
                        break
                    if kerr is not None and kerr.retriable():
                        logger.warning("Error retriable en poll(): %s", kerr)
                    else:
                        logger.error("KafkaException no fatal en poll(): %s", kerr)
                    continue
                except Exception as e:
                    logger.exception("Excepción inesperada en poll(): %s", e)
                    continue

                if msg is None:
                    continue

                if msg.error():
                    err = msg.error()
                    if err.fatal():
                        logger.critical("Error fatal en mensaje: %s", err)
                        break
                    if err.retriable():
                        logger.warning("Error retriable de Kafka: %s", err)
                    else:
                        logger.error("Error de Kafka: %s", err)
                    continue

                try:
                    record = self._deserialize(msg.value())
                    self.process_record(record)
                except Exception as e:
                    logger.error("Error deserializando/procesando Avro: %s", e)
                    continue

            logger.info(
                "Saliendo del bucle de consumo (%s)",
                "parada solicitada" if self.should_stop.is_set() else "error fatal",
            )

        finally:
            logger.info("Cerrando consumidor Kafka...")
            self.consumer.close()


if __name__ == "__main__":
    KafkaAvroConsumer(config["ENRIQUECER"]).run()
