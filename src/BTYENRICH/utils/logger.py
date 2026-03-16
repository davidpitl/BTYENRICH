import logging
import sys


def setup_logger(log_level=logging.INFO):
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


def get_logger(name):
    return logging.getLogger(name)


class DemoteAllUvicornAccessToDebug(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if record.name == "uvicorn.access":
            record.levelno = logging.DEBUG
            record.levelname = "DEBUG"
        return True
