import hashlib
import json
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import SystemMessage, HumanMessage

from src.BTYENRICH.llm import LLMClientFactory
from src.BTYENRICH.utils.db import DB_PostgreSQL
from src.BTYENRICH.utils.logger import get_logger
from src.BTYENRICH.utils.states import IngestState, ChunkTextState, PromptResultState
from src.BTYENRICH.utils.flatten_metadata import add_flat_metadata_keys, flatten_only
from src.BTYENRICH.utils.vectorstore import DB_VectorStore

from src.BTYENRICH.chunking.langchain_chunk import LangchainChunk
from src.BTYENRICH.chunking.recursive_token_chunker import RecursiveTokenChunker
from src.BTYENRICH.utils.page_mapper import PageMapper

# from src.BTYENRICH.embeddings.bgem3_local import BGEM3Local
from src.BTYENRICH.embeddings.langchain_bgem3 import BGEM3Local
from src.BTYENRICH.embeddings.langchain_snowflake import SnowflakeArcticEmbedL

logger = get_logger(__name__)
db = DB_PostgreSQL()
db_vectorstore = DB_VectorStore()

logger.info("Cargando modelos de chunking")
chunking_classes = {
    "langchain_chunker": LangchainChunk,
    "recursive_token_chunker": RecursiveTokenChunker,
}

logger.info("Cargando modelos de embeddings")
embedding_classes = {
    "BAAI/bge-m3": BGEM3Local,
    "Snowflake/snowflake-arctic-embed-l-v2.0": SnowflakeArcticEmbedL,
}


def calcular_hash(texto, tipo="texto", algoritmo="sha256", tam_bloque=65536):
    h = hashlib.new(algoritmo)

    if tipo == "stream":
        with open(texto, "rb") as f:
            for bloque in iter(lambda: f.read(tam_bloque), b""):
                h.update(bloque)
    elif tipo == "texto":
        h.update(texto.encode("utf-8"))

    return h.hexdigest()


#### SETUP NODES ####


