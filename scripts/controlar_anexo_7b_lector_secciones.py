#!/usr/bin/env python3
"""Controles de preservación y regresión del Anexo 7B.

Selector de lectura oficial junto al título, controles compactos del lector,
cambio de sección explicativa sin salto de scroll y conexiones al texto
oficial contenidas en un desplegable. No regenera datos: verifica que
fuentes, métricas y archivos ajenos permanezcan byte por byte respecto al
respaldo pre-7B.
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
BACKUP = WORKSPACE / "trabajo_reconstruccion" / "_historico" / "aplicacion_local_2026-11-29_pre_7b_lector_secciones"
REPORT = CONTROLS / "anexo_7b_lector_y_secciones.json"
PILOTS = {"errores", "estimaciones-contables", "politicas-contables"}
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
    "scripts/controlar_anexo_7a_mapa_lectura.py",
    "controles/navegador_lote_01_marco_conceptual.json",
    "controles/anexo_7a_mapa_y_lectura_oficial.json",
    # evidencias de regresión referenciadas por ambos anexos
    "controles/http_4A.json", "controles/integracion_local.json",
    "controles/descargas_4A.json", "controles/ajustes_interaccion_6.json",
    "controles/vinculos_cuentas_6.json",
}
ALLOWED_NEW_PREFIXES = ("controles/visuales_7/",)
ALLOWED_NEW_FILES = {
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
# Línea base medida en 1440x1000 antes de editar (router reiniciaba el scroll).
LINEA_BASE_PRE = {
    "viewport": "1440x1000",
    "contenedor_scroll": "#main-content",
    "referenciaBaja": {"scrollTop": 600, "seccionActiva": "marco-funcion-y-alcance"},
    "trasCambiarSeccion": {"scrollTop": 0, "seccionActiva": "marco-objetivo-y-usuarios"},
    "hallazgos": [
        "Cambiar de sección desde «En esta materia» reinicia el scroll: 600 -> 0 (router vuelve a renderizar toda la vista).",
        "El selector «Lectura oficial segmentada» estaba al final del índice lateral, lejos del título.",
        "Los controles del lector ocupaban 44 px y el recuadro +/− 30 px junto a cada título de unidad.",
        "Las conexiones al texto oficial se listaban siempre visibles, sin desplegable.",
    ],
}
PRUEBAS_7B = [
    "mapa_selector_oficial_al_costado_del_titulo",
    "seccion_cambio_sin_salto",
    "seccion_hash_e_historial",
    "seccion_navegacion_continua",
    "seccion_conexiones_en_desplegable",
    "seccion_desplegable_abre_conexiones",
    "lector_controles_compactos",
]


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


# Respaldo pre-7B.
manifest = read_json(CONTROLS / "pre_7b_hashes.json")
backup_files = files_under(BACKUP) if BACKUP.is_dir() else []
backup_bytes = sum(path.stat().st_size for path in backup_files)
check("respaldo_pre_7b_utilizable",
      BACKUP.is_dir() and len(backup_files) == manifest["archivos"] == 152 and backup_bytes == manifest["bytes"],
      {"ruta": str(BACKUP), "archivos": len(backup_files), "esperados": manifest["archivos"], "bytes": backup_bytes})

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

# Preservación frente al respaldo: solo los archivos del Anexo 7B cambian.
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
check("preservacion_frente_respaldo_7b", not unexpected_changes and not missing and not unexpected_new,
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
            APP / "scripts" / "probar_lote_01_marco_conceptual.js",
            APP / "scripts" / "medir_linea_base_7a.js", APP / "scripts" / "medir_linea_base_7b.js"]
syntax_errors = []
for path in js_files:
    completed = subprocess.run([node, "--check", str(path)], capture_output=True, text=True) if node else None
    if completed is None or completed.returncode:
        syntax_errors.append({"archivo": path.name, "error": completed.stderr.strip() if completed else "Node no disponible"})
check("sintaxis_javascript", not syntax_errors, {"archivos": len(js_files), "errores": syntax_errors})

# Las tres correcciones están realmente aplicadas en el código (no solo en CSS).
normativa_source = (APP / "js" / "modules" / "normativa.js").read_text(encoding="utf-8")
style_source = (APP / "css" / "style.css").read_text(encoding="utf-8")
check("selector_oficial_junto_al_titulo",
      "ng-official-quick" in normativa_source
      and "topicHeader(topic, subtitle, quickNode = null)" in normativa_source
      and "const side = this.el('div', 'ng-heading-side');" in normativa_source,
      "Enlace «Lectura oficial segmentada» construido en renderTopic y pasado al encabezado")
check("cambio_seccion_sin_salto_aplicado",
      "const activateSection = (sectionId, push = true)" in normativa_source
      and normativa_source.count("event.preventDefault();") >= 1
      and "history.pushState(null, '', this.sectionRoute(topic.tema_id, sectionId))" in normativa_source
      and "main.appendChild(this.renderSection(topic, section));" in normativa_source,
      "El clic en «En esta materia» intercambia solo el panel central y actualiza la URL sin hashchange")
check("conexiones_en_desplegable_aplicado",
      "const details = this.el('details', 'ng-sources-details');" in normativa_source
      and "const summary = this.el('summary', 'ng-sources-summary');" in normativa_source
      and "'ng-sources-count'" in normativa_source,
      "officialSources envuelve el listado de enlaces en <details>/<summary> con recuento")
check("controles_lector_compactos_aplicado",
      "width: 30px; height: 30px; padding: 0;" in style_source
      and "width: 24px; height: 24px; margin-top: 3px;" in style_source
      and ".ng-reader-action { width: 44px; height: 44px; }" in style_source,
      "Botones 30 px y recuadro +/− 24 px en escritorio; 44 px restaurados en móvil")
remote_hits = [token for token in ("https://", "http://") if token in normativa_source.replace("http://www.w3.org/2000/svg", "")]
check("sin_recursos_remotos_nuevos", not remote_hits,
      {"hallazgos": remote_hits, "nota": "El único http:// presente es el namespace SVG local (no se descarga ningún recurso)"})

# Evidencia de las pruebas de navegador (batería ampliada del Anexo 7B).
browser = read_json(CONTROLS / "navegador_lote_01_marco_conceptual.json")
check("pruebas_navegador_7b_superadas", browser.get("resultado_general") == "superado" and browser.get("fallidos") == 0,
      {"total": browser.get("total"), "superados": browser.get("superados"), "fallidos": browser.get("fallidos"),
       "viewports": browser.get("viewports"), "errores_consola": browser.get("errores_consola"),
       "errores_http": browser.get("errores_http")})
superados_ids = {item["id"] for item in browser.get("pruebas", []) if item["resultado"] == "superado"}
check("cobertura_pruebas_7b", all(name in superados_ids for name in PRUEBAS_7B),
      {"faltantes": [name for name in PRUEBAS_7B if name not in superados_ids]})
linea_pre = read_json(CONTROLS / "linea_base_7b_pre.json")
check("linea_base_7b_registrada",
      linea_pre.get("referenciaBaja", {}).get("scrollTop") == 600 and linea_pre.get("trasCambiarSeccion", {}).get("scrollTop") == 0,
      {"referenciaBaja": linea_pre.get("referenciaBaja"), "trasCambiarSeccion": linea_pre.get("trasCambiarSeccion")})

# Regresiones: evidencia vigente de los controles de los encargos 4A, 6 y 7A.
integracion = read_json(CONTROLS / "integracion_local.json")
descargas = read_json(CONTROLS / "descargas_4A.json")
interaccion = read_json(CONTROLS / "ajustes_interaccion_6.json")
vinculos = read_json(CONTROLS / "vinculos_cuentas_6.json")
anexo_7a = read_json(CONTROLS / "anexo_7a_mapa_y_lectura_oficial.json")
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
check("regresion_anexo_7a_superada", anexo_7a.get("resultado_general") == "superado",
      {"estado": anexo_7a.get("estado"), "controles": len(anexo_7a.get("controles", []))})

all_ok = all(item["resultado"] == "superado" for item in results)
report = {
    "estado": "anexo_7b_lector_y_secciones_operativo" if all_ok else "controles_pendientes_o_fallidos",
    "resultado_general": "superado" if all_ok else "fallido",
    "anexo": "7B — Selector de lectura, controles compactos y navegación de secciones",
    "fecha": "2026-11-29",
    "alcance": "Selector «Lectura oficial segmentada» junto al título de la materia; controles del lector compactos en escritorio (30 px; 44 px en móvil); cambio de sección explicativa sin salto de scroll y con URL actualizada; conexiones al texto oficial contenidas en un desplegable cerrado por defecto. Sin cambios editoriales ni nuevas materias.",
    "archivos_modificados": sorted(changed_allowed),
    "archivos_nuevos": sorted(new_files),
    "causa_identificada": {
        "descripcion": "El router reinicia scrollTop=0 en cada cambio de hash, así que elegir otra sección en «En esta materia» volvía de choque al inicio aunque el encabezado y el índice lateral no cambiaban. El selector de lectura oficial estaba al final del índice lateral; los controles del lector ocupaban 44 px junto a cada título; y las conexiones al texto oficial se listaban siempre visibles.",
        "linea_base_pre_7b": LINEA_BASE_PRE,
        "correcciones": [
            "activateSection(): el clic en «En esta materia» evita la navegación completa, intercambia solo article.ng-section, actualiza el estado activo y aria-current, y fija la URL con history.pushState (sin hashchange ni reinicio de scroll). El botón atrás sigue funcionando por hashchange.",
            "El enlace «Lectura oficial segmentada» se construye en renderTopic y se ubica en el encabezado, al costado del título (ng-heading-side), no al final del índice lateral.",
            "Controles del lector reducidos a 30 px (recuadro +/− a 24 px) con iconos de 15 px en escritorio; en móvil (≤768 px) se restauran 44 px.",
            "officialSources() envuelve el listado de conexiones en <details> cerrado por defecto, con resumen que muestra el encabezado, la condición de texto oficial y el número de conexiones.",
        ],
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
    "pruebas_7b": PRUEBAS_7B,
    "regresiones": {
        "integracion": "superado" if integracion_ok else "fallido",
        "descargas_4A": descargas.get("resultado_general"),
        "interaccion_6": "superado" if interaccion.get("fallidos") == 0 else "fallido",
        "vinculos_6": "superado" if vinculos.get("linea_base_recalculada") is True else "fallido",
        "anexo_7a": anexo_7a.get("resultado_general"),
    },
    "comandos": [
        "node servidor.mjs --host 127.0.0.1 --port 7317",
        "node scripts/probar_lote_01_marco_conceptual.js",
        "python scripts/controlar_anexo_7a_mapa_lectura.py",
        "python scripts/controlar_anexo_7b_lector_secciones.py",
    ],
    "pendientes_y_limites": [
        "La corrección no altera datos ni contenido editorial: 4 materias detalladas y 40 acápites pendientes se mantienen.",
        "El cambio de sección sin salto aplica a la navegación dentro de una misma materia; entrar desde el buscador o el mapa sigue cargando la vista completa (scroll al inicio), comportamiento estándar.",
        "El botón atrás tras un cambio de sección vuelve a renderizar la vista completa (scroll al inicio): es la conducta del router por hashchange, fuera del alcance del ajuste.",
        "Los controles compactos (30 px) son deliberados en escritorio; en pantallas táctiles pequeñas se restauran 44 px por media query.",
        "Los controles son técnicos y de trazabilidad; no constituyen validación jurídica ni revisión editorial nueva.",
    ],
}
REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"resultado": report["resultado_general"], "controles": len(results),
                  "fallidos": sum(item["resultado"] == "fallido" for item in results), "informe": str(REPORT)}, ensure_ascii=False))
raise SystemExit(0 if all_ok else 1)
