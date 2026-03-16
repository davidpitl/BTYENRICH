from typing import Dict, Any


def _flatten_dict(
    d: Dict[str, Any],
    *,
    prefix: str = "",
    sep: str = "_",
    out: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    if out is None:
        out = {}
    for k, v in d.items():
        safe_k = k.replace(" ", "").lower()
        key = f"{prefix}{sep}{safe_k}" if prefix else safe_k

        if isinstance(v, dict):
            _flatten_dict(v, prefix=key, sep=sep, out=out)
        else:
            out[key] = v
    return out


def add_flat_metadata_keys(meta: Dict[str, Any]) -> Dict[str, Any]:
    flat: Dict[str, Any] = {}
    for root in ("metadatos_seguridad", "metadatos_origen", "metadatos_ubicacion"):
        if root in meta and isinstance(meta[root], dict):
            _flatten_dict(meta[root], prefix=root, out=flat)
    meta.update(flat)
    return meta


def flatten_only(meta: Dict[str, Any]) -> Dict[str, Any]:
    """
    Variante si quieres *solo* las claves planas (sin los objetos anidados).
    """
    keep = {
        k: v
        for k, v in meta.items()
        if k not in ("metadatos_seguridad", "metadatos_origen", "metadatos_ubicacion")
    }
    flat: Dict[str, Any] = {}
    for root in ("metadatos_seguridad", "metadatos_origen", "metadatos_ubicacion"):
        if root in meta and isinstance(meta[root], dict):
            _flatten_dict(meta[root], prefix=root, out=flat)
    keep.update(flat)
    return keep


if __name__ == "__main__":
    print(
        add_flat_metadata_keys(
            {
                "id_historico": 234,
                "metadatos_seguridad": {"rol": "enriquecer", "credenciales": ""},
                "metadatos_origen": {
                    "sistema": "cibelex",
                    "subsistema": "cibelex",
                    "grupo": "hacienda",
                    "clave con espacio": "valor prueba",
                },
                "metadatos_ubicacion": {
                    "path": "/app/data/ANM2011_65.pdf",
                    "plataforma": "local",
                },
                "hash": "a55bc065d8294a0b6d7bb43d5b24fc7ff129f9433da8009774a0169f302f0705",
                "orden": 11,
            }
        )
    )
    print()
    print()
    metadata = flatten_only(
        {
            "id_historico": 234,
            "metadatos_seguridad": {"rol": "enriquecer", "credenciales": ""},
            "metadatos_origen": {
                "sistema": "cibelex",
                "subsistema": "cibelex",
                "grupo": "hacienda",
            },
            "metadatos_ubicacion": {
                "path": "/app/data/ANM2011_65.pdf",
                "plataforma": "local",
            },
            "hash": "a55bc065d8294a0b6d7bb43d5b24fc7ff129f9433da8009774a0169f302f0705",
            "orden": 11,
        }
    )
    print(metadata)
    print(list(metadata.keys()))
