from src.BTYENRICH.utils.logger import get_logger
from FlagEmbedding import BGEM3FlagModel

logger = get_logger(__name__)

logger.info("Cargando modelo BGEM3 para embeddings locales")
emb_local_model = BGEM3FlagModel("BAAI/bge-m3", use_fp16=True)


class BGEM3Local:
    def __init__(self):
        self.model = emb_local_model

    def encode(self, inputs: list):
        embeddings = self.model.encode(inputs)
        return embeddings["dense_vecs"].tolist()
