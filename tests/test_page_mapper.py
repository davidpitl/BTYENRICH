import pytest

from src.BTYENRICH.utils.page_mapper import PageMapper


# ------------------------------------------------------------------ #
#  Fixtures: Docling                                                   #
# ------------------------------------------------------------------ #

DOCLING_TEXTO_PURO = (
    "Titulo del documento\n"
    "Este es el contenido de la primera pagina.\n"
    "Segundo parrafo de la primera pagina.\n"
    "Contenido de la segunda pagina del documento.\n"
    "Mas texto en la segunda pagina.\n"
    "Tercera pagina con contenido final."
)

DOCLING_SALIDA_OCR = str(
    {
        "schema_name": "DoclingDocument",
        "version": "1.4.0",
        "name": "test.pdf",
        "origin": {},
        "furniture": {
            "self_ref": "#/furniture",
            "children": [],
            "content_layer": "furniture",
        },
        "body": {
            "self_ref": "#/body",
            "children": [
                {"$ref": "#/texts/0"},
                {"$ref": "#/texts/1"},
                {"$ref": "#/texts/2"},
                {"$ref": "#/texts/3"},
                {"$ref": "#/texts/4"},
                {"$ref": "#/texts/5"},
            ],
            "content_layer": "body",
            "name": "_root_",
            "label": "unspecified",
        },
        "groups": [],
        "texts": [
            {
                "self_ref": "#/texts/0",
                "parent": {"$ref": "#/body"},
                "children": [],
                "content_layer": "body",
                "label": "section_header",
                "prov": [{"page_no": 1, "bbox": {}, "charspan": [0, 20]}],
                "orig": "Titulo del documento",
                "text": "Titulo del documento",
            },
            {
                "self_ref": "#/texts/1",
                "parent": {"$ref": "#/body"},
                "children": [],
                "content_layer": "body",
                "label": "paragraph",
                "prov": [{"page_no": 1, "bbox": {}, "charspan": [21, 62]}],
                "orig": "Este es el contenido de la primera pagina.",
                "text": "Este es el contenido de la primera pagina.",
            },
            {
                "self_ref": "#/texts/2",
                "parent": {"$ref": "#/body"},
                "children": [],
                "content_layer": "body",
                "label": "paragraph",
                "prov": [{"page_no": 1, "bbox": {}, "charspan": [63, 100]}],
                "orig": "Segundo parrafo de la primera pagina.",
                "text": "Segundo parrafo de la primera pagina.",
            },
            {
                "self_ref": "#/texts/3",
                "parent": {"$ref": "#/body"},
                "children": [],
                "content_layer": "body",
                "label": "paragraph",
                "prov": [{"page_no": 2, "bbox": {}, "charspan": [101, 145]}],
                "orig": "Contenido de la segunda pagina del documento.",
                "text": "Contenido de la segunda pagina del documento.",
            },
            {
                "self_ref": "#/texts/4",
                "parent": {"$ref": "#/body"},
                "children": [],
                "content_layer": "body",
                "label": "paragraph",
                "prov": [{"page_no": 2, "bbox": {}, "charspan": [146, 177]}],
                "orig": "Mas texto en la segunda pagina.",
                "text": "Mas texto en la segunda pagina.",
            },
            {
                "self_ref": "#/texts/5",
                "parent": {"$ref": "#/body"},
                "children": [],
                "content_layer": "body",
                "label": "paragraph",
                "prov": [{"page_no": 3, "bbox": {}, "charspan": [178, 211]}],
                "orig": "Tercera pagina con contenido final.",
                "text": "Tercera pagina con contenido final.",
            },
        ],
        "tables": [],
        "pictures": [],
        "key_value_items": [],
        "form_items": [],
        "pages": {
            "1": {"size": {"width": 595.27, "height": 841.88}, "page_no": 1},
            "2": {"size": {"width": 595.27, "height": 841.88}, "page_no": 2},
            "3": {"size": {"width": 595.27, "height": 841.88}, "page_no": 3},
        },
    }
)


# ------------------------------------------------------------------ #
#  Fixtures: MinerU                                                    #
# ------------------------------------------------------------------ #

