#!/usr/bin/env python3
"""Control dirigido del lote 14 (capítulo III, segunda parte): cambios en el
patrimonio neto, notas a los estados financieros, información financiera por
segmentos, hechos ocurridos después de la fecha de presentación, estados
financieros consolidados y estados financieros separados.

Valida JSON editorial, trazabilidad, cobertura de las seis materias,
preservación de contenidos anteriores, métricas del mapa y empaquetado offline.
No reemplaza una validación jurídica ni repite la batería completa de navegador.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
WORKSPACE = APP.parent
CONTENT = APP / "contenido" / "normativa_guiada"
CONTROLS = APP / "controles"
BASE = WORKSPACE / "trabajo_reconstruccion" / "01_normativa" / "datos" / "base_estructurada.json"
BACKUP = WORKSPACE / "trabajo_reconstruccion" / "_historico" / "aplicacion_local_2026-11-30_pre_lote_14_capitulo_iii_estados_2"
BACKUP_MANIFEST = CONTROLS / "pre_lote_14_capitulo_iii_estados_2_hashes.json"

TOPICS = {
    "estado-de-cambios-en-el-patrimonio-neto": {
        "archivo": "estado_cambios_patrimonio_neto.json",
        "unidades": 11,
        "sustantivas": 9,
        "tipos": {"acapite": 1, "seccion": 1, "numeral": 2, "letra": 7},
        "secciones": 2,
        "ejemplos": 0,
    },
    "notas-a-los-estados-financieros": {
        "archivo": "notas_estados_financieros.json",
        "unidades": 15,
        "sustantivas": 12,
        "tipos": {"acapite": 1, "seccion": 2, "numeral": 9, "letra": 3},
        "secciones": 2,
        "ejemplos": 0,
    },
    "informacion-financiera-por-segmentos": {
        "archivo": "informacion_financiera_segmentos.json",
        "unidades": 37,
        "sustantivas": 32,
        "tipos": {"acapite": 1, "seccion": 4, "numeral": 25, "letra": 7},
        "secciones": 5,
        "ejemplos": 1,
    },
    "hechos-ocurridos-despues-de-la-fecha-de-presentacion": {
        "archivo": "hechos_posteriores_presentacion.json",
        "unidades": 31,
        "sustantivas": 24,
        "tipos": {"acapite": 1, "seccion": 6, "numeral": 10, "letra": 14},
        "secciones": 3,
        "ejemplos": 1,
    },
    "estados-financieros-consolidados": {
        "archivo": "estados_financieros_consolidados.json",
        "unidades": 52,
        "sustantivas": 41,
        "tipos": {"acapite": 1, "seccion": 10, "numeral": 30, "letra": 11},
        "secciones": 7,
        "ejemplos": 1,
    },
    "estados-financieros-separados": {
        "archivo": "estados_financieros_separados.json",
        "unidades": 21,
        "sustantivas": 15,
        "tipos": {"acapite": 1, "seccion": 5, "numeral": 10, "letra": 2, "numeral_romano": 3},
        "secciones": 4,
        "ejemplos": 0,
    },
}
PREVIOUS_EDITORIAL = [
    "errores.json",
    "estimaciones_contables.json",
    "politicas_contables.json",
    "marco_conceptual.json",
    "instrumentos_financieros.json",
    "bienes_de_uso.json",
    "activos_intangibles.json",
    "existencias.json",
    "propiedades_de_inversion.json",
    "costo_estudios_proyectos_programas_inversion.json",
    "anticipos_de_fondos.json",
    "fondos_en_administracion.json",
    "fondo_comun_municipal.json",
    "inversiones_en_asociadas_y_negocios_conjuntos.json",
    "impuestos.json",
    "transferencias.json",
    "multas.json",
    "ajustes_a_disponibilidades.json",
    "detrimento.json",
    "ingresos_transacciones_contraprestacion.json",
    "efectos_variaciones_tipos_cambio.json",
    "acuerdos_conjuntos.json",
    "beneficios_sociales.json",
    "concesiones.json",
    "agricultura.json",
    "activos_no_corrientes_venta_operaciones_discontinuadas.json",
    "beneficios_a_los_empleados.json",
    "provisiones_activos_contingentes_pasivos_contingentes.json",
    "arrendamientos.json",
    "deterioro_activos_generadores_no_generadores.json",
    "estados_financieros.json",
    "estado_situacion_financiera.json",
    "estado_resultados.json",
    "estado_situacion_presupuestaria.json",
    "estado_flujos_efectivo.json",
]
ALLOWED_BLOCKS = {"parrafo", "lista", "pasos", "tabla", "ejemplo", "alerta"}
ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
NUMERAL_CITATION = re.compile(r"\(numeral\s+[^)]+\)")
results = []


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def extended_path(path: Path) -> str:
    """Ruta absoluta con prefijo \\\\?\\ para sortear el límite MAX_PATH de Windows."""
    text = unicodedata.normalize("NFC", str(path.resolve()))
    return text if text.startswith("\\\\?\\") else "\\\\?\\" + text


def file_exists(path: Path) -> bool:
    return os.path.isfile(extended_path(path))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(extended_path(path), "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check(identifier: str, condition: bool, detail) -> None:
    results.append({
        "id": identifier,
        "resultado": "superado" if condition else "fallido",
        "detalle": detail if isinstance(detail, (dict, list)) else str(detail),
    })


base = read_json(BASE)
units = base["unidades"]
by_id = {unit["id"]: unit for unit in units}
children: dict[str, list[dict]] = {}
for unit in units:
    children.setdefault(unit.get("padre_id"), []).append(unit)
for values in children.values():
    values.sort(key=lambda item: item["orden_lectura"])


def descendants(topic_id: str) -> list[dict]:
    root = f"cgr-resolucion-1-2026:acapite:{topic_id}"
    selected = []
    stack = [root]
    while stack:
        unit_id = stack.pop()
        selected.append(by_id[unit_id])
        stack.extend(reversed([child["id"] for child in children.get(unit_id, [])]))
    return sorted(selected, key=lambda item: item["orden_lectura"])


def substantive_ids(topic_id: str) -> set[str]:
    return {
        unit["id"]
        for unit in descendants(topic_id)
        if unit["tipo"] not in {"acapite", "seccion"}
    }


def validate_content(topic_id: str, settings: dict) -> tuple[dict, list[str]]:
    path = CONTENT / settings["archivo"]
    errors: list[str] = []
    content = read_json(path)
    if content.get("tema_id") != topic_id:
        errors.append("tema_id no coincide")
    if set(content) != {"tema_id", "estado_revision_editorial", "resumen_orientacion", "secciones"}:
        errors.append("propiedades raíz no permitidas o incompletas")
    if not ID_PATTERN.fullmatch(topic_id):
        errors.append("tema_id no cumple patrón")
    if not content.get("estado_revision_editorial") or not content.get("resumen_orientacion"):
        errors.append("estado o resumen vacío")
    sections = content.get("secciones", [])
    if not isinstance(sections, list) or not sections:
        errors.append("secciones ausentes")
        return content, errors

    section_ids: set[str] = set()
    used_sources: set[str] = set()

    for section in sections:
        sid = section.get("seccion_id", "")
        if not ID_PATTERN.fullmatch(sid):
            errors.append(f"sección con id inválido: {sid!r}")
        if sid in section_ids:
            errors.append(f"sección duplicada: {sid}")
        section_ids.add(sid)
        if set(section) - {"seccion_id", "titulo", "objetivo", "unidades_fuente", "estado_revision_editorial", "bloques", "relaciones"}:
            errors.append(f"sección con propiedades no permitidas: {sid}")
        for key in ("titulo", "objetivo", "estado_revision_editorial"):
            if not section.get(key):
                errors.append(f"sección {sid} sin {key}")
        sources = section.get("unidades_fuente", [])
        if not isinstance(sources, list) or not sources or len(sources) != len(set(sources)):
            errors.append(f"sección {sid} con fuentes ausentes o duplicadas")
        for unit_id in sources:
            if unit_id not in by_id:
                errors.append(f"sección {sid} cita fuente inexistente: {unit_id}")
            elif f":{topic_id}" not in unit_id and unit_id not in substantive_ids(topic_id):
                errors.append(f"sección {sid} cita fuente externa como propia: {unit_id}")
        used_sources.update(sources)
        for relation in section.get("relaciones", []):
            if set(relation) != {"tema_id", "unidad_id", "texto"}:
                errors.append(f"relación mal formada en {sid}")
                continue
            if relation["unidad_id"] not in by_id:
                errors.append(f"relación con unidad inexistente en {sid}: {relation['unidad_id']}")
            if not relation.get("texto"):
                errors.append(f"relación sin texto en {sid}")
        for block in section.get("bloques", []):
            btype = block.get("tipo")
            if btype not in ALLOWED_BLOCKS:
                errors.append(f"bloque de tipo no permitido en {sid}: {btype}")
                continue
            if btype == "ejemplo":
                for key in ("titulo", "supuestos", "desarrollo", "resultado", "unidades_fuente"):
                    if not block.get(key):
                        errors.append(f"ejemplo incompleto en {sid}: falta {key}")
                example_sources = block.get("unidades_fuente", [])
                if not example_sources or len(example_sources) != len(set(example_sources)):
                    errors.append(f"ejemplo con fuentes ausentes o duplicadas en {sid}")
                for unit_id in example_sources:
                    if unit_id not in by_id:
                        errors.append(f"ejemplo cita fuente inexistente en {sid}: {unit_id}")
                    elif f":{topic_id}" not in unit_id:
                        errors.append(f"ejemplo cita fuente externa como propia en {sid}: {unit_id}")
            for unit_id in block.get("unidades_fuente", []):
                if unit_id not in by_id:
                    errors.append(f"bloque cita fuente inexistente en {sid}: {unit_id}")

    expected = substantive_ids(topic_id)
    if used_sources != expected:
        errors.append({
            "faltantes": sorted(expected - used_sources),
            "externas_o_incorrectas": sorted(used_sources - expected),
        })

    expected_pages = {
        page
        for unit_id in expected
        for page in by_id[unit_id]["paginas_pdf"]
    }
    actual_pages = sorted({page for unit in descendants(topic_id) for page in unit["paginas_pdf"]})
    if actual_pages != sorted(expected_pages):
        errors.append("páginas derivadas inconsistentes")
    if NUMERAL_CITATION.search(path.read_text(encoding="utf-8")):
        errors.append("contiene cita parentética (numeral x)")
    return content, errors


contents = {}
all_errors: dict[str, list[str]] = {}
for topic_id, settings in TOPICS.items():
    contents[topic_id], all_errors[topic_id] = validate_content(topic_id, settings)

check("fuentes_canonicas_intactas", len(units) == 3005 and len(base["referencias_internas"]) == 186,
      {"unidades": len(units), "referencias_internas": len(base["referencias_internas"])})
check("respaldo_lote_14_disponible", BACKUP.is_dir() and BACKUP_MANIFEST.is_file(),
      {"respaldo": str(BACKUP), "manifiesto": str(BACKUP_MANIFEST)})
manifest = read_json(BACKUP_MANIFEST) if BACKUP_MANIFEST.is_file() else {"archivos": 0, "entradas": []}
check("manifiesto_respaldo_coherente", manifest.get("archivos") == len(manifest.get("entradas", [])) and manifest.get("archivos", 0) > 0,
      {"archivos_manifestados": manifest.get("archivos", 0)})

preserved = []
for name in PREVIOUS_EDITORIAL:
    current = CONTENT / name
    previous = BACKUP / "contenido" / "normativa_guiada" / name
    preserved.append(file_exists(current) and file_exists(previous) and sha256(current) == sha256(previous))
check("treinta_y_cinco_contenidos_anteriores_preservados", all(preserved),
      {"archivos": len(PREVIOUS_EDITORIAL), "iguales": sum(preserved)})

for topic_id, settings in TOPICS.items():
    selected = descendants(topic_id)
    types = dict(Counter(unit["tipo"] for unit in selected))
    check(f"{topic_id}_inventario_oficial", len(selected) == settings["unidades"] and types == settings["tipos"],
          {"unidades": len(selected), "tipos": types})
    check(f"{topic_id}_estructura_y_trazabilidad", not all_errors[topic_id],
          {"errores": all_errors[topic_id], "fuentes": len(substantive_ids(topic_id))})

section_counts = {topic_id: len(contents[topic_id]["secciones"]) for topic_id in TOPICS}
example_counts = {
    topic_id: sum(
        1
        for section in contents[topic_id]["secciones"]
        for block in section["bloques"]
        if block["tipo"] == "ejemplo"
    )
    for topic_id in TOPICS
}
check("estructura_editorial_esperada",
      section_counts == {topic_id: value["secciones"] for topic_id, value in TOPICS.items()}
      and example_counts == {topic_id: value["ejemplos"] for topic_id, value in TOPICS.items()},
      {"secciones": section_counts, "ejemplos": example_counts})

mapa = read_json(CONTENT / "mapa_temas.json")
coverage = mapa["cobertura"]
topic_map = {topic["tema_id"]: topic for topic in mapa["temas"]}
check("mapa_lote_14", coverage["materias_detalladas"] == 41 and coverage["acapites_explicacion_pendiente"] == 3,
      {"materias_detalladas": coverage["materias_detalladas"], "pendientes": coverage["acapites_explicacion_pendiente"]})
check("estados_nuevos_en_mapa", all(topic_map[topic_id]["estado_explicacion"] == "explicacion_detallada" for topic_id in TOPICS),
      {topic_id: topic_map.get(topic_id, {}).get("estado_explicacion") for topic_id in TOPICS})

payload = read_json(APP / "data" / "normativa_guiada.json")
page_errors = []
for topic_id in TOPICS:
    for section in payload["materias"][topic_id]["secciones"]:
        expected_pages = sorted({
            page
            for unit_id in section["unidades_fuente"]
            if unit_id in by_id
            for page in by_id[unit_id]["paginas_pdf"]
        })
        if section["paginas_pdf"] != expected_pages:
            page_errors.append(f"{topic_id}/{section['seccion_id']}")
check("paginas_derivadas_en_paquete", not page_errors, {"errores": page_errors})

search_destinations = {(item["tema_id"], item["seccion_id"]) for item in payload["busqueda_editorial"]}
missing_search = [
    f"{topic_id}/{section['seccion_id']}"
    for topic_id, content in contents.items()
    for section in content["secciones"]
    if (topic_id, section["seccion_id"]) not in search_destinations
]
check("indice_editorial_lote_14", not missing_search,
      {"entradas_busqueda": len(payload["busqueda_editorial"]), "faltantes": missing_search})

matrix = read_json(CONTROLS / "matriz_contenido_normativa_guiada.json")
matrix_rows = {row["tema_id"]: row for row in matrix["materias"]}
check("matriz_lote_14", all(matrix_rows[topic_id]["estado_explicacion"] == "explicacion_detallada" for topic_id in TOPICS),
      {topic_id: matrix_rows.get(topic_id, {}).get("estado_explicacion") for topic_id in TOPICS})

embedded_line = next((line for line in (APP / "js" / "data.js").read_text(encoding="utf-8").splitlines() if line.startswith("window.DATA_normativa_guiada = ")), None)
embedded = json.loads(embedded_line[len("window.DATA_normativa_guiada = "):-1]) if embedded_line else None
check("paquete_offline_actualizado", embedded == payload and "window.DATA_descargas = " in (APP / "js" / "data.js").read_text(encoding="utf-8"),
      {"data_js_bytes": (APP / "js" / "data.js").stat().st_size, "identico": embedded == payload})

text_values = []
def collect_text(value):
    if isinstance(value, dict):
        for item in value.values():
            collect_text(item)
    elif isinstance(value, list):
        for item in value:
            collect_text(item)
    elif isinstance(value, str):
        text_values.append(value)
for content in contents.values():
    collect_text(content)
def example_is_marked(block: dict) -> bool:
    values = [block.get("titulo", ""), block.get("resultado", ""), *block.get("supuestos", []), *block.get("desarrollo", [])]
    return any("hipotético" in str(value).lower() for value in values)

example_marked = all(
    example_is_marked(block)
    for content in contents.values()
    for section in content["secciones"]
    for block in section["bloques"]
    if block["tipo"] == "ejemplo"
)
check("convencion_editorial_lote_14", not NUMERAL_CITATION.search("\n".join(text_values)) and example_marked,
      {"textos": len(text_values), "ejemplos_rotulados": example_marked})

failed = [item for item in results if item["resultado"] == "fallido"]
report = {
    "estado": "lote_14_capitulo_iii_estados_2_operativo" if not failed else "controles_pendientes_o_fallidos",
    "resultado_general": "superado" if not failed else "fallido",
    "materias": {topic_id: {"archivo": settings["archivo"], "unidades": settings["unidades"], "sustantivas": settings["sustantivas"], "secciones": settings["secciones"], "ejemplos": settings["ejemplos"]} for topic_id, settings in TOPICS.items()},
    "cobertura": coverage,
    "controles": results,
    "limitaciones": [
        "Control dirigido del lote 14; no repite la batería completa de navegador ya superada para el lector.",
        "Las explicaciones son materiales editoriales trazados a la Resolución integrada; no constituyen validación jurídica independiente.",
        "Las materias del lote usan exclusivamente unidades canónicas propias como fuente principal; las relaciones externas quedan separadas.",
        "Combinación de Entidades, Reglas de Operatoria Contable y Glosario Normativo permanecen como acápites pendientes de explicación detallada.",
    ],
}
(CONTROLS / "lote_14_capitulo_iii_estados_2.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"estado": report["estado"], "controles": len(results), "fallidos": len(failed)}, ensure_ascii=False))
raise SystemExit(0 if not failed else 1)
