import threading
from typing import Annotated

from fastapi import Depends
from langfuse.callback import CallbackHandler as LangfuseCallbackHandler

class LangfuseHandlerSingleton:
    _instance = None
    _lock = threading.Lock()

    @classmethod
    def get_instance(cls, config: dict) -> LangfuseCallbackHandler:
        with cls._lock:
            if cls._instance is None:
                langfuse_config = config.get("langfuse", {})
                cls._instance = LangfuseCallbackHandler(
                    public_key=langfuse_config.get("langfuse_public_key"),
                    secret_key=langfuse_config.get("langfuse_secret_key"),
                    host=langfuse_config.get("langfuse_host"),
                )
            return cls._instance

async def get_langfuse_handler() -> LangfuseCallbackHandler:
    """
    Dependency that provides a Langfuse CallbackHandler instance.
    Uses a thread-safe singleton pattern to ensure only one instance is created.
    """
    from src.BTYENRICH.utils.config import config
    return LangfuseHandlerSingleton.get_instance(config)

LangfuseHandler = Annotated[LangfuseCallbackHandler, Depends(get_langfuse_handler)]
