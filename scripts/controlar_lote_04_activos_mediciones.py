#!/usr/bin/env python3
"""Controles editoriales, estructurales y de preservación del lote 04.

Valida las nueve materias editoriales contra el subconjunto JSON Schema usado
por el proyecto, las 156 unidades del lote, su trazabilidad, la separación de
los ejemplos oficiales, el empaquetado offline y dos generaciones idénticas.
No exige la dependencia externa jsonschema.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
WORKSPACE = APP.parent
CONTROLS = APP / "controles"
CONTENT = APP / "contenido" / "normativa_guiada"
CANONICAL = WORKSPACE / "trabajo_reconstruccion" / "01_normativa" / "datos"
BACKUP = WORKSPACE / "trabajo_reconstruccion" / "_historico" / "aplicacion_local_2026-11-29_pre_10_activos_mediciones"
PRE_MANIFEST = CONTROLS / "pre_10_activos_mediciones_hashes.json"
REPORT = CONTROLS / "lote_04_activos_mediciones_especificas.json"
BROWSER_REPORT = CONTROLS / "navegador_lote_04_activos_mediciones.json"
REGRESSION_REPORT = CONTROLS / "regresiones_lote_04_activos_mediciones.json"
PILOTS = {"errores", "estimaciones-contables", "politicas-contables"}
PREVIOUS = PILOTS | {"marco-conceptual", "instrumentos-financieros", "bienes-de-uso"}
LOT_TOPICS = {
    "existencias": {
        "archivo": "existencias.json", "unidades": 59, "paginas": [51, 52, 53, 54],
        "tipos": {"acapite": 1, "seccion": 8, "numeral": 30, "letra": 20},
        "secciones_editoriales": 8, "ejemplos": 1, "sustantivas": 50,
    },
    "propiedades-de-inversion": {
        "archivo": "propiedades_de_inversion.json", "unidades": 61, "paginas": [78, 79, 80, 81],
        "tipos": {"acapite": 1, "seccion": 11, "numeral": 31, "letra": 17, "nota_al_pie": 1},
        "secciones_editoriales": 11, "ejemplos": 2, "sustantivas": 49,
    },
    "costo-de-estudios-proyectos-y-programas-de-inversion": {
        "archivo": "costo_estudios_proyectos_programas_inversion.json", "unidades": 36, "paginas": [82, 83, 84],
        "tipos": {"acapite": 1, "seccion": 6, "numeral": 24, "letra": 5},
        "secciones_editoriales": 6, "ejemplos": 1, "sustantivas": 29,
    },
}
DETAILED = PREVIOUS | set(LOT_TOPICS)
PREVIOUS_FILES = [
    "errores.json", "estimaciones_contables.json", "politicas_contables.json",
    "marco_conceptual.json", "instrumentos_financieros.json", "bienes_de_uso.json",
]
ALL_FILES = PREVIOUS_FILES + [settings["archivo"] for settings in LOT_TOPICS.values()]
CANONICAL_HASHES = {
    "base_estructurada.json": "84852d16ebb7b2344352f1e7e9413dcad6b280b700dd2f246f807ad3d8c33a77",
    "marcadores_pdf.json": "87c74adfe17a3b6e3cc849ef871ed1d7bc03337192e8ff7845a77ab9ccec1c5e",
    "referencias_internas.jsonl": "03eda4bc67c86f09af211ef55cd2bf83b9fb856e4ebe36693abe075d669edd50",
}
ALLOWED_CHANGED = {
    "LEEME.md", "scripts/generar_normativa_guiada.py", "js/data.js",
    "contenido/normativa_guiada/mapa_temas.json",
    "controles/matriz_contenido_normativa_guiada.json", "data/normativa_guiada.json",
}
ALLOWED_NEW_FILES = {
    "contenido/normativa_guiada/existencias.json",
    "contenido/normativa_guiada/propiedades_de_inversion.json",
    "contenido/normativa_guiada/costo_estudios_proyectos_programas_inversion.json",
    "scripts/controlar_lote_04_activos_mediciones.py",
    "scripts/probar_lote_04_activos_mediciones.js",
}
EXPECTED_COVERAGE = {
    "paginas": 234, "unidades": 3005, "definiciones_glosario": 120,
    "referencias": 186, "referencias_internas": 169, "referencias_externas": 17,
    "acapites": 44, "materias_piloto": 3, "materias_detalladas": 9,
    "acapites_explicacion_pendiente": 35,
}
P = "cgr-resolucion-1-2026"
NOTE3 = f"{P}:nota:3"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def files_under(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("*") if path.is_file())


results = []


def check(identifier: str, condition: bool, detail) -> None:
    results.append({"id": identifier, "resultado": "superado" if condition else "fallido", "detalle": detail})
    print(f"[{'ok' if condition else 'FALLO'}] {identifier}")


def validate_schema(instance, schema, root_schema, location, errors):
    if "$ref" in schema:
        reference = schema["$ref"]
        if not reference.startswith("#/"):
            errors.append(f"{location}: referencia no local no admitida {reference}")
            return
        target = root_schema
        for token in reference[2:].split("/"):
            target = target[token.replace("~1", "/").replace("~0", "~")]
        validate_schema(instance, target, root_schema, location, errors)
        return
    expected_type = schema.get("type")
    type_checks = {
        "object": lambda value: isinstance(value, dict),
        "array": lambda value: isinstance(value, list),
        "string": lambda value: isinstance(value, str),
        "number": lambda value: isinstance(value, (int, float)) and not isinstance(value, bool),
        "integer": lambda value: isinstance(value, int) and not isinstance(value, bool),
        "boolean": lambda value: isinstance(value, bool),
        "null": lambda value: value is None,
    }
    if expected_type and not type_checks[expected_type](instance):
        errors.append(f"{location}: tipo esperado {expected_type}")
        return
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{location}: valor fuera de enum {schema['enum']}")
    if isinstance(instance, str):
        if len(instance) < schema.get("minLength", 0):
            errors.append(f"{location}: longitud menor que minLength")
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            errors.append(f"{location}: no cumple pattern {schema['pattern']}")
    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                errors.append(f"{location}: falta propiedad requerida {key}")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in instance:
                if key not in properties:
                    errors.append(f"{location}: propiedad adicional {key}")
        for key, child in instance.items():
            if key in properties:
                validate_schema(child, properties[key], root_schema, f"{location}/{key}", errors)
    if isinstance(instance, list):
        if len(instance) < schema.get("minItems", 0):
            errors.append(f"{location}: menos elementos que minItems")
        if schema.get("uniqueItems"):
            serialized = [json.dumps(item, ensure_ascii=False, sort_keys=True) for item in instance]
            if len(serialized) != len(set(serialized)):
                errors.append(f"{location}: elementos no únicos")
        if "items" in schema:
            for index, item in enumerate(instance):
                validate_schema(item, schema["items"], root_schema, f"{location}/{index}", errors)


# Precondición, respaldo y hashes iniciales.
pre = read_json(PRE_MANIFEST) if PRE_MANIFEST.is_file() else {}
lote03 = read_json(CONTROLS / "lote_03_bienes_de_uso.json") if (CONTROLS / "lote_03_bienes_de_uso.json").is_file() else {}
pre03 = pre.get("precondicion_lote_03", {})
check("precondicion_lote_03", lote03.get("estado") == "lote_03_bienes_de_uso_operativo"
      and lote03.get("resultado_general") == "superado"
      and pre03.get("estado") == lote03.get("estado")
      and pre03.get("mapa_hash_esperado") == pre03.get("mapa_hash_actual")
      and pre03.get("materias_detalladas") == 6 and pre03.get("acapites_explicacion_pendiente") == 38
      and pre03.get("procesos_concurrentes_detectados") is False,
      {"estado": lote03.get("estado"), "precondicion_registrada": pre03})
backup_files = files_under(BACKUP) if BACKUP.is_dir() else []
backup_bytes = sum(path.stat().st_size for path in backup_files)
check("respaldo_previo_utilizable", BACKUP.is_dir() and len(backup_files) == 191 and backup_bytes == 82344571
      and pre.get("respaldo", {}).get("comparacion_inicial") == "diff -qr sin diferencias",
      {"ruta": str(BACKUP), "archivos": len(backup_files), "bytes": backup_bytes})
canonical_actual = {name: sha256(CANONICAL / name) for name in CANONICAL_HASHES}
check("fuentes_canonicas_hashes", canonical_actual == CANONICAL_HASHES == pre.get("fuentes_canonicas"), canonical_actual)
editorial_expected = pre.get("editoriales_anteriores", {})
editorial_previous_actual = {name: sha256(CONTENT / name) for name in PREVIOUS_FILES}
check("seis_editoriales_anteriores_hashes", editorial_previous_actual == editorial_expected,
      {name: {"esperado": editorial_expected.get(name), "actual": editorial_previous_actual[name]} for name in PREVIOUS_FILES})
backup_editorial = {name: sha256(BACKUP / "contenido" / "normativa_guiada" / name) for name in PREVIOUS_FILES}
check("seis_editoriales_respaldo_byte_por_byte",
      all(backup_editorial[name] == editorial_expected[name] == editorial_previous_actual[name] for name in PREVIOUS_FILES),
      backup_editorial)

base = read_json(CANONICAL / "base_estructurada.json")
normativa = read_json(APP / "data" / "normativa.json")
guided = read_json(APP / "data" / "normativa_guiada.json")
mapa = guided["mapa"]
coverage = mapa["cobertura"]
units = base["unidades"]
by_id = {unit["id"]: unit for unit in units}
topics = mapa["temas"]
topic_by_id = {topic["tema_id"]: topic for topic in topics}
check("identidad_base_integrada", normativa["unidades"] == units and normativa["referencias_internas"] == base["referencias_internas"],
      "Unidades y referencias integradas idénticas a la base canónica")
check("metricas_finales_9_35", coverage == EXPECTED_COVERAGE, coverage)

assigned = [unit_id for topic in topics for unit_id in topic["unidades_oficiales"]]
check("cobertura_global_una_sola_materia", len(assigned) == 3005 and len(set(assigned)) == 3005 and set(assigned) == set(by_id),
      {"asignaciones": len(assigned), "unicas": len(set(assigned))})
pilot_states = {topic["tema_id"] for topic in topics if topic["estado_explicacion"] == "piloto_detallado"}
detailed_states = {topic["tema_id"] for topic in topics if topic["estado_explicacion"] in {"piloto_detallado", "explicacion_detallada"}}
pending_acapites = [topic["tema_id"] for topic in topics if topic["tipo_materia"] == "acapite" and topic["estado_explicacion"] == "explicacion_pendiente"]
roots_detailed = [topic["tema_id"] for topic in topics if topic["tipo_materia"] != "acapite" and topic["estado_explicacion"] != "explicacion_pendiente"]
check("estados_editoriales_y_raices", pilot_states == PILOTS and detailed_states == DETAILED
      and set(guided["materias"]) == DETAILED and len(pending_acapites) == 35 and not roots_detailed
      and all(topic_by_id[topic_id]["estado_explicacion"] == "explicacion_detallada" for topic_id in LOT_TOPICS),
      {"pilotos": sorted(pilot_states), "detalladas": sorted(detailed_states), "pendientes": len(pending_acapites), "raices_detalladas": roots_detailed})
non_detailed_sections = [topic["tema_id"] for topic in topics if topic["tema_id"] not in DETAILED and topic["secciones"]]
check("sin_desarrollo_de_otras_materias", not non_detailed_sections, non_detailed_sections)

# Composición canónica del lote.
lot_ids = set()
lot_type_totals = {}
for topic_id, settings in LOT_TOPICS.items():
    topic = topic_by_id[topic_id]
    ids = topic["unidades_oficiales"]
    topic_units = [by_id[unit_id] for unit_id in ids]
    types = {}
    for unit in topic_units:
        types[unit["tipo"]] = types.get(unit["tipo"], 0) + 1
        lot_type_totals[unit["tipo"]] = lot_type_totals.get(unit["tipo"], 0) + 1
    lot_ids.update(ids)
    check(f"unidades_tipos_paginas_{topic_id}", len(ids) == settings["unidades"] and len(set(ids)) == len(ids)
          and topic["paginas_pdf"] == settings["paginas"] and types == settings["tipos"],
          {"unidades": len(ids), "paginas": topic["paginas_pdf"], "tipos": types})
check("lote_156_unidades_y_tipos", len(lot_ids) == 156 and lot_type_totals == {
    "acapite": 3, "seccion": 25, "numeral": 85, "letra": 42, "nota_al_pie": 1,
}, {"unidades": len(lot_ids), "tipos": lot_type_totals})

# Esquema de las nueve materias y validación editorial separada.
schema = read_json(CONTENT / "esquema_contenido.json")
schema_errors = []
editorial = {}
filename_by_topic = {read_json(CONTENT / name)["tema_id"]: name for name in ALL_FILES}
for topic_id in sorted(DETAILED):
    filename = filename_by_topic[topic_id]
    editorial[topic_id] = read_json(CONTENT / filename)
    validate_schema(editorial[topic_id], schema, schema, filename, schema_errors)
check("esquema_nueve_materias", not schema_errors, {"archivos": len(editorial), "errores": schema_errors})

coverage_by_topic = {}
source_errors = []
all_examples = []
for topic_id, settings in LOT_TOPICS.items():
    content = editorial[topic_id]
    own_ids = set(topic_by_id[topic_id]["unidades_oficiales"])
    own_units = [by_id[unit_id] for unit_id in own_ids]
    substantive = {unit["id"] for unit in own_units if unit["tipo"] in {"numeral", "letra", "nota_al_pie"}}
    used_sources = set()
    topic_examples = []
    section_ids = []
    for section in content["secciones"]:
        section_ids.append(section["seccion_id"])
        sources = section["unidades_fuente"]
        used_sources.update(sources)
        if not sources or any(unit_id not in own_ids for unit_id in sources):
            source_errors.append(f"{topic_id}/{section['seccion_id']}: fuente principal externa")
        packaged_section = next((item for item in guided["materias"][topic_id]["secciones"] if item["seccion_id"] == section["seccion_id"]), None)
        expected_pages = sorted({page for unit_id in sources for page in by_id[unit_id]["paginas_pdf"]})
        if not packaged_section or packaged_section["paginas_pdf"] != expected_pages:
            source_errors.append(f"{topic_id}/{section['seccion_id']}: páginas derivadas discrepantes")
        if section.get("estado_revision_editorial") != "revisado_contra_unidades_fuente":
            source_errors.append(f"{topic_id}/{section['seccion_id']}: estado de revisión inesperado")
        for relation in section.get("relaciones", []):
            if relation["unidad_id"] not in by_id or mapa["unidad_a_tema"].get(relation["unidad_id"]) != relation["tema_id"]:
                source_errors.append(f"{topic_id}/{section['seccion_id']}: relación externa inválida")
        for block in section["bloques"]:
            for unit_id in block.get("unidades_fuente", []):
                used_sources.add(unit_id)
                if unit_id not in own_ids:
                    source_errors.append(f"{topic_id}/{section['seccion_id']}: fuente de bloque externa")
            if block["tipo"] == "ejemplo":
                topic_examples.append((section["seccion_id"], block))
                all_examples.append((topic_id, section["seccion_id"], block))
                label = json.dumps([block.get("titulo", ""), *block.get("supuestos", []), block.get("resultado", "")], ensure_ascii=False).lower()
                if not block.get("unidades_fuente") or not block.get("desarrollo") or not block.get("resultado") \
                        or "hipotétic" not in label or not any("pregunta" in item.lower() for item in block.get("supuestos", [])) \
                        or "ilustrativ" not in label:
                    source_errors.append(f"{topic_id}/{section['seccion_id']}: ejemplo sin rótulo, pregunta, fuentes o conclusión")
    if content.get("estado_revision_editorial") != "lote_04_editorial_completo_sin_validacion_juridica":
        source_errors.append(f"{topic_id}: estado editorial general inesperado")
    if len(section_ids) != len(set(section_ids)):
        source_errors.append(f"{topic_id}: secciones duplicadas")
    if used_sources != substantive:
        source_errors.append(f"{topic_id}: cobertura incompleta o externa")
    if len(content["secciones"]) != settings["secciones_editoriales"] or len(topic_examples) != settings["ejemplos"]:
        source_errors.append(f"{topic_id}: cantidad de secciones o ejemplos discrepante")
    coverage_by_topic[topic_id] = {
        "secciones_guiadas": len(content["secciones"]), "ejemplos_hipoteticos": len(topic_examples),
        "unidades_disponibles": len(own_ids), "unidades_sustantivas": len(substantive),
        "unidades_citadas": len(used_sources), "unidades_faltantes": sorted(substantive - used_sources),
        "relaciones": sum(len(section.get("relaciones", [])) for section in content["secciones"]),
        "paginas": topic_by_id[topic_id]["paginas_pdf"],
    }
check("fuentes_principales_relaciones_y_estados", not source_errors, {"errores": source_errors})
check("cobertura_editorial_128_unidades_sustantivas", all(item["unidades_citadas"] == item["unidades_sustantivas"] and not item["unidades_faltantes"] for item in coverage_by_topic.values())
      and sum(item["unidades_citadas"] for item in coverage_by_topic.values()) == 128, coverage_by_topic)
check("cuatro_ejemplos_pedagogicos_distribuidos", len(all_examples) == 4 and [coverage_by_topic[t]["ejemplos_hipoteticos"] for t in LOT_TOPICS] == [1, 2, 1],
      {"total": len(all_examples), "ubicaciones": [f"{t}/{s}" for t, s, _ in all_examples]})

# Nota 3, ejemplos oficiales y delimitaciones específicas.
note = by_id.get(NOTE3, {})
pi = editorial["propiedades-de-inversion"]
pi_note_section = next((section for section in pi["secciones"] if section["seccion_id"] == "pi-deterioro"), {})
check("nota_3_tipo_ubicacion_y_fuente", note.get("tipo") == "nota_al_pie"
      and note.get("padre_id") == f"{P}:acapite:propiedades-de-inversion" and note.get("paginas_pdf") == [80]
      and NOTE3 in pi_note_section.get("unidades_fuente", [])
      and "no están sujetas a la aplicación de deterioro" in note.get("texto_extraido", "")
      and "nota al pie 3" in json.dumps(pi_note_section, ensure_ascii=False).lower(),
      {"id": NOTE3, "tipo": note.get("tipo"), "padre": note.get("padre_id"), "paginas": note.get("paginas_pdf")})
official_section = next((section for section in pi["secciones"] if section["seccion_id"] == "pi-ejemplos-oficiales"), {})
official_sources = {f"{P}:numeral:propiedades-de-inversion:24", *(f"{P}:letra:propiedades-de-inversion:24:{letter}" for letter in "abc")}
check("ejemplos_oficiales_separados", bool(official_section) and set(official_section.get("unidades_fuente", [])) == official_sources
      and all(block["tipo"] != "ejemplo" for block in official_section.get("bloques", []))
      and "ejemplos oficiales" in json.dumps(official_section, ensure_ascii=False).lower()
      and not any(section_id == "pi-ejemplos-oficiales" for _, section_id, _ in all_examples),
      {"fuentes": sorted(official_sources), "bloques": [block["tipo"] for block in official_section.get("bloques", [])]})
ce = editorial["costo-de-estudios-proyectos-y-programas-de-inversion"]
ce_text = json.dumps(ce, ensure_ascii=False).lower()
check("programas_limitados_gobierno_central", len(ce["secciones"]) == 6
      and any(section["seccion_id"] == "ce-programas-gobierno-central" and "aplica al gobierno central" in section["titulo"].lower() for section in ce["secciones"])
      and "no constituyen un tratamiento municipal general" in ce_text
      and not any(section["seccion_id"] in {"ce-depreciacion", "ce-deterioro", "ce-informacion-revelar"} for section in ce["secciones"]),
      "La limitación al Gobierno Central es visible y no se añaden secciones de plantilla")
anticipos = next((section for section in ce["secciones"] if section["seccion_id"] == "ce-anticipos-contratistas"), {})
check("anticipos_contratistas_no_confundidos", len(anticipos.get("unidades_fuente", [])) == 2
      and "anticipos de fondos" in json.dumps(anticipos, ensure_ascii=False).lower()
      and any(relation["tema_id"] == "anticipos-de-fondos" for relation in anticipos.get("relaciones", []))
      and "reajustabilidad" in json.dumps(anticipos, ensure_ascii=False).lower(),
      "Los numerales 22 y 23 se explican con relación separada a Anticipos de Fondos")
pi_reveal = next((section for section in pi["secciones"] if section["seccion_id"] == "pi-informacion-revelar"), {})
expected_reveal = {unit["id"] for unit in by_id.values()
                   if unit["tipo"] in {"numeral", "letra"} and unit["id"].startswith(f"{P}:")
                   and unit["id"] in lot_ids and unit["id"] in set(topic_by_id["propiedades-de-inversion"]["unidades_oficiales"])
                   and ((unit["tipo"] == "numeral" and 25 <= int(unit["id"].rsplit(":", 1)[-1]) <= 30)
                        or (unit["tipo"] == "letra" and (":28:" in unit["id"] or ":30:" in unit["id"])))}
check("propiedades_revelar_16_unidades", set(pi_reveal.get("unidades_fuente", [])) == expected_reveal and len(expected_reveal) == 16,
      {"esperadas": len(expected_reveal), "citadas": len(pi_reveal.get("unidades_fuente", []))})

search_errors = []
for item in guided["busqueda_editorial"]:
    if item["tema_id"] not in DETAILED or item["tipo"] not in {"explicacion", "ejemplo"}:
        search_errors.append(item["id"])
    if item["seccion_id"] not in {section["seccion_id"] for section in guided["materias"].get(item["tema_id"], {}).get("secciones", [])}:
        search_errors.append(item["id"])
check("indice_editorial_destinos", not search_errors and len(guided["busqueda_editorial"]) == 96,
      {"entradas": len(guided["busqueda_editorial"]), "errores": search_errors})

data_js = (APP / "js" / "data.js").read_text(encoding="utf-8")
def embedded(name):
    prefix = f"window.DATA_{name} = "
    line = next((line for line in data_js.splitlines() if line.startswith(prefix)), None)
    return json.loads(line[len(prefix):-1]) if line else None
check("empaquetado_offline", embedded("normativa_guiada") == guided and embedded("normativa") == normativa and embedded("descargas") is not None,
      "Normativa, Normativa guiada y descargas reproducidas en js/data.js")
new_editorial_text = json.dumps({topic: editorial[topic] for topic in LOT_TOPICS}, ensure_ascii=False)
check("sin_fuentes_o_recursos_remotos_nuevos", "http://" not in new_editorial_text and "https://" not in new_editorial_text,
      "El contenido editorial nuevo no incorpora URL ni fuentes externas")

# Preservación exhaustiva frente al respaldo, con excepciones acotadas al lote.
current_files = files_under(APP)
current_relative = {path.relative_to(APP).as_posix() for path in current_files}
backup_relative = {path.relative_to(BACKUP).as_posix() for path in backup_files}
changed_allowed = []
unexpected_changes = []
for relative in sorted(backup_relative & current_relative):
    if sha256(APP / relative) != sha256(BACKUP / relative):
        if relative in ALLOWED_CHANGED or relative.startswith("controles/"):
            changed_allowed.append(relative)
        else:
            unexpected_changes.append(relative)
missing = sorted(backup_relative - current_relative)
new_files = sorted(current_relative - backup_relative)
unexpected_new = [relative for relative in new_files if relative not in ALLOWED_NEW_FILES and not relative.startswith("controles/")]
check("preservacion_frente_respaldo", not unexpected_changes and not missing and not unexpected_new,
      {"modificados_del_lote": changed_allowed, "cambios_no_permitidos": unexpected_changes, "eliminados": missing, "nuevos_no_permitidos": unexpected_new})
module_files = ["index.html", "app.html", "js/cuentas.js", "js/app.js", "servidor.mjs"]
module_files += sorted(f"js/modules/{path.name}" for path in (BACKUP / "js" / "modules").glob("*.js"))
check("modulos_criticos_byte_por_byte", all(sha256(APP / relative) == sha256(BACKUP / relative) for relative in module_files),
      {"archivos": module_files, "nota": "Entrada, shell, cuentas, servidor y módulos JS sin cambios"})

js_files = [APP / "js" / "app.js", *sorted((APP / "js" / "modules").glob("*.js")), APP / "scripts" / "probar_lote_04_activos_mediciones.js"]
node = shutil.which("node") or shutil.which("node.exe")
syntax_errors = []
for path in js_files:
    completed = subprocess.run([node, "--check", str(path)], capture_output=True, text=True) if node else None
    if completed is None or completed.returncode:
        syntax_errors.append({"archivo": path.name, "error": completed.stderr.strip() if completed else "Node no disponible"})
check("sintaxis_javascript", not syntax_errors, {"archivos": len(js_files), "errores": syntax_errors})
normativa_source = (APP / "js" / "modules" / "normativa.js").read_text(encoding="utf-8")
check("contadores_derivados_y_estados_compatibles", "counts.materias_detalladas" in normativa_source
      and "explicacion_detallada" in normativa_source and "piloto_detallado" in normativa_source
      and "Caso hipotético e ilustrativo" in normativa_source,
      "Contadores desde mapa; estados y rótulo hipotético procesados genéricamente")

# Dos generaciones completas consecutivas con hashes idénticos.
repeat_files = [
    APP / "data" / "normativa.json", APP / "data" / "normativa_search_index.json",
    APP / "data" / "normativa_guiada.json", CONTENT / "mapa_temas.json",
    CONTROLS / "matriz_contenido_normativa_guiada.json", APP / "js" / "data.js",
]
repeat_error = None
first = second = {}
try:
    subprocess.run([sys.executable, str(APP / "scripts" / "generar_datos.py")], check=True, capture_output=True, text=True, timeout=240)
    first = {path.relative_to(APP).as_posix(): sha256(path) for path in repeat_files}
    subprocess.run([sys.executable, str(APP / "scripts" / "generar_datos.py")], check=True, capture_output=True, text=True, timeout=240)
    second = {path.relative_to(APP).as_posix(): sha256(path) for path in repeat_files}
    repeat_ok = first == second
except Exception as error:
    repeat_ok = False
    repeat_error = str(error)
check("generacion_completa_repetible", repeat_ok, {"identica": repeat_ok, "error": repeat_error, "primera": first, "segunda": second})
all_editorial_actual = {name: sha256(CONTENT / name) for name in ALL_FILES}
check("hashes_despues_de_regenerar", {name: sha256(CANONICAL / name) for name in CANONICAL_HASHES} == CANONICAL_HASHES
      and all(sha256(CONTENT / name) == editorial_previous_actual[name] for name in PREVIOUS_FILES),
      "Fuentes canónicas y seis editoriales anteriores permanecen invariables tras dos generaciones")

# Evidencias de navegador y regresiones. Los controles 7A/7B no se repiten por
# sus métricas históricas hardcodeadas; se conservan sus informes y se ejecutan
# las regresiones aplicables documentadas para este lote.
browser = read_json(BROWSER_REPORT) if BROWSER_REPORT.is_file() else None
regressions = read_json(REGRESSION_REPORT) if REGRESSION_REPORT.is_file() else None
browser_ok = bool(browser and browser.get("resultado_general") == "superado" and browser.get("fallidos") == 0)
regressions_ok = bool(regressions and regressions.get("resultado_general") == "superado")
anexo_7a = read_json(CONTROLS / "anexo_7a_mapa_y_lectura_oficial.json") if (CONTROLS / "anexo_7a_mapa_y_lectura_oficial.json").is_file() else {}
anexo_7b = read_json(CONTROLS / "anexo_7b_lector_y_secciones.json") if (CONTROLS / "anexo_7b_lector_y_secciones.json").is_file() else {}
check("pruebas_navegador_superadas", browser_ok,
      {"resultado": browser.get("resultado_general") if browser else "pendiente", "pruebas": browser.get("total") if browser else 0})
check("regresiones_superadas", regressions_ok, {"resultado": regressions.get("resultado_general") if regressions else "pendiente"})
check("anexos_7a_7b_conservados", anexo_7a.get("estado") == "anexo_7a_mapa_y_lectura_oficial_operativo"
      and anexo_7b.get("estado") == "anexo_7b_lector_y_secciones_operativo",
      {"anexo_7a": anexo_7a.get("estado"), "anexo_7b": anexo_7b.get("estado"),
       "nota": "Informes vigentes; sus scripts no se reejecutan porque hardcodean métricas 4/40 anteriores a los lotes editoriales."})

metricas_iniciales = lote03.get("metricas_finales") or {**EXPECTED_COVERAGE, "materias_detalladas": 6, "acapites_explicacion_pendiente": 38}
all_ok = all(item["resultado"] == "superado" for item in results)
report = {
    "estado": "lote_04_activos_mediciones_especificas_operativo" if all_ok else "controles_pendientes_o_fallidos",
    "resultado_general": "superado" if all_ok else "fallido",
    "lote": "04_activos_mediciones_especificas",
    "alcance": "Integración editorial independiente de Existencias, Propiedades de Inversión y Costo de Estudios, Proyectos y Programas de Inversión: 156 unidades, 25 secciones oficiales, páginas 51–54, 78–81 y 82–84; sin desarrollo de los otros 35 acápites pendientes.",
    "precondicion_lote_03": pre03,
    "respaldo": {"ruta": str(BACKUP), "archivos": len(backup_files), "bytes": backup_bytes, "disponible": BACKUP.is_dir()},
    "metricas_iniciales": metricas_iniciales,
    "metricas_finales": coverage,
    "cobertura_editorial": coverage_by_topic,
    "archivos_modificados": changed_allowed,
    "archivos_nuevos": new_files,
    "hashes_preservacion": {"fuentes_canonicas": canonical_actual, "seis_editoriales_anteriores": editorial_previous_actual},
    "controles": results,
    "repetibilidad": {"primera_generacion": first, "segunda_generacion": second, "identica": repeat_ok},
    "pruebas_navegador": browser or {"resultado_general": "pendiente"},
    "regresiones": regressions or {"resultado_general": "pendiente"},
    "comandos": [
        "python scripts/generar_datos.py",
        "node servidor.mjs --host 127.0.0.1 --port 7319",
        "node scripts/probar_lote_04_activos_mediciones.js",
        "python scripts/controlar_lote_04_activos_mediciones.py",
        "Las regresiones y sus comandos se detallan en controles/regresiones_lote_04_activos_mediciones.json",
    ],
    "capturas": "controles/visuales_10/",
    "pendientes_y_limites": [
        "La explicación detallada cubre nueve materias; 35 acápites permanecen con explicación pendiente.",
        "Los controles de los Anexos 7A y 7B no se reejecutaron porque hardcodean las métricas 4/40 anteriores a los lotes editoriales; su conservación se acredita con informes vigentes y pruebas de este lote.",
        "El control legado scripts/probar_offline.py no se marca como superado: conserva la expectativa obsoleta js/data.js?v=3; el offline se verifica con offline_4A y las rutas file:// del lote 04.",
        "El contenido pedagógico y los cuatro ejemplos hipotéticos no son texto oficial ni interpretación de la CGR; los tres ejemplos del numeral 24 de Propiedades de Inversión son oficiales.",
        "Los controles son técnicos y de trazabilidad editorial; no constituyen validación jurídica independiente ni validación por la CGR.",
        "Las remisiones a otras normas no desarrollan sus procedimientos ni completan vacíos con fuentes externas.",
        "Procedimientos no fue actualizado con el Manual 2026, límite preexistente y ajeno a este lote.",
        "No se realizó publicación ni despliegue productivo.",
    ],
}
REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"resultado": report["resultado_general"], "controles": len(results), "fallidos": sum(item["resultado"] == "fallido" for item in results), "informe": str(REPORT)}, ensure_ascii=False))
raise SystemExit(0 if all_ok else 1)
