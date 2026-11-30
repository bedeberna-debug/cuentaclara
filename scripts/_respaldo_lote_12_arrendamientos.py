# -*- coding: utf-8 -*-
"""Registra el respaldo previo y los hashes del lote 12 (Arrendamientos)."""
import hashlib
import json
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PROYECTO = RAIZ.parent
DESTINO = PROYECTO / "trabajo_reconstruccion" / "_historico" / "aplicacion_local_2026-11-30_pre_12_arrendamientos"
MANIFIESTO = RAIZ / "controles" / "pre_lote_12_arrendamientos_hashes.json"

if DESTINO.exists():
    raise SystemExit(f"Ya existe el respaldo: {DESTINO}")

shutil.copytree(RAIZ, DESTINO, ignore=shutil.ignore_patterns(".perfil*", "__pycache__"))
archivos = sorted(p for p in DESTINO.rglob("*") if p.is_file())
bytes_totales = sum(p.stat().st_size for p in archivos)

def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloque)
    return h.hexdigest()

fuentes = {
    "trabajo_reconstruccion/01_normativa/datos/base_estructurada.json": PROYECTO / "trabajo_reconstruccion/01_normativa/datos/base_estructurada.json",
    "trabajo_reconstruccion/01_normativa/datos/marcadores_pdf.json": PROYECTO / "trabajo_reconstruccion/01_normativa/datos/marcadores_pdf.json",
    "trabajo_reconstruccion/01_normativa/datos/referencias_internas.jsonl": PROYECTO / "trabajo_reconstruccion/01_normativa/datos/referencias_internas.jsonl",
}
editorial_dir = RAIZ / "contenido/normativa_guiada"
editoriales = {
    f"aplicacion_local/contenido/normativa_guiada/{p.name}": p
    for p in sorted(editorial_dir.glob("*.json"))
    if p.name not in {"esquema_contenido.json", "mapa_temas.json"}
}

manifiesto = {
    "estado": "pre_lote_12_arrendamientos_registrado",
    "fecha": "2026-11-30",
    "respaldo": {
        "ruta": str(DESTINO),
        "archivos": len(archivos),
        "bytes": bytes_totales,
        "disponible": True,
    },
    "fuentes_canonicas": {
        clave: {"sha256": sha256(ruta), "bytes": ruta.stat().st_size}
        for clave, ruta in fuentes.items()
    },
    "editoriales_previos": {
        clave: {"sha256": sha256(ruta), "bytes": ruta.stat().st_size}
        for clave, ruta in editoriales.items()
    },
    "linea_base": {
        "lote_11": "controles/lote_11_provisiones.json",
        "materias_detalladas": 28,
        "acapites_explicacion_pendiente": 16,
    },
}
MANIFIESTO.write_text(json.dumps(manifiesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"respaldo": manifiesto["respaldo"], "editoriales_previos": len(editoriales), "manifiesto": str(MANIFIESTO)}, ensure_ascii=False))
