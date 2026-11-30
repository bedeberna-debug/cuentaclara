#!/usr/bin/env python3
"""Controles repetibles de datos, empaquetado y preservación de la copia local."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
WORKSPACE = APP.parent
ORIGINAL = WORKSPACE / "recuperado" / "app"
DATA = APP / "data"
CONTROLES = APP / "controles"
FUENTES_DIR = WORKSPACE / "fuentes_oficiales_2026"
NORMATIVA_DIR = WORKSPACE / "trabajo_reconstruccion" / "01_normativa" / "datos"
PLANES_DIR = WORKSPACE / "trabajo_reconstruccion" / "02_planes"
EXPECTED_SOURCES = {
    "NICSP 2026.pdf": "5af7c2b71e68105245e470166964865befe0ba9b0aa8eb0b7036c97f0a5a273e",
    "Oficio N° 17.461.pdf": "a8999116c66848a2c879941411b32288bc7240767a3da6dd37004b522d2f25e6",
    "Oficio CGR N° OF213259.pdf": "9fbb578b4c37cdeff97571b626df2ab9f390d8b3f9545871c4fd756208eaa270",
}
EXPECTED_INPUTS = [
    NORMATIVA_DIR / "base_estructurada.json",
    NORMATIVA_DIR / "referencias_internas.jsonl",
    PLANES_DIR / "plan_publico_resultante_activo.jsonl",
    PLANES_DIR / "plan_municipal_resultante_activo.jsonl",
    PLANES_DIR / "plan_publico_resultante.jsonl",
    PLANES_DIR / "plan_municipal_resultante.jsonl",
]
GENERATED_RELATIVE = [
    "data/normativa.json",
    "data/normativa_search_index.json",
    "data/referencias_internas.json",
    "data/plan_publico.json",
    "data/plan_municipal.json",
    "data/lookup_publico.json",
    "data/lookup_municipal.json",
    "data/plan_publico_tree.json",
    "data/plan_municipal_tree.json",
    "data/canonico_respaldo/plan_publico_resultante_total.jsonl",
    "data/canonico_respaldo/plan_municipal_resultante_total.jsonl",
    "data/canonico_respaldo/manifiesto.json",
    "data_sources/NICSP 2026.pdf",
    "data_sources/Oficio N° 17.461.pdf",
    "data_sources/Oficio CGR N° OF213259.pdf",
    "js/data.js",
]
OUT_OF_SCOPE = [
    "data/clasificador.json",
    "data/procedimientos_municipal.json",
    "data/procedimientos_publico.json",
    "data/proc_municipal_asientos_modelo.json",
    "data/proc_municipal_documentos_respaldo.json",
    "data/proc_municipal_notas_explicativas.json",
    "data/proc_municipal_procedimientos.json",
    "data/proc_municipal_variantes_condicionales.json",
    "data/proc_publico_asientos_modelo.json",
    "data/proc_publico_documentos_respaldo.json",
    "data/proc_publico_notas_explicativas.json",
    "data/proc_publico_procedimientos.json",
    "data/proc_publico_variantes_condicionales.json",
    "data/definiciones_municipal.json",
    "data/definiciones_publico.json",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def relative_workspace(path: Path) -> str:
    return str(path.relative_to(WORKSPACE)).replace("\\", "/")


def file_hashes(root: Path) -> dict[str, str]:
    return {
        str(path.relative_to(root)).replace("\\", "/"): sha256(path)
        for path in root.rglob("*") if path.is_file()
    }


def flatten_tree(nodes: list[dict]) -> list[dict]:
    result = []
    for node in nodes:
        result.append(node)
        result.extend(flatten_tree(node.get("children", [])))
    return result


def parse_data_js() -> dict:
    result = {}
    for line in (APP / "js" / "data.js").read_text(encoding="utf-8").splitlines():
        if not line.startswith("window."):
            continue
        assignment = line[len("window."):]
        name, payload = assignment.split(" = ", 1)
        if not payload.endswith(";"):
            raise RuntimeError(f"Asignación inválida en data.js: {name}")
        result[name] = json.loads(payload[:-1])
    return result


def main() -> int:
    CONTROLES.mkdir(exist_ok=True)
    checks = []

    def check(identifier: str, condition: bool, detail: str) -> None:
        checks.append({
            "id": identifier,
            "resultado": "superado" if condition else "fallido",
            "detalle": detail,
        })

    sources = []
    for name, expected in EXPECTED_SOURCES.items():
        actual = sha256(FUENTES_DIR / name)
        sources.append({
            "archivo": relative_workspace(FUENTES_DIR / name),
            "sha256_esperado": expected,
            "sha256_observado": actual,
            "coincide": actual == expected,
            "copia_local": f"data_sources/{name}",
            "sha256_copia": sha256(APP / "data_sources" / name),
        })
    check("fuentes_hashes", all(item["coincide"] and item["sha256_copia"] == item["sha256_observado"] for item in sources), "Tres fuentes oficiales y sus copias coinciden con los hashes declarados")

    normativa = read_json(DATA / "normativa.json")
    search = read_json(DATA / "normativa_search_index.json")
    references = read_json(DATA / "referencias_internas.json")
    base = read_json(NORMATIVA_DIR / "base_estructurada.json")
    pages = {page for unit in normativa["unidades"] for page in unit["paginas_pdf"]}
    internal = [ref for ref in references if ref["ambito"] == "interno" and ref["estado_resolucion"] == "resuelta"]
    external = [ref for ref in references if ref["ambito"] == "externo"]
    counts_ok = (
        len(pages) == 234 and len(normativa["unidades"]) == 3005
        and len(normativa["definiciones_glosario"]) == 120 and len(references) == 186
        and len(internal) == 169 and len(external) == 17 and len(search) == 3005
    )
    check("normativa_cobertura", counts_ok, "234 páginas; 3.005 unidades; 120 definiciones; 186 referencias; 169 internas resueltas; 17 externas; índice de 3.005 unidades")
    check("normativa_identidad_canonica", normativa["unidades"] == base["unidades"] and references == base["referencias_internas"], "Unidades y referencias integradas son idénticas a la base canónica")
    base_by_id = {unit["id"]: unit for unit in base["unidades"]}
    search_ok = len({item["unidad_id"] for item in search}) == 3005 and all(
        item["texto"] == base_by_id[item["unidad_id"]]["texto_extraido"]
        and item["texto_busqueda"] == base_by_id[item["unidad_id"]]["texto_normalizado_busqueda"]
        for item in search
    )
    check("normativa_texto_y_busqueda", search_ok, "El índice cubre cada unidad; texto literal y texto derivado permanecen separados y sin truncar")

    ref_by_id = {ref["id"]: ref for ref in references}
    expected_refs = {
        "REF-00189": ("cgr-resolucion-1-2026:numeral:impuestos:10", "cgr-resolucion-1-2026:acapite:estimaciones-contables"),
        "REF-00190": ("cgr-resolucion-1-2026:numeral:politicas-contables:20", "cgr-resolucion-1-2026:acapite:politicas-contables"),
    }
    refs_ok = all(
        ref_id in ref_by_id
        and (ref_by_id[ref_id]["unidad_origen_id"], ref_by_id[ref_id]["unidad_destino_id"]) == expected
        for ref_id, expected in expected_refs.items()
    )
    forbidden = {
        "cgr-resolucion-1-2026:acapite:errores",
        "cgr-resolucion-1-2026:acapite:estimaciones-contables",
    }
    spurious = [ref["id"] for ref in references if ref["unidad_origen_id"] == "cgr-resolucion-1-2026:numeral:politicas-contables:20" and ref["unidad_destino_id"] in forbidden]
    external_ok = all(ref["unidad_destino_id"] is None for ref in external)
    check("referencias_casos_obligatorios", refs_ok and not spurious and external_ok, "REF-00189 y REF-00190 exactas; sin enlaces espurios; externas sin destino interno ficticio")

    embedded = parse_data_js()
    check("empaquetado_normativa", embedded.get("DATA_normativa") == normativa and embedded.get("DATA_normativa_search") == search, "DATA_normativa y DATA_normativa_search reproducen exactamente los JSON")

    plan_summaries = {}
    for sector, expected_count in (("publico", 1354), ("municipal", 1294)):
        rows = read_json(DATA / f"plan_{sector}.json")
        lookup = read_json(DATA / f"lookup_{sector}.json")
        tree = read_json(DATA / f"plan_{sector}_tree.json")
        nodes = flatten_tree(tree)
        codes = [row["codigo"] for row in rows]
        active_source = read_jsonl(PLANES_DIR / f"plan_{sector}_resultante_activo.jsonl")
        check(f"plan_{sector}_conteo_unicidad", len(rows) == expected_count and len(set(codes)) == expected_count and len(active_source) == expected_count, f"{expected_count} cuentas activas y códigos únicos")
        check(f"plan_{sector}_fidelidad", all(row["denominacion_fiel"] == row["DENOMINACION"] and row["denominacion_busqueda"] == row["DENOMINACION_BUSQUEDA"] and isinstance(row["codigo"], str) and all(isinstance(part, str) for part in row["segmentos"]) for row in rows), "Denominación fiel para presentación, denominación derivada para búsqueda y códigos/segmentos como cadenas")
        consistent = (
            len(lookup) == expected_count and len(nodes) == expected_count
            and all(code in lookup and lookup[code]["ruta"] == next(row["RUTA_JERARQUICA"] for row in rows if row["codigo"] == code) for code in codes)
            and {node["id"] for node in nodes} == {lookup[code]["ruta"] for code in codes}
            and embedded.get(f"DATA_plan_{sector}") == rows
            and embedded.get(f"DATA_lookup_{sector}") == lookup
            and embedded.get(f"DATA_plan_{sector}_tree") == tree
        )
        check(f"plan_{sector}_coherencia", consistent, "JSON, lookup, árbol y variables embebidas son coherentes")
        row930 = next(row for row in rows if row["codigo"] == "930")
        node930 = next((node for node in nodes if node["code"] == "930"), None)
        special_ok = (
            "93" not in lookup and "93" not in codes
            and all(node["code"] != "93" for node in nodes)
            and row930["codigo_padre"] == "93" and row930["codigo_padre_calculado"] == "93"
            and row930["codigo_padre_publicado_verificado"] == ""
            and row930["contenedor_documental_codigo"] == "9"
            and row930["estado_jerarquia"] == "padre_calculado_no_publicado"
            and row930["RUTA_JERARQUICA"] == "9.930" and lookup["930"]["ruta"] == "9.930"
            and node930 is not None and node930["parentPath"] == "9"
        )
        check(f"plan_{sector}_cuenta_930", special_ok, "930 está bajo el contenedor documental 9; no existe nodo 93 ni reasignación a 92; excepción conservada")
        total_backup = read_jsonl(DATA / "canonico_respaldo" / f"plan_{sector}_resultante_total.jsonl")
        expected_total = 1374 if sector == "publico" else 1316
        check(f"plan_{sector}_respaldo_total", len(total_backup) == expected_total and len(total_backup) != len(rows), f"Respaldo canónico separado: {expected_total} cuentas totales; no alimenta la interfaz activa")
        plan_summaries[sector] = {
            "activas": len(rows),
            "lookup": len(lookup),
            "nodos_arbol": len(nodes),
            "respaldo_total": len(total_backup),
            "ruta_930": row930["RUTA_JERARQUICA"],
        }

    preserved = {relative: sha256(ORIGINAL / relative) == sha256(APP / relative) for relative in OUT_OF_SCOPE}
    check("datos_fuera_alcance_preservados", all(preserved.values()), "Clasificador, Procedimientos y definiciones auxiliares conservados byte por byte respecto de la copia original")
    check("empaquetado_datos_no_actualizados", all(embedded.get(variable) == read_json(DATA / filename) for variable, filename in {
        "DATA_clasificador": "clasificador.json",
        "DATA_procedimientos_municipal": "procedimientos_municipal.json",
        "DATA_procedimientos_publico": "procedimientos_publico.json",
        "DEFINICIONES_MUNICIPAL": "definiciones_municipal.json",
        "DEFINICIONES_PUBLICO": "definiciones_publico.json",
    }.items()), "Los datos no actualizados embebidos coinciden con sus JSON preservados")

    before = {relative: sha256(APP / relative) for relative in GENERATED_RELATIVE}
    repetition = subprocess.run([sys.executable, str(APP / "scripts" / "generar_datos.py")], cwd=APP, capture_output=True, text=True, encoding="utf-8")
    after = {relative: sha256(APP / relative) for relative in GENERATED_RELATIVE}
    check("generacion_repetible", repetition.returncode == 0 and before == after, "Segunda generación completada; hashes funcionales idénticos en todos los productos generados")

    original_hashes = file_hashes(ORIGINAL)
    local_hashes = file_hashes(APP)
    local_hashes.setdefault("controles/integracion_local.json", "generado")
    added = sorted(set(local_hashes) - set(original_hashes))
    removed = sorted(set(original_hashes) - set(local_hashes))
    modified = sorted(path for path in set(original_hashes) & set(local_hashes) if original_hashes[path] != local_hashes[path])

    smoke_path = CONTROLES / "pruebas_humo.json"
    smoke = read_json(smoke_path) if smoke_path.exists() else {
        "resultado_general": "pendiente",
        "detalle": "Aún no se registran pruebas de humo de aplicación y servidor",
    }
    data_ok = all(item["resultado"] == "superado" for item in checks)
    smoke_ok = smoke.get("resultado_general") == "superado" and smoke.get("servidor_detenido") is True
    if data_ok and smoke_ok:
        status = "desplegado_local_prototipo_actualizado"
    elif data_ok:
        status = "datos_integrados_validacion_aplicacion_pendiente"
    else:
        status = "integracion_con_controles_fallidos"

    report = {
        "estado": status,
        "alcance_estado": "Integración y comprobación básica local; no implica validación jurídica, revalidación independiente, certificación productiva ni publicación externa.",
        "fuentes": sources,
        "archivos_entrada": [{"archivo": relative_workspace(path), "sha256": sha256(path)} for path in EXPECTED_INPUTS],
        "archivos_salida": [{"archivo": relative, "sha256": sha256(APP / relative)} for relative in GENERATED_RELATIVE],
        "conteos": {
            "normativa": {
                "paginas": len(pages),
                "unidades": len(normativa["unidades"]),
                "definiciones_glosario": len(normativa["definiciones_glosario"]),
                "referencias": len(references),
                "internas_resueltas": len(internal),
                "externas_identificadas": len(external),
                "indice_busqueda": len(search),
            },
            "planes": plan_summaries,
        },
        "reglas_transformacion": [
            "base_estructurada.json es la única entrada de contenido para Normativa; el PDF no se reconstruye ni se usa como texto de entrada.",
            "texto_extraido se conserva literalmente para presentación; texto_normalizado_busqueda se usa solo para búsqueda.",
            "Las 186 referencias conservan origen, destino, ámbito y estado; las externas no reciben enlaces internos.",
            "Solo los archivos resultante_activo alimentan planes, lookups, árboles y data.js.",
            "Los resultados totales se copian como respaldo canónico separado y rotulado; no se mezclan con la interfaz.",
            "La jerarquía de presentación usa codigo_padre; para 930 usa excepcionalmente contenedor_documental_codigo=9 y conserva codigo_padre/codigo_padre_calculado=93.",
            "Clasificador, Procedimientos y definiciones auxiliares se mantienen sin cambios sustantivos y se comparan byte por byte.",
            "js/data.js se genera por script sin marcas de tiempo; una segunda ejecución debe producir archivos idénticos.",
        ],
        "controles": checks,
        "resultado_controles_datos": "superado" if data_ok else "fallido",
        "pruebas_humo": smoke,
        "archivos_respecto_copia_original": {
            "agregados": added,
            "retirados": removed,
            "modificados": modified,
            "datos_fuera_alcance_byte_por_byte": preserved,
        },
        "limitaciones_pendientes": [
            "Normativa conserva el estado corregido_acotado_sin_revalidacion_adicional.",
            "El módulo recuperado presenta resúmenes, títulos y detalle puntual de resultados; no es un visor definitivo de texto completo ni una navegación completa y cómoda de todo el documento.",
            "Tener todo el texto en los datos integrados no equivale a ofrecer navegación completa en pantalla.",
            "Procedimientos no fue actualizado con el Manual de Procedimientos Contables 2026; dicho Manual no fue abierto ni utilizado.",
            "Las definiciones auxiliares antiguas no fueron reconciliadas con los planes actualizados; se conserva su procedencia separada.",
            "No se realizó publicación, despliegue productivo, validación jurídica ni revalidación independiente adicional.",
        ],
    }
    (CONTROLES / "integracion_local.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"estado": status, "controles": len(checks), "fallidos": [item["id"] for item in checks if item["resultado"] == "fallido"]}, ensure_ascii=False, indent=2))
    return 0 if data_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
