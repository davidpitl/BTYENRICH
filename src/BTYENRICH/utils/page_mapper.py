import ast
import bisect
import json
from typing import List, Optional, Tuple

from src.BTYENRICH.utils.logger import get_logger

logger = get_logger(__name__)

DOCLING_SCHEMA_NAME = "DoclingDocument"


class PageMapper:
    """Mapea offsets de caracteres en texto_puro a numeros de pagina
    a partir de la salida estructurada del OCR (salida_ocr)."""

    def __init__(self, texto_puro: str, salida_ocr_raw: str):
        salida_ocr = self._parse_salida_ocr(salida_ocr_raw)
        segments = self._extract_segments(salida_ocr)
        self._page_offsets = self._build_offset_map(texto_puro, segments)

    @staticmethod
    def _parse_salida_ocr(raw: str):
        """Parsea la salida OCR almacenada como str(dict) o str(list)."""
        try:
            return ast.literal_eval(raw)
        except (ValueError, SyntaxError):
            return json.loads(raw)

    def _extract_segments(self, data) -> List[Tuple[str, int]]:
        """Auto-detecta el formato OCR y extrae pares (texto, pagina) ordenados."""
        if isinstance(data, dict) and data.get("schema_name") == DOCLING_SCHEMA_NAME:
            return self._extract_docling(data)
        if isinstance(data, list):
            return self._extract_mineru(data)
        raise ValueError("Formato de salida OCR no reconocido")

    # ------------------------------------------------------------------ #
    #  Docling                                                             #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _resolve_ref(ref: str, data: dict):
        """Resuelve una referencia '$ref' como '#/texts/0' al objeto real."""
        parts = ref.lstrip("#/").split("/")
        obj = data
        for part in parts:
            if isinstance(obj, (list, tuple)):
                obj = obj[int(part)]
            else:
                obj = obj[part]
        return obj

    def _walk_body(self, node: dict, data: dict) -> List[Tuple[str, int]]:
        """Recorre el arbol body de Docling en orden de documento,
        devolviendo pares (texto, pagina) para cada elemento hoja."""
        results: List[Tuple[str, int]] = []
        for child_ref in node.get("children", []):
            ref_str = child_ref.get("$ref", "")
            if not ref_str:
                continue
            try:
                resolved = self._resolve_ref(ref_str, data)
            except (KeyError, IndexError, TypeError, ValueError):
                continue

            text = resolved.get("text", "")
            if text:
                prov = resolved.get("prov", [])
                page_no = prov[0].get("page_no", 1) if prov else 1
                results.append((text, page_no))

            if resolved.get("children"):
                results.extend(self._walk_body(resolved, data))

        return results

    def _extract_docling(self, data: dict) -> List[Tuple[str, int]]:
        """Extrae pares (texto, pagina) de la salida export_to_dict() de Docling."""
        body = data.get("body", {})
        segments = self._walk_body(body, data)

        if not segments:
            for item in data.get("texts", []):
                text = item.get("text", "")
                if not text:
                    continue
                prov = item.get("prov", [])
                page_no = prov[0].get("page_no", 1) if prov else 1
                segments.append((text, page_no))

        return segments

    # ------------------------------------------------------------------ #
    #  MinerU                                                              #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _extract_mineru(data: list) -> List[Tuple[str, int]]:
        """Extrae pares (texto, pagina) de content_list.json de MinerU.
        MinerU usa page_idx 0-based, se convierte a 1-based."""
        segments: List[Tuple[str, int]] = []
        for item in data:
            text = item.get("text", "")
            if not text:
                continue
            page_no = item.get("page_idx", 0) + 1
            segments.append((text, page_no))
        return segments

    # ------------------------------------------------------------------ #
    #  Construccion del mapa offset -> pagina                              #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _build_offset_map(
        texto_puro: str, segments: List[Tuple[str, int]]
    ) -> List[Tuple[int, int]]:
        """Construye una lista ordenada de (offset, pagina) que marca
        los limites de pagina dentro de texto_puro.

        Busca cada segmento de texto secuencialmente en texto_puro para
        correlacionar posiciones con numeros de pagina."""
        page_ranges: List[Tuple[int, int, int]] = []
        search_pos = 0

        for text, page_no in segments:
            idx = texto_puro.find(text, search_pos)
            if idx == -1:
                stripped = text.strip()
                if stripped:
                    idx = texto_puro.find(stripped, search_pos)
            if idx == -1:
                continue
            page_ranges.append((idx, idx + len(text), page_no))
            search_pos = idx + 1

        if not page_ranges:
            return []

        page_ranges.sort(key=lambda x: x[0])
        boundaries: List[Tuple[int, int]] = []
        current_page = None
        for start, _end, page in page_ranges:
            if page != current_page:
                boundaries.append((start, page))
                current_page = page
        return boundaries

    # ------------------------------------------------------------------ #
    #  API publica                                                         #
    # ------------------------------------------------------------------ #

    def get_pages_for_range(
        self, start: int, end: int
    ) -> Tuple[Optional[int], Optional[int]]:
        """Dado un rango de caracteres [start, end) en texto_puro,
        devuelve (pagina_inicio, pagina_fin) indicando las paginas
        que abarca dicho rango."""
        if not self._page_offsets:
            return None, None

        offsets = [o[0] for o in self._page_offsets]

        idx_start = bisect.bisect_right(offsets, start) - 1
        if idx_start < 0:
            idx_start = 0
        pagina_inicio = self._page_offsets[idx_start][1]

        idx_end = bisect.bisect_right(offsets, end - 1) - 1
        if idx_end < 0:
            idx_end = 0
        pagina_fin = self._page_offsets[idx_end][1]

        return pagina_inicio, pagina_fin
