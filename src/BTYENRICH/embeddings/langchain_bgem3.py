from langchain_huggingface import HuggingFaceEmbeddings


emb_local_model = HuggingFaceEmbeddings(
    model_name="BAAI/bge-m3",
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True},
)


class BGEM3Local:
    def __init__(self):
        self.model = emb_local_model

    def encode(self, inputs: list):
        return self.model.embed_documents(inputs)

    def get_embeddings_dim(self):
        return 1024

    def get_model(self):
        return self.model
