#!/usr/bin/env python3
"""Controles editoriales, estructurales y de preservación del lote 01.

No requiere jsonschema: valida el subconjunto JSON Schema Draft 2020-12 usado
por esquema_contenido.json, incluidos $ref, tipos, required, additionalProperties,
pattern, enum, minLength, minItems, uniqueItems e items.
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
BACKUP = WORKSPACE / "trabajo_reconstruccion" / "_historico" / "aplicacion_local_2026-11-28_pre_7_marco_conceptual"
PRE_HASHES = CONTROLS / "pre_7_marco_conceptual_hashes.json"
REPORT = CONTROLS / "lote_01_marco_conceptual.json"
PILOTS = {"errores", "estimaciones-contables", "politicas-contables"}
DETAILED = PILOTS | {"marco-conceptual"}
CANONICAL_HASHES = {
    "base_estructurada.json": "84852d16ebb7b2344352f1e7e9413dcad6b280b700dd2f246f807ad3d8c33a77",
    "marcadores_pdf.json": "87c74adfe17a3b6e3cc849ef871ed1d7bc03337192e8ff7845a77ab9ccec1c5e",
    "referencias_internas.jsonl": "03eda4bc67c86f09af211ef55cd2bf83b9fb856e4ebe36693abe075d669edd50",
}
PILOT_HASHES = {
    "errores.json": "69cd1933eb3bfb2e6be5d6d780279c8a0f57745f5ee46c5a20ef4e75ce4d12a9",
    "estimaciones_contables.json": "d9b973c1f8912f746f8f9c0377f643d1f91186736a1e956ace51dfa0d5e3e817",
    "politicas_contables.json": "ce7c775203c8ad0df9ada0aa9b5b8001df7caba885c6306138f79dfc50340ea4",
}
ALLOWED_CHANGED = {
    "LEEME.md", "package.json", "index.html", "css/style.css",
    "js/data.js", "js/modules/home.js", "js/modules/normativa.js",
    "scripts/generar_normativa_guiada.py",
    "contenido/normativa_guiada/mapa_temas.json",
    "controles/matriz_contenido_normativa_guiada.json",
    "data/normativa_guiada.json",
}
REGRESSION_EVIDENCE = {
    "controles/ajustes_interaccion_6.json", "controles/http_4A.json",
    "controles/integracion_local.json", "controles/offline.json",
}
ALLOWED_NEW_FILES = {
    "contenido/normativa_guiada/marco_conceptual.json",
    "scripts/probar_lote_01_marco_conceptual.js",
    "scripts/controlar_lote_01_marco_conceptual.py",
    "controles/navegador_lote_01_marco_conceptual.json",
    "controles/visual_lote_01_marco_conceptual.json",
    "controles/regresiones_lote_01_marco_conceptual.json",
    "controles/pre_7_marco_conceptual_hashes.json",
    "controles/lote_01_marco_conceptual.json",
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


# Respaldo, fuentes y hashes iniciales.
backup_files = files_under(BACKUP) if BACKUP.is_dir() else []
backup_bytes = sum(path.stat().st_size for path in backup_files)
check("respaldo_previo_utilizable", BACKUP.is_dir() and len(backup_files) == 130 and backup_bytes == 78174979,
      {"ruta": str(BACKUP), "archivos": len(backup_files), "bytes": backup_bytes})
canonical_actual = {name: sha256(CANONICAL / name) for name in CANONICAL_HASHES}
check("fuentes_canonicas_hashes", canonical_actual == CANONICAL_HASHES, canonical_actual)
pilot_actual = {name: sha256(CONTENT / name) for name in PILOT_HASHES}
pilot_backup = {name: sha256(BACKUP / "contenido" / "normativa_guiada" / name) for name in PILOT_HASHES}
check("pilotos_hashes_actuales", pilot_actual == PILOT_HASHES, pilot_actual)
check("pilotos_respaldo_byte_por_byte", pilot_backup == PILOT_HASHES == pilot_actual, pilot_backup)
PRE_HASHES.write_text(json.dumps({
    "lote": "01_marco_conceptual",
    "fecha_respaldo": "2026-11-28",
    "respaldo": {"ruta": str(BACKUP), "archivos": len(backup_files), "bytes": backup_bytes},
    "fuentes_canonicas_sha256": CANONICAL_HASHES,
    "pilotos_sha256": PILOT_HASHES,
    "nota": "Hashes iniciales registrados antes de la integración; el respaldo no se utiliza como fuente editorial."
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

base = read_json(CANONICAL / "base_estructurada.json")
normativa = read_json(APP / "data" / "normativa.json")
guided = read_json(APP / "data" / "normativa_guiada.json")
mapa = guided["mapa"]
coverage = mapa["cobertura"]
units = base["unidades"]
by_id = {unit["id"]: unit for unit in units}
topics = mapa["temas"]
topic_by_id = {topic["tema_id"]: topic for topic in topics}
marco_topic = topic_by_id["marco-conceptual"]
marco_ids = set(marco_topic["unidades_oficiales"])
marco_units = [by_id[unit_id] for unit_id in marco_topic["unidades_oficiales"]]

check("identidad_base_integrada", normativa["unidades"] == units and normativa["referencias_internas"] == base["referencias_internas"],
      "Unidades y referencias integradas idénticas a la base canónica")
expected_coverage = {
    "paginas": 234, "unidades": 3005, "definiciones_glosario": 120,
    "referencias": 186, "referencias_internas": 169, "referencias_externas": 17,
    "acapites": 44, "materias_piloto": 3, "materias_detalladas": 4,
    "acapites_explicacion_pendiente": 40,
}
check("metricas_finales", coverage == expected_coverage, coverage)
check("marco_201_unidades_paginas_17_32", len(marco_ids) == 201 and len(marco_units) == 201 and marco_topic["paginas_pdf"] == list(range(17, 33)),
      {"unidades": len(marco_ids), "paginas": marco_topic["paginas_pdf"]})
assigned = [unit_id for topic in topics for unit_id in topic["unidades_oficiales"]]
check("cobertura_una_sola_materia", len(assigned) == 3005 and len(set(assigned)) == 3005 and set(assigned) == set(by_id),
      {"asignaciones": len(assigned), "unicas": len(set(assigned))})

pilot_states = {topic["tema_id"] for topic in topics if topic["estado_explicacion"] == "piloto_detallado"}
detailed_states = {topic["tema_id"] for topic in topics if topic["estado_explicacion"] in {"piloto_detallado", "explicacion_detallada"}}
pending_acapites = {topic["tema_id"] for topic in topics if topic["tipo_materia"] == "acapite" and topic["estado_explicacion"] == "explicacion_pendiente"}
roots_detailed = [topic["tema_id"] for topic in topics if topic["tipo_materia"] != "acapite" and topic["estado_explicacion"] != "explicacion_pendiente"]
check("estados_editoriales", pilot_states == PILOTS and detailed_states == DETAILED and set(guided["materias"]) == DETAILED and len(pending_acapites) == 40 and not roots_detailed,
      {"pilotos": sorted(pilot_states), "detalladas": sorted(detailed_states), "pendientes": len(pending_acapites), "raices_detalladas": roots_detailed})
non_detailed_sections = [topic["tema_id"] for topic in topics if topic["tema_id"] not in DETAILED and topic["secciones"]]
check("sin_desarrollo_de_otras_materias", not non_detailed_sections, non_detailed_sections)

# Validación del esquema de los cuatro archivos editoriales, no solo del nuevo.
schema = read_json(CONTENT / "esquema_contenido.json")
schema_errors = []
editorial = {}
for topic_id in sorted(DETAILED):
    filename = next(name for name in ["errores.json", "estimaciones_contables.json", "politicas_contables.json", "marco_conceptual.json"]
                    if read_json(CONTENT / name)["tema_id"] == topic_id)
    editorial[topic_id] = read_json(CONTENT / filename)
    validate_schema(editorial[topic_id], schema, schema, filename, schema_errors)
check("esquema_cuatro_materias", not schema_errors, {"archivos": len(editorial), "errores": schema_errors})

marco = editorial["marco-conceptual"]
source_errors = []
used_sources = set()
examples = []
for section in marco["secciones"]:
    sources = section["unidades_fuente"]
    used_sources.update(sources)
    if not sources or any(unit_id not in marco_ids for unit_id in sources):
        source_errors.append(f"{section['seccion_id']}: fuente principal fuera de Marco")
    packaged_section = next((item for item in guided["materias"]["marco-conceptual"]["secciones"] if item["seccion_id"] == section["seccion_id"]), None)
    expected_pages = sorted({page for unit_id in sources for page in by_id[unit_id]["paginas_pdf"]})
    if not packaged_section or packaged_section["paginas_pdf"] != expected_pages:
        source_errors.append(f"{section['seccion_id']}: páginas derivadas discrepantes")
    for relation in section.get("relaciones", []):
        if relation["unidad_id"] not in by_id or mapa["unidad_a_tema"].get(relation["unidad_id"]) != relation["tema_id"]:
            source_errors.append(f"{section['seccion_id']}: relación externa inválida")
    for block in section["bloques"]:
        for unit_id in block.get("unidades_fuente", []):
            used_sources.add(unit_id)
            if unit_id not in marco_ids:
                source_errors.append(f"{section['seccion_id']}: fuente de bloque fuera de Marco")
        if block["tipo"] == "ejemplo":
            examples.append((section["seccion_id"], block))
            label = json.dumps([block.get("titulo", ""), *block.get("supuestos", [])], ensure_ascii=False).lower()
            if "hipotético" not in label or not block.get("unidades_fuente") or not block.get("desarrollo") or not block.get("resultado"):
                source_errors.append(f"{section['seccion_id']}: ejemplo sin rótulo, fuentes o trazabilidad")
check("fuentes_principales_y_relaciones", not source_errors, {"errores": source_errors, "unidades_citadas": len(used_sources), "relaciones": sum(len(section.get("relaciones", [])) for section in marco["secciones"])})
check("cobertura_editorial_y_ejemplos", len(marco["secciones"]) == 13 and len(examples) == 3 and {section for section, _ in examples} == {
    "marco-principios-devengo-presupuesto", "marco-elementos-patrimoniales-presupuestarios", "marco-bases-medicion"
}, {"secciones": len(marco["secciones"]), "ejemplos": len(examples), "secciones_con_ejemplo": [section for section, _ in examples]})

search_errors = []
for item in guided["busqueda_editorial"]:
    if item["tema_id"] not in DETAILED or item["tipo"] not in {"explicacion", "ejemplo"}:
        search_errors.append(item["id"])
    if item["seccion_id"] not in {section["seccion_id"] for section in guided["materias"].get(item["tema_id"], {}).get("secciones", [])}:
        search_errors.append(item["id"])
check("indice_editorial_destinos", not search_errors and len(guided["busqueda_editorial"]) == 40,
      {"entradas": len(guided["busqueda_editorial"]), "errores": search_errors})

# Empaquetado local: los objetos embebidos deben ser idénticos a los JSON generados.
data_js = (APP / "js" / "data.js").read_text(encoding="utf-8")
def embedded(name):
    prefix = f"window.DATA_{name} = "
    line = next((line for line in data_js.splitlines() if line.startswith(prefix)), None)
    return json.loads(line[len(prefix):-1]) if line else None
check("empaquetado_offline", embedded("normativa_guiada") == guided and embedded("normativa") == normativa and embedded("descargas") is not None,
      "Normativa, Normativa guiada y descargas reproducidas en js/data.js")
check("sin_recursos_remotos_nuevos", "http://" not in marco.__str__() and "https://" not in json.dumps(marco, ensure_ascii=False),
      "El contenido editorial no incorpora URL ni fuentes externas")

# Preservación exhaustiva frente al respaldo: solo se exceptúan archivos del lote.
current_files = files_under(APP)
current_relative = {path.relative_to(APP).as_posix() for path in current_files}
backup_relative = {path.relative_to(BACKUP).as_posix() for path in backup_files}
changed_allowed = []
unexpected_changes = []
for relative in sorted(backup_relative & current_relative):
    if sha256(APP / relative) != sha256(BACKUP / relative):
        if relative in ALLOWED_CHANGED or relative in REGRESSION_EVIDENCE or relative.startswith("controles/visuales_6/"):
            changed_allowed.append(relative)
        else:
            unexpected_changes.append(relative)
missing = sorted(backup_relative - current_relative)
new_files = sorted(current_relative - backup_relative)
unexpected_new = [relative for relative in new_files if relative not in ALLOWED_NEW_FILES and not relative.startswith("controles/visuales_7/")]
check("preservacion_frente_respaldo", not unexpected_changes and not missing and not unexpected_new,
      {"modificados_del_lote": changed_allowed, "cambios_no_permitidos": unexpected_changes, "eliminados": missing, "nuevos_no_permitidos": unexpected_new})
check("modulos_criticos_byte_por_byte", all(sha256(APP / relative) == sha256(BACKUP / relative) for relative in [
    "app.html", "js/cuentas.js", "js/app.js", "js/modules/clasificador.js", "js/modules/plan_municipal.js",
    "js/modules/plan_publico.js", "js/modules/procedimientos_municipal.js", "js/modules/procedimientos_publico.js"
]), "Shell histórico, cuentas, Clasificador, planes y procedimientos sin cambios")

# Sintaxis JavaScript y contadores derivados del mapa.
js_files = [APP / "js" / "app.js", *sorted((APP / "js" / "modules").glob("*.js")), APP / "scripts" / "probar_lote_01_marco_conceptual.js"]
node = shutil.which("node") or shutil.which("node.exe")
syntax_errors = []
for path in js_files:
    completed = subprocess.run([node, "--check", str(path)], capture_output=True, text=True) if node else None
    if completed is None or completed.returncode:
        syntax_errors.append({"archivo": path.name, "error": completed.stderr.strip() if completed else "Node no disponible"})
check("sintaxis_javascript", not syntax_errors, {"archivos": len(js_files), "errores": syntax_errors})
home_source = (APP / "js" / "modules" / "home.js").read_text(encoding="utf-8")
normativa_source = (APP / "js" / "modules" / "normativa.js").read_text(encoding="utf-8")
check("contadores_derivados_y_estados_compatibles", "counts.materias_detalladas" in normativa_source and "explicacion_detallada" in normativa_source and "piloto en tres materias" not in home_source.lower() and "ng-unit-select" not in normativa_source,
      "Contadores desde mapa; estados piloto_detallado/explicacion_detallada; selector unitario ausente")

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
check("generacion_repetible", repeat_ok, {"identica": repeat_ok, "error": repeat_error, "primera": first, "segunda": second})
check("hashes_despues_de_regenerar", {name: sha256(CANONICAL / name) for name in CANONICAL_HASHES} == CANONICAL_HASHES and {name: sha256(CONTENT / name) for name in PILOT_HASHES} == PILOT_HASHES,
      "Fuentes canónicas y pilotos permanecen invariables tras las dos generaciones")

browser_path = CONTROLS / "navegador_lote_01_marco_conceptual.json"
visual_path = CONTROLS / "visual_lote_01_marco_conceptual.json"
regression_path = CONTROLS / "regresiones_lote_01_marco_conceptual.json"
browser = read_json(browser_path) if browser_path.is_file() else None
visual = read_json(visual_path) if visual_path.is_file() else None
regressions = read_json(regression_path) if regression_path.is_file() else None
browser_ok = bool(browser and browser.get("resultado_general") == "superado" and browser.get("fallidos") == 0)
visual_ok = bool(visual and visual.get("resultado_general") == "superado")
regressions_ok = bool(regressions and regressions.get("resultado_general") == "superado")
check("pruebas_navegador_superadas", browser_ok, {"resultado": browser.get("resultado_general") if browser else "pendiente", "pruebas": browser.get("total") if browser else 0})
check("revision_visual_superada", visual_ok, {"resultado": visual.get("resultado_general") if visual else "pendiente"})
check("regresiones_superadas", regressions_ok, {"resultado": regressions.get("resultado_general") if regressions else "pendiente"})

all_ok = all(item["resultado"] == "superado" for item in results)
report = {
    "estado": "lote_01_marco_conceptual_operativo" if all_ok else "controles_pendientes_o_fallidos",
    "resultado_general": "superado" if all_ok else "fallido",
    "lote": "01_marco_conceptual",
    "alcance": "Integración editorial de Marco Conceptual y lector oficial jerárquico reutilizable; sin desarrollo de los otros 40 acápites pendientes.",
    "respaldo": {"ruta": str(BACKUP), "archivos": len(backup_files), "bytes": backup_bytes, "disponible": BACKUP.is_dir()},
    "metricas_iniciales": {"paginas": 234, "unidades": 3005, "definiciones_glosario": 120, "referencias": 186, "referencias_internas": 169, "referencias_externas": 17, "acapites": 44, "materias_piloto": 3, "materias_detalladas": 3, "acapites_explicacion_pendiente": 41},
    "metricas_finales": coverage,
    "cobertura_editorial": {"secciones_marco": len(marco["secciones"]), "ejemplos_hipoteticos": len(examples), "unidades_marco_disponibles": len(marco_ids), "unidades_marco_citadas": len(used_sources), "paginas": marco_topic["paginas_pdf"]},
    "archivos_modificados": changed_allowed,
    "archivos_nuevos": new_files,
    "hashes_preservacion": {"fuentes_canonicas": canonical_actual, "pilotos": pilot_actual},
    "controles": results,
    "repetibilidad": {"primera_generacion": first, "segunda_generacion": second, "identica": repeat_ok},
    "pruebas_navegador": browser or {"resultado_general": "pendiente"},
    "revision_visual": visual or {"resultado_general": "pendiente"},
    "regresiones": regressions or {"resultado_general": "pendiente"},
    "comandos": [
        "python scripts/generar_datos.py",
        "node servidor.mjs --host 127.0.0.1 --port 7317",
        "node scripts/probar_lote_01_marco_conceptual.js",
        "python scripts/controlar_lote_01_marco_conceptual.py",
        "Las regresiones y sus comandos se detallan en controles/regresiones_lote_01_marco_conceptual.json"
    ],
    "pendientes_y_limites": [
        "La explicación detallada cubre cuatro materias; 40 acápites permanecen con explicación pendiente.",
        "Las raíces de capítulo y orientacion-documento no se convierten en acápites explicados.",
        "El contenido pedagógico y los ejemplos hipotéticos no son texto oficial ni interpretación de la CGR.",
        "Los controles son técnicos y de trazabilidad editorial; no constituyen validación jurídica independiente ni validación por la CGR.",
        "Procedimientos no fue actualizado con el Manual 2026, limite preexistente y ajeno a este lote.",
        "No se realizó publicación ni despliegue productivo."
    ],
}
REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"resultado": report["resultado_general"], "controles": len(results), "fallidos": sum(item["resultado"] == "fallido" for item in results), "informe": str(REPORT)}, ensure_ascii=False))
raise SystemExit(0 if all_ok else 1)
