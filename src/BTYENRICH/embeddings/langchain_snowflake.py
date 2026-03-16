from langchain_huggingface import HuggingFaceEmbeddings


emb_local_model = HuggingFaceEmbeddings(
    model_name="Snowflake/snowflake-arctic-embed-l-v2.0",
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True},
)


class SnowflakeArcticEmbedL:
    def __init__(self):
        self.model = emb_local_model

    def encode_docs(self, inputs: list):
        return self.model.embed_documents(inputs)

    def encode_query(self, input: str):
        return self.model.embed_query(input)

    def encode(self, input):
        if isinstance(input, list):
            return self.encode_docs(input)
        else:
            return self.encode_query(input)

    def get_embeddings_dim(self):
        return 1024

    def get_model(self):
        return self.model
