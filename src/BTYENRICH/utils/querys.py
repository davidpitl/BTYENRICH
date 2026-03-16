from src.BTYENRICH.utils.config import config


GET_MAESTRO_FROM_METADATA = f"""
SELECT id_maestro, sistema, subsistema, tipo
FROM {config["db"]["PGSCHEMA"]}.maestra
WHERE sistema = %s
    AND subsistema = %s
"""

GET_CHUNK_CONFIG_ACTIVO = f"""
SELECT id_chunk, algoritmo, parametros
FROM {config["db"]["PGSCHEMA"]}.chunk_config
WHERE id_maestro = %s
    AND activo = TRUE
"""

GET_CHUNK_CONFIG_DEFAULT = f"""
SELECT id_chunk, algoritmo, parametros
FROM {config["db"]["PGSCHEMA"]}.chunk_config
WHERE es_defecto = TRUE
"""

GET_EMBEDDING_CONFIG_ACTIVO = f"""
SELECT id_embedding, modelo, parametros
FROM {config["db"]["PGSCHEMA"]}.embedding_config
WHERE id_maestro = %s
    AND activo = TRUE
"""
GET_EMBEDDING_CONFIG_DEFAULT = f"""
SELECT id_embedding, modelo, parametros
FROM {config["db"]["PGSCHEMA"]}.embedding_config
WHERE es_defecto = TRUE
"""

GET_PROMPTS_ACTIVOS = f"""
SELECT id_prompt, modelo, objetivo, system_prompt, user_prompt, model_parameters
FROM {config["db"]["PGSCHEMA"]}.prompt_config
WHERE id_maestro = %s
    AND activo = TRUE
"""

GET_PROMPTS_DEFAULT = f"""
SELECT id_prompt, modelo, objetivo, system_prompt, user_prompt, model_parameters
FROM {config["db"]["PGSCHEMA"]}.prompt_config
WHERE es_defecto = TRUE
"""

GET_TEXTO_FROM_HIST = f"""
SELECT tp.texto
FROM {config["db"]["PGSCHEMA"]}.historico_ejecuciones he
    INNER JOIN {config["db"]["PGSCHEMA"]}.textos_puros tp ON he.id_historico=tp.id_historico
WHERE he.id_historico=%s and tp.tipo='texto_puro'
"""

GET_SALIDA_OCR_FROM_HIST = f"""
SELECT tp.texto
FROM {config["db"]["PGSCHEMA"]}.historico_ejecuciones he
    INNER JOIN {config["db"]["PGSCHEMA"]}.textos_puros tp ON he.id_historico=tp.id_historico
WHERE he.id_historico=%s AND tp.tipo='salida_ocr'
"""

GET_DIARIZACION_FROM_HIST = f"""
SELECT tp.texto
FROM {config["db"]["PGSCHEMA"]}.historico_ejecuciones he
    INNER JOIN {config["db"]["PGSCHEMA"]}.textos_puros tp ON he.id_historico=tp.id_historico
WHERE he.id_historico=%s AND tp.tipo='diarizacion'
"""

GET_MAESTRO_FROM_HIST = f"""
SELECT ar.id_maestro, ar.id_archivo, ma.sistema, ma.subsistema, ma.tipo
FROM {config["db"]["PGSCHEMA"]}.historico_ejecuciones he
    INNER JOIN {config["db"]["PGSCHEMA"]}.archivos ar ON he.id_archivo=ar.id_archivo
    INNER JOIN {config["db"]["PGSCHEMA"]}.maestra ma ON ar.id_maestro=ma.id_maestro
WHERE he.id_historico=%s
"""

UPDATE_HISTORICO_ENRIQUECER = f"""
UPDATE {config["db"]["PGSCHEMA"]}.historico_ejecuciones
SET id_embedding = %s, id_chunk = %s
WHERE id_historico = %s
"""

INSERT_RESULTADO_PROMPT = f"""
INSERT INTO {config["db"]["PGSCHEMA"]}.historico_prompts
(id_historico_prompt, id_historico, id_prompt, resultado, activo, fecha)
VALUES(nextval('{config["db"]["PGSCHEMA"]}.historico_prompts_id_historico_prompt_seq'::regclass), %s, %s, %s, true, now())
"""
