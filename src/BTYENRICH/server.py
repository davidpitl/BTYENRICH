from dotenv import load_dotenv

load_dotenv()

import os  # noqa: E402
import threading  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from src.BTYENRICH.kafka_consumer import KafkaAvroConsumer  # noqa: E402
from src.BTYENRICH.utils.config import config  # noqa: E402
import logging  # noqa: E402
from src.BTYENRICH.utils.logger import DemoteAllUvicornAccessToDebug  # noqa: E402

_access_logger = logging.getLogger("uvicorn.access")
_access_logger.addFilter(DemoteAllUvicornAccessToDebug())
_access_logger.setLevel(logging.DEBUG)


app = FastAPI()
consumer = KafkaAvroConsumer(config["ENRIQUECER"])
_consumer_thread = None


@app.get("/")
def healthz():
    return {"status": "ok"}


@app.on_event("startup")
def _startup():
    global _consumer_thread
    _consumer_thread = threading.Thread(target=consumer.run, daemon=True)
    _consumer_thread.start()


@app.on_event("shutdown")
def _shutdown():
    consumer.stop()
    if _consumer_thread:
        _consumer_thread.join(timeout=10)


api_path = os.getenv("API_PATH", "")


@app.get(f"{api_path}/healthz")
def healthz_api():
    return {"code": 200, "status": "ok"}
