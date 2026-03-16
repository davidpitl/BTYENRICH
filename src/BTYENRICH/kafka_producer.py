import io
from pathlib import Path
from typing import Any, Dict
from confluent_kafka import Producer
import avro.io
import avro.schema

from src.BTYENRICH.utils.config import config
from src.BTYENRICH.utils.logger import get_logger

logger = get_logger(__name__)


class KafkaProducerClient:
    def __init__(self, config_topic) -> None:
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
            "acks": "all",
            "retries": 3,
        }

        try:
            self.producer = Producer(kafka_conf)
        except Exception as e:
            logger.error("Error al crear el productor Kafka: %s", e)
            raise

        schema_path = (
            Path(__file__).parent.parent.parent
            / "schemas"
            / f"{config_topic['SCHEMA']}.avsc"
        )
        self.schema = avro.schema.from_path(schema_path)
        self.writer = avro.io.DatumWriter(self.schema)

    def serialize(self, data: Dict[str, Any]) -> bytes:
        bytes_writer = io.BytesIO()
        encoder = avro.io.BinaryEncoder(bytes_writer)
        self.writer.write(data, encoder)
        return bytes_writer.getvalue()

    def send_avro_message(self, topic: str, key: str, message: Dict[str, Any]):
        def acked(err, msg):
            if err:
                logger.error(f"Failed to deliver message: {msg}: {err}")
            else:
                logger.info(f"Message produced: {msg}")

        logger.info(f"Sending AVRO message to topic: {topic} with key: {key}")

        serialized_data = self.serialize(message)

        self.producer.produce(topic, key=key, value=serialized_data, callback=acked)
        self.producer.flush()

        logger.info("AVRO message sent successfully")


if __name__ == "__main__":
    from time import time, strftime, localtime

    topic = config["NOTIFICAR"]["TOPIC"]
    key = config["NOTIFICAR"]["KEY"]

    producer = KafkaProducerClient(config["NOTIFICAR"])
    test_record = {
        "exito": "KO",
        "id_archivo_ext": 123456,
        "id_historico": 123456,
        "mensaje": "NOTIFICACION DE PRUEBA",
        "salida_extra": [],
        "fecha": strftime("%Y-%m-%d %H:%M:%S", localtime(time())),
    }

    producer.send_avro_message(topic, key, test_record)
