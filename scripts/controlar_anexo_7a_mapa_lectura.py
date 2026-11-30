#!/usr/bin/env python3
"""Controles de preservación y regresión del Anexo 7A.

Corrección del mapa de materias y de la lectura oficial segmentada
(orientación y capítulos como contenedores; ficha lateral sticky estable).
No regenera datos: verifica que fuentes, métricas y archivos editoriales
permanezcan byte por byte respecto al respaldo pre-7A.
"""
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
CANONICAL = WORKSPACE / "trabajo_reconstruccion" / "01_normativa" / "datos"
BACKUP = WORKSPACE / "trabajo_reconstruccion" / "_historico" / "aplicacion_local_2026-11-29_pre_7a_mapa_lectura"
REPORT = CONTROLS / "anexo_7a_mapa_y_lectura_oficial.json"
PILOTS = {"errores", "estimaciones-contables", "politicas-contables"}
DETAILED = PILOTS | {"marco-conceptual"}
CANONICAL_HASHES = {
    "base_estructurada.json": "84852d16ebb7b2344352f1e7e9413dcad6b280b700dd2f246f807ad3d8c33a77",
    "marcadores_pdf.json": "87c74adfe17a3b6e3cc849ef871ed1d7bc03337192e8ff7845a77ab9ccec1c5e",
    "referencias_internas.jsonl": "03eda4bc67c86f09af211ef55cd2bf83b9fb856e4ebe36693abe075d669edd50",
}
EDITORIAL_HASHES = {
    "errores.json": "69cd1933eb3bfb2e6be5d6d780279c8a0f57745f5ee46c5a20ef4e75ce4d12a9",
    "estimaciones_contables.json": "d9b973c1f8912f746f8f9c0377f643d1f91186736a1e956ace51dfa0d5e3e817",
    "politicas_contables.json": "ce7c775203c8ad0df9ada0aa9b5b8001df7caba885c6306138f79dfc50340ea4",
    "marco_conceptual.json": "a86df267d7c520f308f40fceeb5463236517ee241cd6f6a7503183c252d56e7d",
}
ALLOWED_CHANGED = {
    "css/style.css", "js/modules/normativa.js", "LEEME.md", "package.json",
    "scripts/probar_lote_01_marco_conceptual.js",
    "controles/navegador_lote_01_marco_conceptual.json",
    "controles/pre_7a_hashes.json",
    # evidencias de regresión reejecutadas en este anexo (mismos controles superados)
    "controles/http_4A.json", "controles/integracion_local.json",
    "controles/descargas_4A.json", "controles/ajustes_interaccion_6.json",
    "controles/vinculos_cuentas_6.json",
}
ALLOWED_NEW_PREFIXES = ("controles/visuales_7/",)
ALLOWED_NEW_FILES = {
    "scripts/controlar_anexo_7a_mapa_lectura.py",
    "scripts/medir_linea_base_7a.js",
    "controles/linea_base_7a_pre.json",
    "controles/linea_base_7a.json",
    "controles/anexo_7a_mapa_y_lectura_oficial.json",
    # evidencias del Anexo 7B (mismos módulos; pruebas ampliadas)
    "scripts/_respaldo_7b.py",
    "scripts/medir_linea_base_7b.js",
    "scripts/controlar_anexo_7b_lector_secciones.py",
    "controles/linea_base_7b_pre.json",
    "controles/pre_7b_hashes.json",
    "controles/anexo_7b_lector_y_secciones.json",
}
CRITICAL_BYTE_FOR_BYTE = [
    "app.html", "js/cuentas.js", "js/app.js", "js/data.js", "js/modules/home.js",
    "js/modules/clasificador.js", "js/modules/plan_municipal.js", "js/modules/plan_publico.js",
    "js/modules/procedimientos_municipal.js", "js/modules/procedimientos_publico.js",
    "index.html",
]
EXPECTED_COVERAGE = {
    "paginas": 234, "unidades": 3005, "definiciones_glosario": 120,
    "referencias": 186, "referencias_internas": 169, "referencias_externas": 17,
    "acapites": 44, "materias_piloto": 3, "materias_detalladas": 4,
    "acapites_explicacion_pendiente": 40,
}
# Secuencia de posición de la ficha medida en 1440x1000 antes de editar (línea base).
LINEA_BASE_PRE = {
    "viewport": "1440x1000",
    "contenedor_scroll": "#main-content",
    "referenciaMedia": {"scrollTop": 255, "panelPresent": False},
    "trasAbrirFicha": {"scrollTop": 246, "panelTop": 91, "panelVisible": True},
    "trasScroll500": {"scrollTop": 746, "panelTop": -409, "panelVisible": True},
    "trasCambiarFicha": {"scrollTop": 0, "panelTop": 337},
    "trasCerrarFicha": {"scrollTop": 612},
    "hallazgos": [
        "Cambiar de ficha salta al inicio: scrollTop 746 -> 0 al enfocar el botón Cerrar sin preventScroll.",
        "El panel sticky no acompaña el scroll: tras scrollBy(500) su borde superior queda en -409 (fuera de la vista).",
        "El cierre devuelve el foco sin preventScroll y desplaza la lectura (612 frente a 746 previos al cambio de ficha).",
    ],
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


# Respaldo pre-7A.
backup_files = files_under(BACKUP) if BACKUP.is_dir() else []
backup_bytes = sum(path.stat().st_size for path in backup_files)
check("respaldo_pre_7a_utilizable", BACKUP.is_dir() and len(backup_files) == 144 and backup_bytes == 78968027,
      {"ruta": str(BACKUP), "archivos": len(backup_files), "bytes": backup_bytes})

# Fuentes canónicas y editoriales: hashes y comparación con respaldo.
canonical_actual = {name: sha256(CANONICAL / name) for name in CANONICAL_HASHES}
check("fuentes_canonicas_hashes", canonical_actual == CANONICAL_HASHES, canonical_actual)
editorial_actual = {name: sha256(CONTENT / name) for name in EDITORIAL_HASHES}
editorial_backup = {name: sha256(BACKUP / "contenido" / "normativa_guiada" / name) for name in EDITORIAL_HASHES}
check("archivos_editoriales_hashes", editorial_actual == EDITORIAL_HASHES, editorial_actual)
check("archivos_editoriales_respaldo_identico", editorial_backup == EDITORIAL_HASHES == editorial_actual, editorial_backup)

# Datos integrados y métricas inalteradas.
normativa = read_json(APP / "data" / "normativa.json")
guided = read_json(APP / "data" / "normativa_guiada.json")
base = read_json(CANONICAL / "base_estructurada.json")
coverage = guided["mapa"]["cobertura"]
check("identidad_base_integrada", normativa["unidades"] == base["unidades"] and normativa["referencias_internas"] == base["referencias_internas"],
      "Unidades y referencias idénticas a la base canónica")
check("metricas_inalteradas", coverage == EXPECTED_COVERAGE, coverage)
check("datos_byte_por_byte", all(sha256(APP / "data" / name) == sha256(BACKUP / "data" / name) for name in [
    "normativa.json", "normativa_guiada.json", "normativa_search_index.json", "descargas.json",
]), "Paquetes de datos sin cambios respecto al respaldo")
check("contenido_editorial_byte_por_byte", all(sha256(path) == sha256(BACKUP / "contenido" / "normativa_guiada" / path.name)
      for path in sorted(CONTENT.glob("*.json"))), "Carpeta contenido/normativa_guiada sin cambios")

# Preservación frente al respaldo: solo los archivos del Anexo 7A cambian.
current_relative = {path.relative_to(APP).as_posix() for path in files_under(APP)}
backup_relative = {path.relative_to(BACKUP).as_posix() for path in backup_files}
changed_allowed, unexpected_changes = [], []
for relative in sorted(backup_relative & current_relative):
    if sha256(APP / relative) != sha256(BACKUP / relative):
        if relative in ALLOWED_CHANGED or relative.startswith(ALLOWED_NEW_PREFIXES):
            changed_allowed.append(relative)
        else:
            unexpected_changes.append(relative)
missing = sorted(backup_relative - current_relative)
new_files = sorted(current_relative - backup_relative)
unexpected_new = [relative for relative in new_files
                  if relative not in ALLOWED_NEW_FILES and not relative.startswith(ALLOWED_NEW_PREFIXES)]
check("preservacion_frente_respaldo_7a", not unexpected_changes and not missing and not unexpected_new,
      {"modificados_del_anexo": changed_allowed, "cambios_no_permitidos": unexpected_changes,
       "eliminados": missing, "nuevos_no_permitidos": unexpected_new})
check("modulos_ajenos_byte_por_byte", all(sha256(APP / relative) == sha256(BACKUP / relative) for relative in CRITICAL_BYTE_FOR_BYTE),
      "app.html, cuentas, app.js, data.js, home y módulos ajenos sin cambios")
check("descargas_y_data_sources_intactos", all(sha256(APP / "descargas" / p.name) == sha256(BACKUP / "descargas" / p.name)
      for p in sorted((APP / "descargas").glob("*")) if p.is_file()) and (APP / "data_sources" / "NICSP 2026.pdf").stat().st_size > 1000000,
      "Descargas y PDF oficial preservados")

# Sintaxis JavaScript.
node = shutil.which("node") or shutil.which("node.exe")
js_files = [APP / "js" / "app.js", *sorted((APP / "js" / "modules").glob("*.js")),
            APP / "scripts" / "probar_lote_01_marco_conceptual.js", APP / "scripts" / "medir_linea_base_7a.js"]
syntax_errors = []
for path in js_files:
    completed = subprocess.run([node, "--check", str(path)], capture_output=True, text=True) if node else None
    if completed is None or completed.returncode:
        syntax_errors.append({"archivo": path.name, "error": completed.stderr.strip() if completed else "Node no disponible"})
check("sintaxis_javascript", not syntax_errors, {"archivos": len(js_files), "errores": syntax_errors})

# La corrección del salto está realmente aplicada en el código (no solo en CSS).
normativa_source = (APP / "js" / "modules" / "normativa.js").read_text(encoding="utf-8")
style_source = (APP / "css" / "style.css").read_text(encoding="utf-8")
check("correccion_foco_sin_scroll_aplicada",
      normativa_source.count("focus({ preventScroll: true })") >= 2
      and "insertAdjacentElement('afterend', activePanel)" in normativa_source
      and "modeQuery.addEventListener('change', onModeChange)" in normativa_source,
      "focus con preventScroll al abrir y cerrar; panel reubicado al cambiar de modo; listener de resize con limpieza")
check("panel_sticky_y_scroll_interno", ".ng-unit-panel { position: sticky; top: 16px;" in style_source
      and "max-height: calc(100vh - 32px)" in style_source and "overflow-y: auto" in style_source
      and "align-self: stretch" in style_source,
      "Panel sticky con altura máxima de ventana y desplazamiento interno; host con espacio reservado")
remote_hits = [token for token in ("https://", "http://") if token in normativa_source.replace("http://www.w3.org/2000/svg", "")]
check("sin_recursos_remotos_nuevos", not remote_hits,
      {"hallazgos": remote_hits, "nota": "El único http:// presente es el namespace SVG local (no se descarga ningún recurso)"})

# Evidencia de las pruebas de navegador (batería ampliada del Anexo 7A).
browser = read_json(CONTROLS / "navegador_lote_01_marco_conceptual.json")
check("pruebas_navegador_7a_superadas", browser.get("resultado_general") == "superado" and browser.get("fallidos") == 0,
      {"total": browser.get("total"), "superados": browser.get("superados"), "fallidos": browser.get("fallidos"),
       "viewports": browser.get("viewports"), "errores_consola": browser.get("errores_consola"),
       "errores_http": browser.get("errores_http")})
pruebas_7a = [item["id"] for item in browser.get("pruebas", []) if item["id"].startswith((
    "mapa_", "capitulo_", "ruta_antigua_", "orientacion_", "preliminar_", "lector_", "selector_",
    "volver_a_la_materia_", "ficha_", "seccion_"))]
ficha_seq = ["ficha_apertura_conserva_posicion", "ficha_panel_visible_y_unico", "ficha_acompana_scroll_sticky",
             "ficha_cambio_sin_salto", "ficha_scroll_interno_escritorio", "ficha_cierre_conserva_posicion_aprox",
             "ficha_cierre_devuelve_foco_al_opener", "resize_a_estrecho_conserva_ficha_unica_inline",
             "resize_a_escritorio_vuelve_a_lateral"]
superados_ids = {item["id"] for item in browser.get("pruebas", []) if item["resultado"] == "superado"}
check("secuencia_posicion_ficha_7a", all(name in superados_ids for name in ficha_seq),
      {"faltantes": [name for name in ficha_seq if name not in superados_ids]})
check("cobertura_controles_7a", len(pruebas_7a) >= 25, {"pruebas_7a": len(pruebas_7a)})

# Regresiones: evidencia vigente de los controles de los encargos 4A y 6.
integracion = read_json(CONTROLS / "integracion_local.json")
descargas = read_json(CONTROLS / "descargas_4A.json")
interaccion = read_json(CONTROLS / "ajustes_interaccion_6.json")
vinculos = read_json(CONTROLS / "vinculos_cuentas_6.json")
integracion_ok = integracion.get("resultado_controles_datos") == "superado" and len(integracion.get("controles", [])) == 19 and all(
    item["resultado"] == "superado" for item in integracion.get("controles", []))
check("regresion_integracion_superada", integracion_ok,
      {"estado": integracion.get("estado"), "controles": len(integracion.get("controles", []))})
check("regresion_descargas_superada", descargas.get("resultado_general") == "superado",
      {"resultado": descargas.get("resultado_general")})
check("regresion_interaccion_6_superada", interaccion.get("fallidos") == 0 and interaccion.get("superados") == interaccion.get("total"),
      {"total": interaccion.get("total"), "superados": interaccion.get("superados")})
check("regresion_vinculos_6_superada", vinculos.get("estado") == "ajustes_interaccion_y_vinculos_operativos" and vinculos.get("linea_base_recalculada") is True,
      {"estado": vinculos.get("estado")})

all_ok = all(item["resultado"] == "superado" for item in results)
report = {
    "estado": "anexo_7a_mapa_y_lectura_oficial_operativo" if all_ok else "controles_pendientes_o_fallidos",
    "resultado_general": "superado" if all_ok else "fallido",
    "anexo": "7A — Ajustes del mapa de materias y de la lectura oficial",
    "fecha": "2026-11-29",
    "alcance": "Orientación y capítulos como contenedores de navegación; simplificación visual del lector oficial; ficha lateral sticky estable en escritorio e inline en móvil; sin cambios editoriales ni nuevas materias.",
    "archivos_modificados": sorted(changed_allowed),
    "archivos_nuevos": sorted(new_files),
    "causa_identificada_del_salto": {
        "descripcion": "El foco automático sobre el botón «Cerrar ficha» (close.focus() sin preventScroll) hacía que el navegador desplazara el contenedor de scroll #main-content hasta la posición del panel, siempre junto al inicio de la materia. El panel sticky además no acompañaba el scroll porque su host (columna lateral) solo ocupaba la altura del propio panel y no todo el lector, sin espacio para stickiness ni altura máxima con scroll interno.",
        "linea_base_pre_7a": LINEA_BASE_PRE,
        "correcciones": [
            "focus({ preventScroll: true }) al abrir y al cerrar la ficha; el foco vuelve al botón que abrió la ficha.",
            "Host lateral con align-self: stretch y espacio reservado en escritorio: abrir o cerrar la ficha ya no reordena el texto (sin reflow).",
            "Panel con max-height calc(100vh - 32px) y overflow-y auto: sticky real durante el desplazamiento y scroll interno solo cuando el contenido es largo.",
            "Listener de cambio de modo (max-width 1100px) que reubica la ficha única entre panel lateral e inline sin duplicarla ni acumular handlers; se limpia al cambiar de vista.",
            "Sin scrollIntoView programado al abrir o cambiar de ficha.",
        ],
    },
    "mapa_y_rutas": {
        "orientacion": "Excluida del mapa de materias (grupo documento preliminar); sus rutas de materia redirigen al mapa sin materia ficticia.",
        "capitulos": "Rutas de capítulos (materia, sección o primera unidad oficial) muestran un índice de materias hijas con nota de encabezado estructural.",
        "preliminares": "Las rutas oficiales de unidades preliminares conservan la lectura oficial jerárquica con encabezado neutro (sin estado de materia).",
        "acapites_reales": "Los 44 acápites siguen accesibles; marco-conceptual verificado en navegador.",
        "buscador": "El filtro de materias conserva los temas estructurales por clasificación canónica; no se rediseñó el buscador (fuera del anexo).",
    },
    "hashes_preservacion": {"fuentes_canonicas": canonical_actual, "editoriales": editorial_actual},
    "metricas_iniciales": EXPECTED_COVERAGE,
    "metricas_finales": coverage,
    "controles": results,
    "pruebas_navegador": {
        "informe": "controles/navegador_lote_01_marco_conceptual.json",
        "total": browser.get("total"), "superados": browser.get("superados"), "fallidos": browser.get("fallidos"),
        "viewports": browser.get("viewports"), "navegador": browser.get("navegador"),
        "capturas": browser.get("capturas"),
    },
    "secuencia_posicion_ficha": {
        "pre_7a": LINEA_BASE_PRE,
        "post_7a": "Ver detalle de las pruebas ficha_* y resize_* en controles/navegador_lote_01_marco_conceptual.json (todas superadas).",
        "tolerancia": "±4 px en apertura y cambio; ±80 px en cierre por retorno de foco sin desplazamiento; panel siempre visible en el costado.",
    },
    "regresiones": {
        "integracion": "superado" if integracion_ok else "fallido",
        "descargas_4A": descargas.get("resultado_general"),
        "interaccion_6": "superado" if interaccion.get("fallidos") == 0 else "fallido",
        "vinculos_6": "superado" if vinculos.get("linea_base_recalculada") is True else "fallido",
    },
    "comandos": [
        "node servidor.mjs --host 127.0.0.1 --port 7317",
        "node scripts/probar_lote_01_marco_conceptual.js",
        "node scripts/probar_interaccion_6.js",
        "node scripts/probar_vinculos_6.js",
        "python scripts/controlar_integracion.py",
        "python scripts/controlar_descargas_4A.py",
        "python scripts/controlar_anexo_7a_mapa_lectura.py",
    ],
    "pendientes_y_limites": [
        "La corrección no altera datos ni contenido editorial: 4 materias detalladas y 40 acápites pendientes se mantienen.",
        "El selector de materias del buscador aún lista los temas estructurales; filtrar por ellos muestra el índice correspondiente, no una materia vacía.",
        "En escritorio la columna lateral del lector queda reservada aunque la ficha esté cerrada, para garantizar que abrir o cerrar la ficha no reordene el texto.",
        "El control de offline heredado (scripts/probar_offline.py) conserva una expectativa obsoleta (js/data.js?v=3) documentada en el lote anterior; el offline se verifica con las pruebas vigentes y la ruta file:// del lector.",
        "Los controles son técnicos y de trazabilidad; no constituyen validación jurídica ni revisión editorial nueva.",
    ],
}
REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"resultado": report["resultado_general"], "controles": len(results),
                  "fallidos": sum(item["resultado"] == "fallido" for item in results), "informe": str(REPORT)}, ensure_ascii=False))
raise SystemExit(0 if all_ok else 1)
