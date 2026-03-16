import tiktoken
from langchain_text_splitters import RecursiveCharacterTextSplitter


class RecursiveTokenChunker:
    def __init__(self, algoritmo, chunk_size, chunk_overlap):
        enc = tiktoken.encoding_for_model(algoritmo)
        self.splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
            encoding_name=enc.name, chunk_size=chunk_size, chunk_overlap=chunk_overlap
        )

    def chunk(self, texto):
        return self.splitter.split_text(texto)

    def create_docs(self, list_str, metadatos_chunk):
        return self.splitter.create_documents(list_str, metadatos_chunk)