class GetConfigNode:
    def __call__(self, state: IngestState) -> IngestState:
        logger.debug("OBTENIENDO INFORMACION PARA ENRIQUECER")
        state.archivo.id_externo = state.input_data.get("id_archivo_ext", None)
        if not state.archivo.id_externo:
            raise ValueError("El id_externo del archivo no puede ser None o vacío")
        state.archivo.hash_archivo = state.input_data.get("hash_archivo", None)
        state.archivo.metadatos_seguridad = state.input_data.get(
            "metadatos_seguridad", {}
        )
        if not state.archivo.metadatos_seguridad:
            raise ValueError("Los metadatos de seguridad no pueden ser None o vacíos")
        if not state.archivo.metadatos_seguridad.get("rol", None):
            raise ValueError("El rol de seguridad no puede ser None o estar vacíos")

        state.archivo.metadatos_origen = state.input_data.get("metadatos_origen", {})
        if not state.archivo.metadatos_origen:
            raise ValueError("Los metadatos de origen no pueden ser None o vacíos")
        if (
            "sistema" not in state.archivo.metadatos_origen
            or "subsistema" not in state.archivo.metadatos_origen
        ):
            raise ValueError(
                "Los metadatos de origen deben contener 'sistema' y 'subsistema'"
            )

        state.archivo.metadatos_ubicacion = state.input_data.get(
            "metadatos_ubicacion", {}
        )
        state.salida_extra = state.input_data.get("salida_extra", {})
        state.id_historico = state.input_data.get("id_historico", -1)
        state.persistencia = state.input_data.get("persistencia", True)

        if state.persistencia:
            if state.id_historico == -1:
                raise ValueError(
                    "El id_historico no puede ser -1 o vacío para persistencia"
                )
            state = self._get_info_from_persistencia(state)
        else:
            state = self._get_info_from_metadata(state)

        state = self._get_chunk_config(state)
        state = self._get_embedding_config(state)

        return state

    def _get_info_from_metadata(self, state: IngestState) -> IngestState:
        maestra = db.get_maestra_from_metadata(
            state.archivo.metadatos_origen.get("sistema"),
            state.archivo.metadatos_origen.get("subsistema"),
        )
        state.maestro.id_maestra = maestra.get("id_maestra")
        state.maestro.sistema = maestra.get("sistema")
        state.maestro.subsistema = maestra.get("subsistema")
        state.maestro.tipo = maestra.get("tipo")

        state.texto_puro.texto_puro = state.salida_extra.get("ocr", None)
        if not state.texto_puro.texto_puro:
            raise ValueError("El texto puro no puede ser None o vacío sin persistencia")
        state.texto_puro.salida_ocr = state.salida_extra.get("salida_ocr", None)
        state.texto_puro.diarizacion = state.salida_extra.get("diarizacion", None)

        return state

    def _get_info_from_persistencia(self, state: IngestState) -> IngestState:
        try:
            (
                state.maestro.id_maestra,
                state.archivo.id_archivo,
                state.maestro.sistema,
                state.maestro.subsistema,
                state.maestro.tipo,
            ) = db.get_maestra_from_historico(state.id_historico)

            if state.maestro.sistema != state.archivo.metadatos_origen.get("sistema"):
                raise ValueError(
                    "El sistema del mensaje no coincide con el sistema del historico"
                )
            if state.maestro.subsistema != state.archivo.metadatos_origen.get(
                "subsistema"
            ):
                raise ValueError(
                    "El subsistema del mensaje no coincide con el subsistema del historico"
                )
            if state.maestro.tipo != state.archivo.metadatos_origen.get("tipo"):
                raise ValueError(
                    "El tipo del mensaje no coincide con el tipo del historico"
                )

            state.texto_puro.texto_puro = db.get_texto_puro_from_historico(
                state.id_historico
            )
            state.texto_puro.salida_ocr = db.get_salida_ocr_from_historico(
                state.id_historico
            )
            state.texto_puro.diarizacion = db.get_diarizacion_from_historico(
                state.id_historico
            )

        except Exception as e:
            logger.error("Error al obtener la configuracion: %s", e)
            raise

        return state

    def _get_chunk_config(self, state: IngestState) -> IngestState:
        chunk_config = db.get_chunk_config(state.maestro.id_maestra)

        if not chunk_config:
            raise RuntimeError(
                f"No se encontró configuración de chunk para el maestro {state.maestro.id_maestra}"
            )

        state.chunk.id_chunk = chunk_config.get("id_chunk")
        state.chunk.algoritmo = chunk_config.get("algoritmo")
        state.chunk.parametros = chunk_config.get("parametros", {})

        return state

    def _get_embedding_config(self, state: IngestState) -> IngestState:
        chunk_config = db.get_embedding_config(state.maestro.id_maestra)

        if not chunk_config:
            raise RuntimeError(
                f"No se encontró configuración de chunk para el maestro {state.maestro.id_maestra}"
            )

        state.embedding.id_embedding = chunk_config.get("id_embedding")
        state.embedding.modelo = chunk_config.get("modelo")
        state.embedding.parametros = chunk_config.get("parametros", {})

        return state


class ChunkNode:
    def __call__(self, state: IngestState) -> IngestState:
        logger.debug("PROCESO CHUNK PARA EL ARCHIVO")
        try:
            chunking_class = chunking_classes.get(state.chunk.algoritmo)
            chunking_engine = chunking_class(
                state.chunk.algoritmo,
                state.chunk.parametros.get("chunk_size", 1000),
                state.chunk.parametros.get("chunk_overlap", 200),
            )
            chunks_list = chunking_engine.chunk(state.texto_puro.texto_puro)

            for i, chunk_text in enumerate(chunks_list):
                chunk_hash = calcular_hash(chunk_text, tipo="texto")
                chunk_node = ChunkTextState(
                    texto=chunk_text, hash_texto=chunk_hash, embedding=None, orden=i + 1
                )
                state.chunk.chunks_list.append(chunk_node)

        except Exception as e:
            logger.error("Error al registrar los chunks: %s", e)
            raise

        return state


