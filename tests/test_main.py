from unittest.mock import patch, MagicMock

from src.BTYENRICH.kafka_consumer import enriquecer


@patch("src.BTYENRICH.kafka_consumer.process_graph.invoke")
@patch("src.BTYENRICH.kafka_consumer.IngestState")
@patch("src.BTYENRICH.kafka_consumer.ArchivoState")
def test_enriquecer_exito(mock_archivo_state, mock_ingest_state, mock_invoke):
    mock_archivo = MagicMock()
    mock_archivo.id_externo = "archivo_123"

    mock_state = MagicMock()
    mock_state.archivo = mock_archivo
    mock_state.id_historico = "hist_001"

    mock_ingest_state.return_value = mock_state

    data = {
        "metadatos_seguridad": {"rol": "enriquecer"},
        "id_historico": "hist_001",
        "id_archivo_ext": "archivo_123",
    }

    resultado = enriquecer(data)

    assert resultado["exito"] == "OK"
    assert resultado["id_archivo_ext"] == "archivo_123"
    assert resultado["id_historico"] == "hist_001"
    assert resultado["mensaje"] == "Enriquecimiento completado"
    assert isinstance(resultado["fecha"], str)
    assert resultado["salida_extra"] == []


def test_enriquecer_rol_invalido():
    data = {
        "metadatos_seguridad": {"rol": "ingesta"},  # Rol incorrecto
        "id_historico": "hist_001",
        "id_archivo_ext": "archivo_123",
    }

    resultado = enriquecer(data)

    assert resultado["exito"] == "KO"
    assert "El rol de seguridad introducido no es valido" in resultado["mensaje"]
    assert resultado["id_archivo_ext"] is None
    assert resultado["id_historico"] is None


@patch(
    "src.BTYENRICH.kafka_consumer.process_graph.invoke",
    side_effect=Exception("Fallo en enriquecimiento"),
)
@patch("src.BTYENRICH.kafka_consumer.IngestState")
@patch("src.BTYENRICH.kafka_consumer.ArchivoState")
def test_enriquecer_fallo_proceso(mock_archivo_state, mock_ingest_state, mock_invoke):
    mock_archivo = MagicMock()
    mock_archivo.id_externo = "archivo_456"

    mock_state = MagicMock()
    mock_state.archivo = mock_archivo
    mock_state.id_historico = "hist_999"

    mock_ingest_state.return_value = mock_state

    data = {
        "metadatos_seguridad": {"rol": "enriquecer"},
        "id_historico": "hist_999",
        "id_archivo_ext": "archivo_456",
    }

    resultado = enriquecer(data)

    assert resultado["exito"] == "KO"
    assert resultado["id_archivo_ext"] == "archivo_456"
    assert resultado["id_historico"] == "hist_999"
    assert "Enriquecimiento fallido: Fallo en enriquecimiento" in resultado["mensaje"]
    assert isinstance(resultado["fecha"], str)
    assert resultado["salida_extra"] == []
