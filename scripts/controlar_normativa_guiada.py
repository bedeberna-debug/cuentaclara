#!/usr/bin/env python3
"""Controles estáticos, editoriales, de preservación y repetibilidad del Encargo 5."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
WORKSPACE = APP.parent
CONTROLS = APP / "controles"
CONTENT = APP / "contenido" / "normativa_guiada"
BASE_PATH = WORKSPACE / "trabajo_reconstruccion" / "01_normativa" / "datos" / "base_estructurada.json"
BACKUP = WORKSPACE / "trabajo_reconstruccion" / "_historico" / "aplicacion_local_2026-11-27_pre_5_normativa"
BACKUP_HASHES = BACKUP.with_name(BACKUP.name + "_hashes.json")
PILOTS = {"errores", "estimaciones-contables", "politicas-contables"}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


results = []


def check(identifier: str, condition: bool, detail: str) -> None:
    results.append({"id": identifier, "resultado": "superado" if condition else "fallido", "detalle": detail})


base = read_json(BASE_PATH)
normativa = read_json(APP / "data" / "normativa.json")
guided = read_json(APP / "data" / "normativa_guiada.json")
mapa = guided["mapa"]
units = base["unidades"]
by_id = {unit["id"]: unit for unit in units}
topics = mapa["temas"]
topic_by_id = {topic["tema_id"]: topic for topic in topics}
coverage = mapa["cobertura"]

check("respaldo_existe", BACKUP.is_dir() and BACKUP_HASHES.is_file(), "Copia íntegra previa y manifiesto SHA-256 disponibles")
manifest = read_json(BACKUP_HASHES)
backup_mismatches = [row["archivo"] for row in manifest["entradas"] if sha256(BACKUP / row["archivo"]) != row["sha256_respaldo"]]
check("respaldo_inmutable", not backup_mismatches, f"{len(manifest['entradas'])} archivos históricos conservan sus hashes; discrepancias: {backup_mismatches}")
check("identidad_unidades_canonicas", normativa["unidades"] == units, "Las 3.005 unidades integradas son idénticas a la base canónica")
check("identidad_referencias_canonicas", normativa["referencias_internas"] == base["referencias_internas"], "Las 186 referencias integradas son idénticas a la base canónica")
check(
    "conteos_canonicos",
    coverage["paginas"] == 234 and coverage["unidades"] == 3005 and coverage["definiciones_glosario"] == 120
    and coverage["referencias"] == 186 and coverage["referencias_internas"] == 169 and coverage["referencias_externas"] == 17,
    json.dumps(coverage, ensure_ascii=False),
)
assigned = [unit_id for topic in topics for unit_id in topic["unidades_oficiales"]]
check("cobertura_una_sola_materia", len(assigned) == 3005 and len(set(assigned)) == 3005 and set(assigned) == set(by_id), "Cada unidad aparece exactamente una vez en el mapa")
check("inventario_acapites", coverage["acapites"] == 44 and len(topics) == 50, "44 acápites, cinco raíces de capítulo y orientación documental")
check("seis_accesos", len(mapa["grupos"]) == 6 and {group["grupo_id"] for group in mapa["grupos"]} == {"orientacion", "marco-conceptual", "normas-por-materia", "estados-financieros", "operatoria", "glosario"}, "Seis accesos estructurales generados")

pilots = {topic["tema_id"] for topic in topics if topic["estado_explicacion"] == "piloto_detallado"}
check("alcance_tres_pilotos", pilots == PILOTS and set(guided["materias"]) == PILOTS, "Solo Errores, Estimaciones Contables y Políticas Contables tienen contenido detallado")
non_pilot_sections = [topic["tema_id"] for topic in topics if topic["tema_id"] not in PILOTS and topic["secciones"]]
check("no_relleno_no_piloto", not non_pilot_sections, "Las materias no piloto no contienen secciones explicativas de relleno")
check("estado_no_piloto", all(topic["estado_explicacion"] == "explicacion_pendiente" for topic in topics if topic["tema_id"] not in PILOTS), "Todas las demás materias están marcadas explicacion_pendiente")

source_errors = []
section_count = 0
example_count = 0
for topic_id, content in guided["materias"].items():
    section_ids = set()
    for section in content["secciones"]:
        section_count += 1
        section_ids.add(section["seccion_id"])
        if not section.get("unidades_fuente") or not section.get("estado_revision_editorial"):
            source_errors.append(f"{topic_id}/{section['seccion_id']}: sin fuentes o revisión")
        expected_pages = sorted({page for uid in section["unidades_fuente"] if uid in by_id for page in by_id[uid]["paginas_pdf"]})
        if section.get("paginas_pdf") != expected_pages:
            source_errors.append(f"{topic_id}/{section['seccion_id']}: páginas discrepantes")
        for uid in section["unidades_fuente"]:
            if uid not in by_id:
                source_errors.append(f"{topic_id}/{section['seccion_id']}: fuente inexistente {uid}")
        for relation in section.get("relaciones", []):
            if relation["tema_id"] not in topic_by_id or relation["unidad_id"] not in by_id:
                source_errors.append(f"{topic_id}/{section['seccion_id']}: relación inválida")
        for block in section["bloques"]:
            if block["tipo"] == "ejemplo":
                example_count += 1
                if not block.get("unidades_fuente") or not block.get("supuestos") or not block.get("resultado"):
                    source_errors.append(f"{topic_id}/{section['seccion_id']}: ejemplo sin regla, supuestos o cierre")
                if any(uid not in by_id for uid in block.get("unidades_fuente", [])):
                    source_errors.append(f"{topic_id}/{section['seccion_id']}: fuente de ejemplo inexistente")
check("trazabilidad_editorial", not source_errors, f"{section_count} secciones y {example_count} ejemplos revisados; errores: {source_errors}")
check("ejemplos_minimos", example_count >= 3 and all(any(block["tipo"] == "ejemplo" for section in content["secciones"] for block in section["bloques"]) for content in guided["materias"].values()), "Al menos un ejemplo pedagógico por materia piloto")
common = [section for content in guided["materias"].values() for section in content["secciones"] if section["seccion_id"] == "comparativa-politicas-estimaciones-errores"]
check("comparativa_comun", len(common) == 3 and all(len(section["unidades_fuente"]) >= 10 for section in common), "Sección comparativa común disponible desde las tres materias")

search_errors = []
for item in guided["busqueda_editorial"]:
    if item["tema_id"] not in PILOTS or item["tipo"] not in {"explicacion", "ejemplo"}:
        search_errors.append(item["id"])
    content = guided["materias"].get(item["tema_id"], {})
    if item["seccion_id"] not in {section["seccion_id"] for section in content.get("secciones", [])}:
        search_errors.append(item["id"])
check("indice_editorial_destinos", not search_errors, f"{len(guided['busqueda_editorial'])} entradas con destino exacto; errores: {search_errors}")

refs = base["referencias_internas"]
ref_by_id = {ref["id"]: ref for ref in refs}
check("ref_00189", ref_by_id["REF-00189"]["unidad_origen_id"] == "cgr-resolucion-1-2026:numeral:impuestos:10" and ref_by_id["REF-00189"]["unidad_destino_id"] == "cgr-resolucion-1-2026:acapite:estimaciones-contables", "Impuestos 10 → Estimaciones Contables")
check("ref_00190", ref_by_id["REF-00190"]["unidad_origen_id"] == "cgr-resolucion-1-2026:numeral:politicas-contables:20" and ref_by_id["REF-00190"]["unidad_destino_id"] == "cgr-resolucion-1-2026:acapite:politicas-contables", "Autorreferencia a Políticas Contables con grafía oficial conservada")
spurious = [ref["id"] for ref in refs if ref["unidad_origen_id"] == "cgr-resolucion-1-2026:numeral:politicas-contables:20" and ref["unidad_destino_id"] in {"cgr-resolucion-1-2026:acapite:errores", "cgr-resolucion-1-2026:acapite:estimaciones-contables"}]
check("sin_enlaces_espurios", not spurious, "NICSP 3 no genera destinos internos a Errores o Estimaciones Contables")
external = [ref for ref in refs if ref["ambito"] == "externo"]
check("externas_sin_destino_ficticio", len(external) == 17 and all(not ref.get("unidad_destino_id") for ref in external), "17 referencias externas sin unidad de destino interno")

# El paquete offline debe reproducir exactamente el JSON generado.
line = next((line for line in (APP / "js" / "data.js").read_text(encoding="utf-8").splitlines() if line.startswith("window.DATA_normativa_guiada = ")), None)
embedded = json.loads(line[len("window.DATA_normativa_guiada = "):-1]) if line else None
check("empaquetado_offline", embedded == guided, "DATA_normativa_guiada reproduce exactamente data/normativa_guiada.json")
check("descargas_embebidas", "window.DATA_descargas = " in (APP / "js" / "data.js").read_text(encoding="utf-8"), "El manifiesto del Anexo 4A permanece en el paquete offline")

# Archivos ajenos al alcance: se comparan con la copia previa, sin modificar el respaldo.
preserved = []
for pattern in ("js/modules/*.js", "data/*.json", "descargas/**/*", "data_sources/**/*"):
    for path in APP.glob(pattern):
        if not path.is_file():
            continue
        rel = path.relative_to(APP).as_posix()
        if rel in {"js/modules/normativa.js", "js/modules/home.js", "data/normativa.json", "data/normativa_search_index.json", "data/normativa_guiada.json"}:
            continue
        preserved.append(rel)
changed = [rel for rel in preserved if not (BACKUP / rel).is_file() or sha256(APP / rel) != sha256(BACKUP / rel)]
check("contenido_otros_modulos_preservado", not changed, f"{len(preserved)} archivos comparados byte por byte; diferencias no permitidas: {changed}")
check("app_html_historico_preservado", sha256(APP / "app.html") == sha256(BACKUP / "app.html"), "app.html recuperado no fue reescrito")

# Comprobación de sintaxis de todos los módulos JavaScript.
js_files = [APP / "js" / "app.js", *sorted((APP / "js" / "modules").glob("*.js"))]
syntax_errors = []
node = shutil.which("node") or shutil.which("node.exe")
for path in js_files:
    completed = subprocess.run([node, "--check", str(path)], capture_output=True, text=True) if node else None
    if completed is None or completed.returncode:
        syntax_errors.append({"archivo": path.name, "error": completed.stderr.strip() if completed else "Node no disponible"})
check("sintaxis_javascript", not syntax_errors, f"{len(js_files)} archivos; errores: {syntax_errors}")

# Repetibilidad real: dos generaciones completas consecutivas y comparación de hashes.
repeat_files = [
    APP / "data" / "normativa.json",
    APP / "data" / "normativa_search_index.json",
    APP / "data" / "normativa_guiada.json",
    CONTENT / "mapa_temas.json",
    CONTROLS / "matriz_contenido_normativa_guiada.json",
    APP / "js" / "data.js",
]
repeat_error = None
try:
    subprocess.run([sys.executable, str(APP / "scripts" / "generar_datos.py")], check=True, capture_output=True, text=True, timeout=180)
    first = {path.relative_to(APP).as_posix(): sha256(path) for path in repeat_files}
    subprocess.run([sys.executable, str(APP / "scripts" / "generar_datos.py")], check=True, capture_output=True, text=True, timeout=180)
    second = {path.relative_to(APP).as_posix(): sha256(path) for path in repeat_files}
    repeat_ok = first == second
except Exception as error:
    repeat_ok = False
    first = {}
    second = {}
    repeat_error = str(error)
check("generacion_repetible", repeat_ok, f"Dos ejecuciones completas; hashes idénticos: {repeat_ok}; error: {repeat_error}")

browser_path = CONTROLS / "navegador_normativa_guiada_5.json"
browser = read_json(browser_path) if browser_path.is_file() else None
visual_path = CONTROLS / "visual_normativa_guiada_5.json"
visual = read_json(visual_path) if visual_path.is_file() else None
static_ok = all(item["resultado"] == "superado" for item in results)
browser_ok = bool(browser and browser.get("resultado_general") == "superado")
visual_ok = bool(visual and visual.get("resultado_general") == "superado")
all_ok = static_ok and browser_ok and visual_ok
report = {
    "estado": "modulo_normativa_guiada_piloto_operativo" if all_ok else "controles_pendientes_o_fallidos",
    "resultado_general": "superado" if all_ok else ("fallido" if not static_ok else "pendiente_pruebas_navegador_o_visuales"),
    "cobertura": coverage,
    "controles": results,
    "repetibilidad": {"primera_generacion": first, "segunda_generacion": second, "identica": repeat_ok},
    "pruebas_navegador": browser or {"resultado_general": "pendiente", "detalle": "Ejecutar scripts/probar_normativa_guiada_5.py"},
    "pruebas_visuales": visual or {"resultado_general": "pendiente", "detalle": "Completar la revisión visual e interactiva y registrar visual_normativa_guiada_5.json"},
    "limitaciones": [
        "La explicación detallada solo cubre Errores, Estimaciones Contables y Políticas Contables.",
        "Los otros 41 acápites y las raíces estructurales ofrecen lectura oficial segmentada y explicación pendiente.",
        "El contenido pedagógico no es un documento oficial ni una interpretación de la CGR.",
        "Los controles son técnicos y de trazabilidad editorial; no constituyen validación jurídica, validación por la CGR ni revalidación independiente.",
        "Procedimientos no fue actualizado con el Manual 2026.",
        "No se realizó publicación ni despliegue productivo.",
    ],
}
(CONTROLS / "normativa_guiada_5.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"resultado_estatico": "superado" if static_ok else "fallido", "controles": len(results), "navegador": report["pruebas_navegador"].get("resultado_general"), "visual": report["pruebas_visuales"].get("resultado_general"), "repetible": repeat_ok}, ensure_ascii=False))
raise SystemExit(0 if all_ok else 1)