MINERU_TEXTO_PURO = (
    "Titulo del documento\n"
    "Primer parrafo en pagina uno.\n"
    "Segundo parrafo pagina dos.\n"
    "Tercer parrafo pagina tres."
)

MINERU_SALIDA_OCR = str(
    [
        {"type": "text", "text": "Titulo del documento", "page_idx": 0},
        {"type": "text", "text": "Primer parrafo en pagina uno.", "page_idx": 0},
        {"type": "text", "text": "Segundo parrafo pagina dos.", "page_idx": 1},
        {"type": "text", "text": "Tercer parrafo pagina tres.", "page_idx": 2},
    ]
)


# ------------------------------------------------------------------ #
#  Tests: Docling                                                      #
# ------------------------------------------------------------------ #


class TestPageMapperDocling:
    def test_chunk_in_single_page(self):
        mapper = PageMapper(DOCLING_TEXTO_PURO, DOCLING_SALIDA_OCR)
        chunk = "Este es el contenido de la primera pagina."
        start = DOCLING_TEXTO_PURO.find(chunk)
        end = start + len(chunk)
        pagina_inicio, pagina_fin = mapper.get_pages_for_range(start, end)
        assert pagina_inicio == 1
        assert pagina_fin == 1

    def test_chunk_spanning_two_pages(self):
        mapper = PageMapper(DOCLING_TEXTO_PURO, DOCLING_SALIDA_OCR)
        chunk = (
            "Segundo parrafo de la primera pagina.\n"
            "Contenido de la segunda pagina del documento."
        )
        start = DOCLING_TEXTO_PURO.find(chunk)
        end = start + len(chunk)
        pagina_inicio, pagina_fin = mapper.get_pages_for_range(start, end)
        assert pagina_inicio == 1
        assert pagina_fin == 2

    def test_chunk_in_last_page(self):
        mapper = PageMapper(DOCLING_TEXTO_PURO, DOCLING_SALIDA_OCR)
        chunk = "Tercera pagina con contenido final."
        start = DOCLING_TEXTO_PURO.find(chunk)
        end = start + len(chunk)
        pagina_inicio, pagina_fin = mapper.get_pages_for_range(start, end)
        assert pagina_inicio == 3
        assert pagina_fin == 3

    def test_chunk_spanning_all_pages(self):
        mapper = PageMapper(DOCLING_TEXTO_PURO, DOCLING_SALIDA_OCR)
        start = 0
        end = len(DOCLING_TEXTO_PURO)
        pagina_inicio, pagina_fin = mapper.get_pages_for_range(start, end)
        assert pagina_inicio == 1
        assert pagina_fin == 3

    def test_first_element_page(self):
        mapper = PageMapper(DOCLING_TEXTO_PURO, DOCLING_SALIDA_OCR)
        chunk = "Titulo del documento"
        start = DOCLING_TEXTO_PURO.find(chunk)
        end = start + len(chunk)
        pagina_inicio, pagina_fin = mapper.get_pages_for_range(start, end)
        assert pagina_inicio == 1
        assert pagina_fin == 1


# ------------------------------------------------------------------ #
#  Tests: MinerU                                                       #
# ------------------------------------------------------------------ #


class TestPageMapperMinerU:
    def test_chunk_in_first_page(self):
        mapper = PageMapper(MINERU_TEXTO_PURO, MINERU_SALIDA_OCR)
        chunk = "Primer parrafo en pagina uno."
        start = MINERU_TEXTO_PURO.find(chunk)
        end = start + len(chunk)
        pagina_inicio, pagina_fin = mapper.get_pages_for_range(start, end)
        assert pagina_inicio == 1
        assert pagina_fin == 1

    def test_chunk_spanning_pages(self):
        mapper = PageMapper(MINERU_TEXTO_PURO, MINERU_SALIDA_OCR)
        chunk = "Primer parrafo en pagina uno.\nSegundo parrafo pagina dos."
        start = MINERU_TEXTO_PURO.find(chunk)
        end = start + len(chunk)
        pagina_inicio, pagina_fin = mapper.get_pages_for_range(start, end)
        assert pagina_inicio == 1
        assert pagina_fin == 2

    def test_chunk_in_last_page(self):
        mapper = PageMapper(MINERU_TEXTO_PURO, MINERU_SALIDA_OCR)
        chunk = "Tercer parrafo pagina tres."
        start = MINERU_TEXTO_PURO.find(chunk)
        end = start + len(chunk)
        pagina_inicio, pagina_fin = mapper.get_pages_for_range(start, end)
        assert pagina_inicio == 3
        assert pagina_fin == 3

    def test_page_idx_zero_based_conversion(self):
        """MinerU uses 0-based page_idx, PageMapper converts to 1-based."""
        mapper = PageMapper(MINERU_TEXTO_PURO, MINERU_SALIDA_OCR)
        chunk = "Titulo del documento"
        start = MINERU_TEXTO_PURO.find(chunk)
        end = start + len(chunk)
        pagina_inicio, pagina_fin = mapper.get_pages_for_range(start, end)
        assert pagina_inicio == 1
        assert pagina_fin == 1