class EmbeddingNode:
    def __call__(self, state: IngestState) -> IngestState:
        logger.debug("PROCESO EMBEDDING PARA EL ARCHIVO")
        if not state.chunk.chunks_list:
            raise ValueError("No hay chunks para procesar")

        try:
            embedding_class = embedding_classes.get(state.embedding.modelo)
            embeddings = embedding_class().encode(
                [c.texto for c in state.chunk.chunks_list]
            )

            for chunk in state.chunk.chunks_list:
                chunk.embedding = embeddings[chunk.orden - 1]

        except Exception as e:
            logger.error("Error al registrar los embeddings: %s", e)
            raise

        return state


class ChunkAndEmbeddingsNode:
    def __call__(self, state: IngestState) -> IngestState:
        embedding_class = embedding_classes.get(state.embedding.modelo)
        embedding_class = embedding_class()

        chunking_class = chunking_classes.get(state.chunk.algoritmo)
        chunking_engine = chunking_class(
            state.chunk.parametros.get("encoding_model", "text-embedding-3-small"),
            state.chunk.parametros.get("chunk_size", 1024),
            state.chunk.parametros.get("chunk_overlap", 128),
        )
        chunk_list = chunking_engine.chunk(state.texto_puro.texto_puro)

        page_mapper = None
        if state.texto_puro.salida_ocr:
            try:
                page_mapper = PageMapper(
                    state.texto_puro.texto_puro, state.texto_puro.salida_ocr
                )
            except Exception as e:
                logger.warning("No se pudo construir el mapa de paginas: %s", e)

        metadatos_chunk = []
        unique_metadata = {}
        search_pos = 0
        for idx, chunk in enumerate(chunk_list, 1):
            pagina_inicio, pagina_fin = None, None
            if page_mapper:
                start = state.texto_puro.texto_puro.find(chunk, search_pos)
                if start != -1:
                    end = start + len(chunk)
                    pagina_inicio, pagina_fin = page_mapper.get_pages_for_range(
                        start, end
                    )
                    search_pos = start + 1

            metadatos = {
                "id_historico": state.id_historico,
                "metadatos_seguridad": state.archivo.metadatos_seguridad,
                "metadatos_origen": state.archivo.metadatos_origen,
                "metadatos_ubicacion": state.archivo.metadatos_ubicacion,
                "hash": calcular_hash(chunk, "texto"),
                "orden": idx,
                "pagina_inicio": pagina_inicio,
                "pagina_fin": pagina_fin,
            }
            metadatos_chunk.append(add_flat_metadata_keys(metadatos))

            flatten_metadata = flatten_only(metadatos)
            for key, value in flatten_metadata.items():
                if key not in unique_metadata:
                    unique_metadata[key] = value

        chunk_docs = chunking_engine.create_docs(chunk_list, metadatos_chunk)

        state.vectorstore = db_vectorstore.create_vectorstore(
            embedding_class.get_embeddings_dim(),
            embedding_class.get_model(),
            state.maestro.sistema,
            state.maestro.subsistema,
            metadata=unique_metadata,
        )

        state.chunk.chunks_list = state.vectorstore.add_documents(chunk_docs)
        return state


PROMPT_TEMPLATE_VARIABLES = {
    "documento": lambda state: state.texto_puro.texto_puro,
    "metadatos_origen": lambda state: json.dumps(
        state.archivo.metadatos_origen or {}, ensure_ascii=False
    ),
    "metadatos_ubicacion": lambda state: json.dumps(
        state.archivo.metadatos_ubicacion or {}, ensure_ascii=False
    ),
    "metadatos_seguridad": lambda state: json.dumps(
        state.archivo.metadatos_seguridad or {}, ensure_ascii=False
    ),
    "diarizacion": lambda state: state.texto_puro.diarizacion or "",
}


