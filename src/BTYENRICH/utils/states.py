from typing import Optional, Dict, Any, List
from io import BytesIO
from pydantic import BaseModel, Field
from langchain_postgres import PGVectorStore


class ArchivoState(BaseModel):
    model_config = {"arbitrary_types_allowed": True}
    id_archivo: Optional[int] = None
    id_externo: Optional[int] = None
    nombre: Optional[str] = None
    metadatos_seguridad: Optional[Dict[str, Any]] = None
    credenciales: Optional[Dict[str, Any]] = None
    metadatos_origen: Optional[Dict[str, Any]] = None
    metadatos_ubicacion: Optional[Dict[str, Any]] = None
    hash_archivo: Optional[str] = None
    bytes_archivo: Optional[BytesIO] = None


class TextoPuroState(BaseModel):
    texto_puro: Optional[str] = None
    hash_texto: Optional[str] = None
    salida_ocr: Optional[str] = None
    diarizacion: Optional[str] = None


class EmbeddingState(BaseModel):
    id_embedding: Optional[int] = None
    modelo: Optional[str] = None
    version: Optional[int] = None
    parametros: Optional[Dict[str, Any]] = None


class ChunkTextState(BaseModel):
    texto: Optional[str] = None
    hash_texto: Optional[str] = None
    embedding: Optional[List] = Field(default_factory=list)
    orden: Optional[int] = None
    pagina_inicio: Optional[int] = None
    pagina_fin: Optional[int] = None


class ChunkState(BaseModel):
    id_chunk: Optional[int] = None
    algoritmo: Optional[str] = None
    parametros: Optional[Dict[str, Any]] = None
    chunks_list: Optional[List] = Field(default_factory=list)


class PromptResultState(BaseModel):
    id_historico: Optional[int] = None
    id_prompt: Optional[int] = None
    user_message: Optional[str] = None
    system_message: Optional[str] = None
    objetivo: Optional[str] = None
    resultado: Optional[str] = None


class MaestroState(BaseModel):
    id_maestra: Optional[int] = None
    sistema: Optional[str] = None
    subsistema: Optional[str] = None
    tipo: Optional[str] = None


class IngestState(BaseModel):
    model_config = {"arbitrary_types_allowed": True}
    archivo: ArchivoState = Field(default_factory=ArchivoState)
    embedding: EmbeddingState = Field(default_factory=EmbeddingState)
    chunk: ChunkState = Field(default_factory=ChunkState)
    resultados_prompt: Optional[List] = Field(default_factory=list)
    texto_puro: TextoPuroState = Field(default_factory=TextoPuroState)
    maestro: MaestroState = Field(default_factory=MaestroState)
    id_historico: Optional[int] = None
    ingested: bool = False
    persistencia: bool = True
    salida_extra: Optional[Dict[str, Any]] = None
    input_data: Optional[Dict[str, Any]] = None
    vectorstore: Optional[PGVectorStore] = None