# ------------------------------------------------------------------ #
#  Tests: Edge cases                                                   #
# ------------------------------------------------------------------ #


class TestPageMapperEdgeCases:
    def test_empty_salida_ocr_returns_none(self):
        mapper = PageMapper("texto de prueba", str([]))
        pagina_inicio, pagina_fin = mapper.get_pages_for_range(0, 5)
        assert pagina_inicio is None
        assert pagina_fin is None

    def test_unrecognized_format_raises(self):
        with pytest.raises(ValueError, match="Formato de salida OCR no reconocido"):
            PageMapper("texto", str({"clave": "valor"}))

    def test_no_matching_segments_returns_none(self):
        salida_ocr = str([{"type": "text", "text": "texto inexistente", "page_idx": 0}])
        mapper = PageMapper("contenido diferente", salida_ocr)
        pagina_inicio, pagina_fin = mapper.get_pages_for_range(0, 10)
        assert pagina_inicio is None
        assert pagina_fin is None

    def test_docling_with_groups(self):
        """Docling body tree con grupos anidados."""
        texto = "Header\nParrafo dentro del grupo.\nParrafo fuera."
        salida = str(
            {
                "schema_name": "DoclingDocument",
                "body": {
                    "children": [
                        {"$ref": "#/texts/0"},
                        {"$ref": "#/groups/0"},
                        {"$ref": "#/texts/2"},
                    ]
                },
                "groups": [
                    {
                        "self_ref": "#/groups/0",
                        "children": [{"$ref": "#/texts/1"}],
                    }
                ],
                "texts": [
                    {
                        "self_ref": "#/texts/0",
                        "children": [],
                        "text": "Header",
                        "prov": [{"page_no": 1}],
                    },
                    {
                        "self_ref": "#/texts/1",
                        "children": [],
                        "text": "Parrafo dentro del grupo.",
                        "prov": [{"page_no": 1}],
                    },
                    {
                        "self_ref": "#/texts/2",
                        "children": [],
                        "text": "Parrafo fuera.",
                        "prov": [{"page_no": 2}],
                    },
                ],
            }
        )
        mapper = PageMapper(texto, salida)
        start = texto.find("Parrafo fuera.")
        end = start + len("Parrafo fuera.")
        pagina_inicio, pagina_fin = mapper.get_pages_for_range(start, end)
        assert pagina_inicio == 2
        assert pagina_fin == 2

    def test_json_formatted_salida_ocr(self):
        """Salida OCR almacenada como JSON valido en vez de str(list)."""
        import json

        data = [
            {"type": "text", "text": "Hola mundo", "page_idx": 0},
            {"type": "text", "text": "Segunda pagina", "page_idx": 1},
        ]
        salida_json = json.dumps(data)
        texto = "Hola mundo\nSegunda pagina"
        mapper = PageMapper(texto, salida_json)
        start = texto.find("Segunda pagina")
        end = start + len("Segunda pagina")
        pagina_inicio, pagina_fin = mapper.get_pages_for_range(start, end)
        assert pagina_inicio == 2
        assert pagina_fin == 2

    def test_single_page_document(self):
        texto = "Todo en una sola pagina."
        salida = str(
            [{"type": "text", "text": "Todo en una sola pagina.", "page_idx": 0}]
        )
        mapper = PageMapper(texto, salida)
        pagina_inicio, pagina_fin = mapper.get_pages_for_range(0, len(texto))
        assert pagina_inicio == 1
        assert pagina_fin == 1