class PromptsNode:
    @staticmethod
    def _resolve_template(template: str, state: IngestState) -> str:
        values = {}
        for name, resolver in PROMPT_TEMPLATE_VARIABLES.items():
            if f"{{{name}}}" in template:
                values[name] = resolver(state)
        return template.format(**values)

    def __call__(self, state: IngestState) -> IngestState:
        try:
            prompts = db.get_prompts_list(state.maestro.id_maestra)
            logger.debug(f"PROMPTS: {prompts}")

            for prompt in prompts:
                llm = LLMClientFactory(prompt.get("model_parameters", {})).create()

                sys_msg = SystemMessage(
                    content=self._resolve_template(prompt["system_prompt"], state)
                )
                user_msg = HumanMessage(
                    content=self._resolve_template(prompt["user_prompt"], state)
                )

                response = llm.invoke([sys_msg, user_msg])

                state.resultados_prompt.append(
                    PromptResultState(
                        id_historico=state.id_historico,
                        id_prompt=prompt["id_prompt"],
                        user_message=user_msg.content,
                        system_message=sys_msg.content,
                        objetivo=prompt.get("objetivo"),
                        resultado=response.content,
                    )
                )

        except Exception as e:
            logger.error(e)
            raise

        return state


class UpdateHistoricNode:
    def __call__(self, state: IngestState) -> IngestState:
        if state.persistencia:
            self._insert_historico(state)
            if "prompts_ALL" in state.salida_extra.get("peticiones", {}):
                state.salida_extra["prompts"] = [
                    {
                        "resultado": res.resultado,
                        "objetivo": res.objetivo,
                    }
                    for res in state.resultados_prompt
                ]
            else:
                for res in state.resultados_prompt:
                    if f"prompt_{res.objetivo}" in state.salida_extra.get(
                        "peticiones", {}
                    ):
                        if "prompts" not in state.salida_extra:
                            state.salida_extra["prompts"] = []
                        state.salida_extra["prompts"].append(
                            {
                                "resultado": res.resultado,
                                "objetivo": res.objetivo,
                            }
                        )
        else:
            for chunk in state.chunk.chunks_list:
                state.vectorstore.drop_vector_index(chunk)

            state.salida_extra["prompts"] = [
                {
                    "resultado": res.resultado,
                    "objetivo": res.objetivo,
                }
                for res in state.resultados_prompt
            ]

        return state

    def _insert_historico(self, state: IngestState) -> IngestState:
        try:
            for resultados in state.resultados_prompt:
                db.insert_prompt_result(
                    id_historico=state.id_historico,
                    id_prompt=resultados.id_prompt,
                    resultado=resultados.resultado,
                )

            db.update_historico(
                id_historico=state.id_historico,
                id_embedding=state.embedding.id_embedding,
                id_chunk=state.chunk.id_chunk,
            )

        except Exception as e:
            raise ValueError(
                f"Error al insertar o actualizar el historico durante el proceso de enriquecimiento: {e}"
            )


##### SETUP GRAPHS #####


def zdr_condition(state: IngestState):
    if state.persistencia:
        return "chunk_and_embeddings"
    return "prompts"


##### SETUP GRAPHS #####


def create_process_graph():
    logger.debug("Creando agente de procesamiento...")
    graph = StateGraph(IngestState)

    # NODOS
    graph.add_node("get_config", GetConfigNode())
    graph.add_node("chunk_and_embeddings", ChunkAndEmbeddingsNode())
    graph.add_node("prompts", PromptsNode())
    graph.add_node("update_hist", UpdateHistoricNode())

    # EDGES
    graph.add_edge(START, "get_config")
    graph.add_conditional_edges(
        "get_config",
        zdr_condition,
        {"chunk_and_embeddings": "chunk_and_embeddings", "prompts": "prompts"},
    )
    graph.add_edge("chunk_and_embeddings", "prompts")
    graph.add_edge("prompts", "update_hist")
    graph.add_edge("update_hist", END)

    return graph.compile()
