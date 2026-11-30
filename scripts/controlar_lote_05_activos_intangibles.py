#!/usr/bin/env python3
"""Controles editoriales, estructurales, funcionales y de preservación del lote 05.

Valida Activos Intangibles y las diez materias detalladas contra el subconjunto
JSON Schema usado por el proyecto, las 160 unidades oficiales, las 138 fuentes
sustantivas, los cuatro casos, el empaquetado offline y dos generaciones
idénticas. No exige la dependencia externa jsonschema.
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
BACKUP = WORKSPACE / "trabajo_reconstruccion" / "_historico" / "aplicacion_local_2026-11-29_pre_11_activos_intangibles"
PRE_MANIFEST = CONTROLS / "pre_11_activos_intangibles_hashes.json"
REPORT = CONTROLS / "lote_05_activos_intangibles.json"
BROWSER_REPORT = CONTROLS / "navegador_lote_05_activos_intangibles.json"
REGRESSION_REPORT = CONTROLS / "regresiones_lote_05_activos_intangibles.json"
TOPIC = "activos-intangibles"
P = "cgr-resolucion-1-2026"
PILOTS = {"errores", "estimaciones-contables", "politicas-contables"}
PREVIOUS = PILOTS | {
    "marco-conceptual", "instrumentos-financieros", "bienes-de-uso",
    "existencias", "propiedades-de-inversion",
    "costo-de-estudios-proyectos-y-programas-de-inversion",
}
DETAILED = PREVIOUS | {TOPIC}
PREVIOUS_FILES = [
    "errores.json", "estimaciones_contables.json", "politicas_contables.json",
    "marco_conceptual.json", "instrumentos_financieros.json", "bienes_de_uso.json",
    "existencias.json", "propiedades_de_inversion.json",
    "costo_estudios_proyectos_programas_inversion.json",
]
ALL_FILES = PREVIOUS_FILES + ["activos_intangibles.json"]
CANONICAL_HASHES = {
    "base_estructurada.json": "84852d16ebb7b2344352f1e7e9413dcad6b280b700dd2f246f807ad3d8c33a77",
    "marcadores_pdf.json": "87c74adfe17a3b6e3cc849ef871ed1d7bc03337192e8ff7845a77ab9ccec1c5e",
    "referencias_internas.jsonl": "03eda4bc67c86f09af211ef55cd2bf83b9fb856e4ebe36693abe075d669edd50",
}
EXPECTED_TYPES = {
    "acapite": 1, "seccion": 21, "numeral": 77, "letra": 54,
    "parrafo": 1, "numeral_romano": 6,
}
EXPECTED_COVERAGE = {
    "paginas": 234, "unidades": 3005, "definiciones_glosario": 120,
    "referencias": 186, "referencias_internas": 169, "referencias_externas": 17,
    "acapites": 44, "materias_piloto": 3, "materias_detalladas": 10,
    "acapites_explicacion_pendiente": 34,
}
EXPECTED_SECTIONS = [
    "ai-alcance-y-concepto", "ai-control-y-reconocimiento",
    "ai-adquisicion-y-generacion-interna", "ai-valorizacion-inicial",
    "ai-erogaciones-capitalizables", "ai-valorizacion-posterior-y-amortizacion",
    "ai-deterioro-y-disminuciones", "ai-sistemas-y-licencias", "ai-sitios-web",
    "ai-patentes-autor-y-agua", "ai-informacion-a-revelar", "ai-referencia",
]
EXAMPLE_SECTIONS = {
    "ai-adquisicion-y-generacion-interna", "ai-valorizacion-inicial",
    "ai-deterioro-y-disminuciones", "ai-sitios-web",
}
ALLOWED_CHANGED = {
    "LEEME.md", "scripts/generar_normativa_guiada.py", "js/data.js",
    "contenido/normativa_guiada/mapa_temas.json",
    "controles/matriz_contenido_normativa_guiada.json", "data/normativa_guiada.json",
}
ALLOWED_NEW_FILES = {
    "contenido/normativa_guiada/activos_intangibles.json",
    "scripts/controlar_lote_05_activos_intangibles.py",
    "scripts/probar_lote_05_activos_intangibles.js",
}
ID = {
    "root": f"{P}:acapite:{TOPIC}",
    "generacion": f"{P}:seccion:{TOPIC}:activos-intangibles-generados-internamente",
    "info": f"{P}:seccion:{TOPIC}:informacion-a-revelar",
    "parrafo": f"{P}:parrafo:{TOPIC}:001",
    "valorizacion": f"{P}:seccion:{TOPIC}:valorizacion-inicial",
    "principales": f"{P}:seccion:{TOPIC}:principales-tipos-de-intangibles",
    "n57": f"{P}:numeral:{TOPIC}:57",
}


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
lote04_path = CONTROLS / "lote_04_activos_mediciones_especificas.json"
lote04 = read_json(lote04_path) if lote04_path.is_file() else {}
pre_initial = pre.get("hashes_aplicacion_inicial", {})
pre04_metrics = lote04.get("metricas_finales", {})
check("precondicion_lote_04", lote04.get("estado") == "lote_04_activos_mediciones_especificas_operativo"
      and lote04.get("resultado_general") == "superado"
      and pre04_metrics.get("materias_detalladas") == 9
      and pre04_metrics.get("acapites_explicacion_pendiente") == 35
      and pre04_metrics.get("materias_piloto") == 3
      and pre_initial.get("controles/lote_04_activos_mediciones_especificas.json") == sha256(lote04_path),
      {"estado": lote04.get("estado"), "metricas": pre04_metrics,
       "hash_inicial_coincide": pre_initial.get("controles/lote_04_activos_mediciones_especificas.json") == sha256(lote04_path)})
backup_files = files_under(BACKUP) if BACKUP.is_dir() else []
backup_bytes = sum(path.stat().st_size for path in backup_files)
check("respaldo_previo_utilizable", BACKUP.is_dir() and len(backup_files) == 210 and backup_bytes == 84111445
      and pre.get("respaldo_verificado_byte_por_byte") is True and pre.get("archivos") == 210
      and pre.get("bytes") == 84111445,
      {"ruta": str(BACKUP), "archivos": len(backup_files), "bytes": backup_bytes,
       "comparacion_inicial": pre.get("respaldo_verificado_byte_por_byte")})
canonical_actual = {name: sha256(CANONICAL / name) for name in CANONICAL_HASHES}
check("fuentes_canonicas_hashes", canonical_actual == CANONICAL_HASHES == pre.get("fuentes_canonicas"), canonical_actual)
editorial_expected = pre.get("nueve_editoriales_anteriores", {})
editorial_previous_actual = {name: sha256(CONTENT / name) for name in PREVIOUS_FILES}
check("nueve_editoriales_anteriores_hashes", editorial_previous_actual == editorial_expected,
      {name: {"esperado": editorial_expected.get(name), "actual": editorial_previous_actual[name]} for name in PREVIOUS_FILES})
backup_editorial = {name: sha256(BACKUP / "contenido" / "normativa_guiada" / name) for name in PREVIOUS_FILES}
check("nueve_editoriales_respaldo_byte_por_byte",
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
topic = topic_by_id[TOPIC]
topic_ids = topic["unidades_oficiales"]
topic_id_set = set(topic_ids)
topic_units = [by_id[unit_id] for unit_id in topic_ids]
substantive = {unit["id"] for unit in topic_units if unit["tipo"] in {"numeral", "letra", "parrafo", "numeral_romano"}}
check("identidad_base_integrada", normativa["unidades"] == units and normativa["referencias_internas"] == base["referencias_internas"],
      "Unidades y referencias integradas idénticas a la base canónica")
check("metricas_finales_10_34", coverage == EXPECTED_COVERAGE, coverage)
types = {}
for unit in topic_units:
    types[unit["tipo"]] = types.get(unit["tipo"], 0) + 1
check("activos_intangibles_160_unidades_composicion_paginas", len(topic_ids) == 160 and len(topic_id_set) == 160
      and topic["paginas_pdf"] == list(range(67, 78)) and types == EXPECTED_TYPES and len(substantive) == 138,
      {"unidades": len(topic_ids), "sustantivas": len(substantive), "paginas": topic["paginas_pdf"], "tipos": types})
assigned = [unit_id for item in topics for unit_id in item["unidades_oficiales"]]
check("cobertura_global_una_sola_materia", len(assigned) == 3005 and len(set(assigned)) == 3005 and set(assigned) == set(by_id),
      {"asignaciones": len(assigned), "unicas": len(set(assigned))})
pilot_states = {item["tema_id"] for item in topics if item["estado_explicacion"] == "piloto_detallado"}
detailed_states = {item["tema_id"] for item in topics if item["estado_explicacion"] in {"piloto_detallado", "explicacion_detallada"}}
pending_acapites = [item["tema_id"] for item in topics if item["tipo_materia"] == "acapite" and item["estado_explicacion"] == "explicacion_pendiente"]
roots_detailed = [item["tema_id"] for item in topics if item["tipo_materia"] != "acapite" and item["estado_explicacion"] != "explicacion_pendiente"]
check("estados_editoriales_y_raices", pilot_states == PILOTS and detailed_states == DETAILED
      and set(guided["materias"]) == DETAILED and len(pending_acapites) == 34 and not roots_detailed
      and topic["estado_explicacion"] == "explicacion_detallada",
      {"pilotos": sorted(pilot_states), "detalladas": sorted(detailed_states), "pendientes": len(pending_acapites), "raices_detalladas": roots_detailed})
non_detailed_sections = [item["tema_id"] for item in topics if item["tema_id"] not in DETAILED and item["secciones"]]
check("sin_desarrollo_de_otras_materias", not non_detailed_sections, non_detailed_sections)

# Esquema de las diez materias y validación editorial del nuevo contenido.
schema = read_json(CONTENT / "esquema_contenido.json")
schema_errors = []
editorial = {}
filename_by_topic = {read_json(CONTENT / name)["tema_id"]: name for name in ALL_FILES}
for topic_id in sorted(DETAILED):
    filename = filename_by_topic[topic_id]
    editorial[topic_id] = read_json(CONTENT / filename)
    validate_schema(editorial[topic_id], schema, schema, filename, schema_errors)
check("esquema_diez_materias", not schema_errors, {"archivos": len(editorial), "errores": schema_errors})

content = editorial[TOPIC]
source_errors = []
used_sources = set()
examples = []
section_ids = []
for section in content["secciones"]:
    section_ids.append(section["seccion_id"])
    sources = section["unidades_fuente"]
    used_sources.update(sources)
    if not sources or any(unit_id not in topic_id_set for unit_id in sources):
        source_errors.append(f"{section['seccion_id']}: fuente principal externa")
    packaged_section = next((item for item in guided["materias"][TOPIC]["secciones"] if item["seccion_id"] == section["seccion_id"]), None)
    expected_pages = sorted({page for unit_id in sources for page in by_id[unit_id]["paginas_pdf"]})
    if not packaged_section or packaged_section["paginas_pdf"] != expected_pages:
        source_errors.append(f"{section['seccion_id']}: páginas derivadas discrepantes")
    if section.get("estado_revision_editorial") != "revisado_contra_unidades_fuente":
        source_errors.append(f"{section['seccion_id']}: estado de revisión inesperado")
    for relation in section.get("relaciones", []):
        if relation["unidad_id"] not in by_id or mapa["unidad_a_tema"].get(relation["unidad_id"]) != relation["tema_id"]:
            source_errors.append(f"{section['seccion_id']}: relación externa inválida")
    for block in section["bloques"]:
        for unit_id in block.get("unidades_fuente", []):
            used_sources.add(unit_id)
            if unit_id not in topic_id_set:
                source_errors.append(f"{section['seccion_id']}: fuente de bloque externa")
        if block["tipo"] == "ejemplo":
            examples.append((section["seccion_id"], block))
            label = json.dumps([block.get("titulo", ""), *block.get("supuestos", []), block.get("resultado", "")], ensure_ascii=False).lower()
            if not block.get("unidades_fuente") or not block.get("desarrollo") or not block.get("resultado") \
                    or "hipotétic" not in label or not any("pregunta" in item.lower() for item in block.get("supuestos", [])):
                source_errors.append(f"{section['seccion_id']}: ejemplo sin rótulo, pregunta, fuentes o conclusión")
if content.get("estado_revision_editorial") != "lote_05_editorial_completo_sin_validacion_juridica":
    source_errors.append("estado editorial general inesperado")
if section_ids != EXPECTED_SECTIONS or len(section_ids) != len(set(section_ids)):
    source_errors.append("índice editorial discrepante, desordenado o duplicado")
if used_sources != substantive:
    source_errors.append("cobertura incompleta o externa")
check("fuentes_principales_relaciones_y_estados", not source_errors, {"errores": source_errors})
check("cobertura_editorial_138_unidades_sustantivas", used_sources == substantive and len(used_sources) == 138,
      {"citadas": len(used_sources), "faltantes": sorted(substantive - used_sources), "externas": sorted(used_sources - substantive),
       "relaciones": sum(len(section.get("relaciones", [])) for section in content["secciones"])})
check("doce_secciones_y_cuatro_ejemplos", len(content["secciones"]) == 12 and len(examples) == 4
      and {section for section, _ in examples} == EXAMPLE_SECTIONS,
      {"secciones": len(content["secciones"]), "ejemplos": len(examples), "ubicaciones": [section for section, _ in examples]})

# Composición y recursos específicos exigidos por el encargo.
children = {}
for unit in topic_units:
    children.setdefault(unit.get("padre_id"), []).append(unit)
generation_descendants = set()
stack = list(children.get(ID["generacion"], []))
while stack:
    unit = stack.pop()
    generation_descendants.add(unit["id"])
    stack.extend(children.get(unit["id"], []))
generation_section = next(section for section in content["secciones"] if section["seccion_id"] == "ai-adquisicion-y-generacion-interna")
generation_sources = set(generation_section["unidades_fuente"])
acquired_id = f"{P}:numeral:{TOPIC}:18"
check("generacion_interna_31_descendientes_cubiertos", len(generation_descendants) == 31
      and generation_sources == generation_descendants | {acquired_id},
      {"descendientes": len(generation_descendants), "fuentes_seccion": len(generation_sources),
       "nota": "La sección editorial combina adquisición separada (numeral 18) y los 31 descendientes de generación interna."})
paragraph = by_id[ID["parrafo"]]
initial_section = next(section for section in content["secciones"] if section["seccion_id"] == "ai-valorizacion-inicial")
check("parrafo_valorizacion_conservado_y_citado", paragraph["tipo"] == "parrafo" and paragraph["padre_id"] == ID["valorizacion"]
      and paragraph["texto_extraido"] == "Los desembolsos que no están directamente relacionados se consideran gastos."
      and ID["parrafo"] in initial_section["unidades_fuente"],
      {"id": paragraph["id"], "padre": paragraph["padre_id"], "texto": paragraph["texto_extraido"]})
roman_ids = {unit["id"] for unit in topic_units if unit["tipo"] == "numeral_romano"}
expected_romans = {*(f"{P}:romano:{TOPIC}:74:d:{value}" for value in ["i", "ii", "iii", "iv"]),
                   *(f"{P}:romano:{TOPIC}:75:c:{value}" for value in ["i", "ii"])}
check("seis_romanos_jerarquia_y_fuentes", roman_ids == expected_romans
      and all(by_id[unit_id]["padre_id"] == (f"{P}:letra:{TOPIC}:74:d" if ":74:" in unit_id else f"{P}:letra:{TOPIC}:75:c") for unit_id in roman_ids)
      and roman_ids <= used_sources, {"romanos": sorted(roman_ids)})
info_section = next(section for section in content["secciones"] if section["seccion_id"] == "ai-informacion-a-revelar")
info_descendants = set()
stack = list(children.get(ID["info"], []))
while stack:
    unit = stack.pop()
    info_descendants.add(unit["id"])
    stack.extend(children.get(unit["id"], []))
check("revelar_23_unidades_agrupadas_sin_omision", len(info_descendants) == 23
      and set(info_section["unidades_fuente"]) == info_descendants
      and len([block for block in info_section["bloques"] if block["tipo"] == "tabla"]) == 1,
      {"descendientes": len(info_descendants), "fuentes": len(info_section["unidades_fuente"])})
leaf = by_id[ID["principales"]]
check("principales_tipos_rotulo_sin_descendientes", leaf["texto_extraido"] == "Principales tipos de Intangibles"
      and not children.get(ID["principales"]),
      {"id": leaf["id"], "hijos": len(children.get(ID["principales"], []))})
valuation_section = next(section for section in content["secciones"] if section["seccion_id"] == "ai-valorizacion-posterior-y-amortizacion")
comparison = next((block for block in valuation_section["bloques"] if block["tipo"] == "tabla"), {})
check("tabla_vida_finita_e_indefinida", comparison.get("columnas") == ["Aspecto", "Vida útil finita", "Vida útil indefinida"]
      and len(comparison.get("filas", [])) == 6
      and "numeral 46" in json.dumps(comparison, ensure_ascii=False)
      and "numeral 47" in json.dumps(comparison, ensure_ascii=False)
      and "numeral 54" in json.dumps(comparison, ensure_ascii=False),
      {"columnas": comparison.get("columnas"), "filas": len(comparison.get("filas", []))})
reference = next((item for item in normativa["referencias_internas"] if item["id"] == "REF-00054"), {})
check("REF_00054_numeral_57_a_deterioro", reference.get("unidad_origen_id") == ID["n57"]
      and reference.get("unidad_destino_id") == f"{P}:acapite:deterioro-de-activos-generadores-y-no-generadores-de-efectivo"
      and reference.get("estado_resolucion") == "resuelta", reference)
editorial_text = json.dumps(content, ensure_ascii=False)
check("remisiones_literales_no_corregidas_con_fuente_externa", "indica el numeral 19" in editorial_text
      and "criterio del numeral 33" in editorial_text and "no lo sustituye por una remisión distinta" in editorial_text,
      "Se conservan expresamente las remisiones de 26 d a 19 y de 40 a 33, con sus límites visibles")

search_errors = []
for item in guided["busqueda_editorial"]:
    if item["tema_id"] not in DETAILED or item["tipo"] not in {"explicacion", "ejemplo"}:
        search_errors.append(item["id"])
    if item["seccion_id"] not in {section["seccion_id"] for section in guided["materias"].get(item["tema_id"], {}).get("secciones", [])}:
        search_errors.append(item["id"])
new_search = [item for item in guided["busqueda_editorial"] if item["tema_id"] == TOPIC]
check("indice_editorial_destinos", not search_errors and len(guided["busqueda_editorial"]) == 112 and len(new_search) == 16
      and sum(item["tipo"] == "ejemplo" for item in new_search) == 4,
      {"entradas": len(guided["busqueda_editorial"]), "nuevas": len(new_search), "errores": search_errors})

data_js = (APP / "js" / "data.js").read_text(encoding="utf-8")
def embedded(name):
    prefix = f"window.DATA_{name} = "
    line = next((line for line in data_js.splitlines() if line.startswith(prefix)), None)
    return json.loads(line[len(prefix):-1]) if line else None
check("empaquetado_offline", embedded("normativa_guiada") == guided and embedded("normativa") == normativa and embedded("descargas") is not None,
      "Normativa, Normativa guiada y descargas reproducidas en js/data.js")
check("sin_fuentes_o_recursos_remotos_nuevos", "http://" not in editorial_text and "https://" not in editorial_text,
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
js_files = [APP / "js" / "app.js", *sorted((APP / "js" / "modules").glob("*.js")), APP / "scripts" / "probar_lote_05_activos_intangibles.js"]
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
check("hashes_despues_de_regenerar", {name: sha256(CANONICAL / name) for name in CANONICAL_HASHES} == CANONICAL_HASHES
      and all(sha256(CONTENT / name) == editorial_previous_actual[name] for name in PREVIOUS_FILES),
      "Fuentes canónicas y nueve editoriales anteriores permanecen invariables tras dos generaciones")

# Evidencias funcionales y regresiones aplicables.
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

metricas_iniciales = lote04.get("metricas_finales") or {**EXPECTED_COVERAGE, "materias_detalladas": 9, "acapites_explicacion_pendiente": 35}
all_ok = all(item["resultado"] == "superado" for item in results)
report = {
    "estado": "lote_05_activos_intangibles_operativo" if all_ok else "controles_pendientes_o_fallidos",
    "resultado_general": "superado" if all_ok else "fallido",
    "lote": "05_activos_intangibles",
    "alcance": "Integración editorial de Activos Intangibles: 160 unidades, 21 secciones oficiales y páginas 67–77; 12 secciones guiadas y cuatro casos hipotéticos; sin desarrollo de los otros 34 acápites pendientes.",
    "precondicion_lote_04": {"estado": lote04.get("estado"), "resultado_general": lote04.get("resultado_general"), "metricas_finales": pre04_metrics},
    "respaldo": {"ruta": str(BACKUP), "archivos": len(backup_files), "bytes": backup_bytes, "disponible": BACKUP.is_dir()},
    "metricas_iniciales": metricas_iniciales,
    "metricas_finales": coverage,
    "cobertura_editorial": {
        "secciones_guiadas": len(content["secciones"]), "ejemplos_hipoteticos": len(examples),
        "unidades_disponibles": len(topic_id_set), "unidades_sustantivas": len(substantive),
        "unidades_citadas": len(used_sources), "unidades_faltantes": sorted(substantive - used_sources),
        "relaciones": sum(len(section.get("relaciones", [])) for section in content["secciones"]),
        "generacion_interna_descendientes": len(generation_descendants),
        "revelar_descendientes": len(info_descendants), "paginas": topic["paginas_pdf"],
    },
    "archivos_modificados": changed_allowed,
    "archivos_nuevos": new_files,
    "hashes_preservacion": {"fuentes_canonicas": canonical_actual, "nueve_editoriales_anteriores": editorial_previous_actual},
    "controles": results,
    "repetibilidad": {"primera_generacion": first, "segunda_generacion": second, "identica": repeat_ok},
    "pruebas_navegador": browser or {"resultado_general": "pendiente"},
    "regresiones": regressions or {"resultado_general": "pendiente"},
    "comandos": [
        "python scripts/generar_datos.py",
        "node servidor.mjs --host 127.0.0.1 --port 7319",
        "node scripts/probar_lote_05_activos_intangibles.js",
        "python scripts/controlar_lote_05_activos_intangibles.py",
        "Las regresiones y sus comandos se detallan en controles/regresiones_lote_05_activos_intangibles.json",
    ],
    "capturas": "controles/visuales_11/",
    "pendientes_y_limites": [
        "La explicación detallada cubre diez materias; 34 acápites permanecen con explicación pendiente.",
        "Los controles de los Anexos 7A y 7B no se reejecutaron porque hardcodean las métricas 4/40 anteriores a los lotes editoriales; su conservación se acredita con informes vigentes y pruebas de este lote.",
        "El control legado scripts/probar_offline.py no se marca como superado: conserva la expectativa obsoleta js/data.js?v=3; el offline se verifica con offline_4A y las rutas file:// del lote 05.",
        "El contenido pedagógico y los cuatro ejemplos hipotéticos no son texto oficial ni interpretación de la CGR.",
        "Los controles son técnicos y de trazabilidad editorial; no constituyen validación jurídica independiente ni validación por la CGR.",
        "Las remisiones a otras normas no desarrollan sus procedimientos ni completan vacíos con fuentes externas.",
        "Procedimientos no fue actualizado con el Manual 2026, límite preexistente y ajeno a este lote.",
        "No se realizó publicación ni despliegue productivo.",
    ],
}
REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"resultado": report["resultado_general"], "controles": len(results), "fallidos": sum(item["resultado"] == "fallido" for item in results), "informe": str(REPORT)}, ensure_ascii=False))
raise SystemExit(0 if all_ok else 1)
