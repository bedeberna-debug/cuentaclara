#!/usr/bin/env python3
"""Genera los datos de la copia local desde los paquetes canónicos.

Solo usa la biblioteca estándar. No modifica las fuentes ni los paquetes de origen.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from collections import Counter, defaultdict
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
WORKSPACE = APP.parent
NORMATIVA_DIR = WORKSPACE / "trabajo_reconstruccion" / "01_normativa" / "datos"
PLANES_DIR = WORKSPACE / "trabajo_reconstruccion" / "02_planes"
FUENTES_DIR = WORKSPACE / "fuentes_oficiales_2026"
DATA = APP / "data"

FUENTES = {
    "NICSP 2026.pdf": "5af7c2b71e68105245e470166964865befe0ba9b0aa8eb0b7036c97f0a5a273e",
    "Oficio N° 17.461.pdf": "a8999116c66848a2c879941411b32288bc7240767a3da6dd37004b522d2f25e6",
    "Oficio CGR N° OF213259.pdf": "9fbb578b4c37cdeff97571b626df2ab9f390d8b3f9545871c4fd756208eaa270",
}
EXPECTED_PLAN_COUNTS = {"publico": 1354, "municipal": 1294}
LEVELS = {
    "publico": ["TITULO", "GRUPO", "SUBGRUPO", "N1", "N2", "N3"],
    "municipal": ["TITULO", "GRUPO", "SUBGRUPO", "N1", "N2", "N3", "N4", "N5"],
}
COLUMN_TO_LEVEL = {
    "titulo": "TITULO",
    "grupo": "GRUPO",
    "subgrupo": "SUBGRUPO",
    "nivel_1": "N1",
    "nivel_2": "N2",
    "nivel_3": "N3",
    "nivel_4": "N4",
    "nivel_5": "N5",
}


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


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def verify_sources() -> None:
    for name, expected in FUENTES.items():
        actual = sha256(FUENTES_DIR / name)
        if actual != expected:
            raise RuntimeError(f"Hash discrepante en {name}: esperado {expected}, obtenido {actual}")


def paragraph(unit: dict) -> dict:
    return {
        "id": unit["id"],
        "unidad_id": unit["id"],
        "tipo": unit["tipo"],
        "text": unit["texto_extraido"],
        "paginas_pdf": unit["paginas_pdf"],
    }


def build_normativa() -> tuple[dict, list[dict]]:
    base = read_json(NORMATIVA_DIR / "base_estructurada.json")
    references_file = read_jsonl(NORMATIVA_DIR / "referencias_internas.jsonl")
    units = base["unidades"]
    references = base["referencias_internas"]
    if references != references_file:
        raise RuntimeError("Las referencias de la base y del JSONL canónico no coinciden")
    if len(units) != 3005 or len(references) != 186:
        raise RuntimeError("Cobertura canónica de normativa discrepante")

    pages = sorted({page for unit in units for page in unit["paginas_pdf"]})
    glossary = [unit for unit in units if unit["tipo"] == "definicion_glosario"]
    internal = [ref for ref in references if ref["ambito"] == "interno" and ref["estado_resolucion"] == "resuelta"]
    external = [ref for ref in references if ref["ambito"] == "externo"]
    if (len(pages), len(glossary), len(internal), len(external)) != (234, 120, 169, 17):
        raise RuntimeError(
            f"Cobertura discrepante: páginas={len(pages)}, glosario={len(glossary)}, "
            f"internas={len(internal)}, externas={len(external)}"
        )

    by_id = {unit["id"]: unit for unit in units}
    children: dict[str | None, list[dict]] = defaultdict(list)
    for unit in units:
        children[unit["padre_id"]].append(unit)
    for values in children.values():
        values.sort(key=lambda item: item["orden_lectura"])

    def descendants(unit_id: str) -> list[dict]:
        result = []
        for child in children.get(unit_id, []):
            result.append(child)
            result.extend(descendants(child["id"]))
        return result

    def content_paragraphs(unit_id: str, excluded_types: set[str] | None = None) -> list[dict]:
        excluded_types = excluded_types or set()
        result = []
        for child in children.get(unit_id, []):
            if child["tipo"] in excluded_types:
                continue
            result.append(paragraph(child))
            result.extend(paragraph(item) for item in descendants(child["id"]))
        return result

    chapter_units = sorted(
        (unit for unit in units if unit["tipo"] == "capitulo"),
        key=lambda item: item["orden_lectura"],
    )
    chapter_titles: dict[str, str] = {}
    chapters = []
    roman = {"1": "I", "2": "II", "3": "III", "4": "IV", "5": "V"}
    for chapter in chapter_units:
        number = str(chapter["metadatos"].get("numero_capitulo", ""))
        text_lines = [line.strip() for line in chapter["texto_extraido"].splitlines() if line.strip()]
        title_text = " ".join(text_lines[1:]) if len(text_lines) > 1 else chapter["rotulo_visible"]
        title = f"Capítulo {roman.get(number, number)}: {title_text}"
        chapter_titles[chapter["id"]] = title
        chapter_view = {
            "id": chapter["id"],
            "titulo": title,
            "parrafos": content_paragraphs(chapter["id"], {"acapite"}),
            "secciones": [],
        }
        if number == "5":
            letters = [item for item in descendants(chapter["id"]) if item["tipo"] == "letra_glosario"]
            for letter in letters:
                chapter_view["secciones"].append({
                    "id": letter["id"],
                    "titulo": letter["rotulo_visible"],
                    "parrafos": [paragraph(item) for item in descendants(letter["id"])],
                    "subsecciones": [],
                })
        else:
            for acapite in children.get(chapter["id"], []):
                if acapite["tipo"] != "acapite":
                    continue
                subsections = []
                for section in children.get(acapite["id"], []):
                    if section["tipo"] != "seccion":
                        continue
                    subsections.append({
                        "id": section["id"],
                        "titulo": section["rotulo_visible"],
                        "parrafos": [paragraph(section)] + [paragraph(item) for item in descendants(section["id"])],
                        "subsecciones": [],
                    })
                chapter_view["secciones"].append({
                    "id": acapite["id"],
                    "titulo": acapite["rotulo_visible"],
                    "parrafos": content_paragraphs(acapite["id"], {"seccion"}),
                    "subsecciones": subsections,
                })
        chapters.append(chapter_view)

    def ancestor(unit: dict, types: set[str]) -> dict | None:
        parent_id = unit["padre_id"]
        while parent_id:
            parent = by_id[parent_id]
            if parent["tipo"] in types:
                return parent
            parent_id = parent["padre_id"]
        return None

    search_index = []
    for unit in units:
        chapter = ancestor(unit, {"capitulo"})
        if unit["tipo"] == "capitulo":
            chapter = unit
        section = ancestor(unit, {"seccion", "acapite", "letra_glosario"})
        search_index.append({
            "unidad_id": unit["id"],
            "capitulo": chapter_titles.get(chapter["id"], "Documento preliminar") if chapter else "Documento preliminar",
            "capitulo_id": chapter["id"] if chapter else None,
            "seccion": section["rotulo_visible"] if section else None,
            "seccion_id": section["id"] if section else None,
            "rotulo": unit["rotulo_visible"],
            "tipo": unit["tipo"],
            "texto": unit["texto_extraido"],
            "texto_busqueda": unit["texto_normalizado_busqueda"],
            "paginas_pdf": unit["paginas_pdf"],
        })

    preliminary = [paragraph(unit) for unit in units if not ancestor(unit, {"capitulo"}) and unit["tipo"] != "capitulo"]
    view = {
        "documento_id": base["documento_id"],
        "esquema": base["esquema"],
        "estado_documental": "corregido_acotado_sin_revalidacion_adicional",
        "temporalidad": base["temporalidad"],
        "metadatos_integracion": {
            "paginas": len(pages),
            "unidades": len(units),
            "definiciones_glosario": len(glossary),
            "referencias": len(references),
            "referencias_internas_resueltas": len(internal),
            "referencias_externas_identificadas": len(external),
            "indice_busqueda": len(search_index),
            "texto_presentacion": "texto_extraido literal, con saltos de línea conservados",
            "texto_busqueda": "texto_normalizado_busqueda derivado, solo para búsqueda",
        },
        "introduccion": preliminary,
        "capitulos": chapters,
        "unidades": units,
        "definiciones_glosario": glossary,
        "referencias_internas": references,
    }

    by_ref = {ref["id"]: ref for ref in references}
    expected_refs = {
        "REF-00189": (
            "cgr-resolucion-1-2026:numeral:impuestos:10",
            "cgr-resolucion-1-2026:acapite:estimaciones-contables",
        ),
        "REF-00190": (
            "cgr-resolucion-1-2026:numeral:politicas-contables:20",
            "cgr-resolucion-1-2026:acapite:politicas-contables",
        ),
    }
    for ref_id, (origin, destination) in expected_refs.items():
        ref = by_ref.get(ref_id)
        if not ref or (ref["unidad_origen_id"], ref["unidad_destino_id"]) != (origin, destination):
            raise RuntimeError(f"Referencia obligatoria discrepante: {ref_id}")
    forbidden_destinations = {
        "cgr-resolucion-1-2026:acapite:errores",
        "cgr-resolucion-1-2026:acapite:estimaciones-contables",
    }
    if any(
        ref["unidad_origen_id"] == "cgr-resolucion-1-2026:numeral:politicas-contables:20"
        and ref["unidad_destino_id"] in forbidden_destinations
        for ref in references
    ):
        raise RuntimeError("Se detectó un enlace espurio desde Políticas Contables 20")
    return view, search_index


def transform_plan(sector: str) -> tuple[list[dict], dict, list[dict]]:
    source = PLANES_DIR / f"plan_{sector}_resultante_activo.jsonl"
    canonical = read_jsonl(source)
    if len(canonical) != EXPECTED_PLAN_COUNTS[sector]:
        raise RuntimeError(f"Conteo discrepante en {source.name}: {len(canonical)}")
    by_code = {row["codigo"]: row for row in canonical}
    if len(by_code) != len(canonical):
        raise RuntimeError(f"Códigos activos duplicados en {source.name}")
    if any(not isinstance(row["codigo"], str) or any(not isinstance(part, str) for part in row["segmentos"]) for row in canonical):
        raise RuntimeError(f"Códigos o segmentos no son cadenas en {source.name}")

    special = by_code.get("930")
    if not special:
        raise RuntimeError(f"Falta la cuenta 930 en {source.name}")
    if (
        special.get("codigo_padre") != "93"
        or special.get("codigo_padre_calculado") != "93"
        or special.get("codigo_padre_publicado_verificado") != ""
        or special.get("contenedor_documental_codigo") != "9"
        or special.get("estado_jerarquia") != "padre_calculado_no_publicado"
        or "93" in by_code
    ):
        raise RuntimeError(f"La excepción documental de 930 no coincide en {source.name}")

    def display_parent(row: dict) -> str:
        if row["codigo"] == "930":
            return row["contenedor_documental_codigo"]
        return row.get("codigo_padre", "")

    def chain_for(row: dict) -> list[dict]:
        chain = [row]
        visited = {row["codigo"]}
        parent_code = display_parent(row)
        while parent_code:
            if parent_code in visited or parent_code not in by_code:
                raise RuntimeError(f"Jerarquía inválida en {sector}: {row['codigo']} → {parent_code}")
            parent = by_code[parent_code]
            chain.append(parent)
            visited.add(parent_code)
            parent_code = display_parent(parent)
        chain.reverse()
        return chain

    transformed = []
    lookup = {}
    for original in canonical:
        row = dict(original)
        for level in LEVELS[sector]:
            row[f"{level}_COD"] = ""
            row[f"{level}_DENOMINACION"] = ""
        chain = chain_for(original)
        for item in chain:
            level = COLUMN_TO_LEVEL[item["columna_jerarquica"]]
            row[f"{level}_COD"] = item["codigo"]
            row[f"{level}_DENOMINACION"] = item["denominacion_fiel"]
        route = ".".join(item["codigo"] for item in chain)
        row.update({
            "CODIGO": original["codigo"],
            "DENOMINACION": original["denominacion_fiel"],
            "DENOMINACION_BUSQUEDA": original["denominacion_busqueda"],
            "RUTA_JERARQUICA": route,
            "VALIDACION": "OK",
        })
        transformed.append(row)
        lookup[original["codigo"]] = {
            "codigo": original["codigo"],
            "denominacion": original["denominacion_fiel"],
            "denominacion_busqueda": original["denominacion_busqueda"],
            "ruta": route,
            "level": COLUMN_TO_LEVEL[original["columna_jerarquica"]],
            "documento": original["documento"],
            "pagina": original["pagina"],
            "codigo_padre": original.get("codigo_padre", ""),
            "codigo_padre_calculado": original.get("codigo_padre_calculado"),
            "codigo_padre_publicado_verificado": original.get("codigo_padre_publicado_verificado"),
            "contenedor_documental_codigo": original.get("contenedor_documental_codigo"),
            "estado_jerarquia": original.get("estado_jerarquia"),
        }

    root = {"children": [], "data": None}
    path_map = {"": root}
    for row in transformed:
        current_path = ""
        for level_index, level in enumerate(LEVELS[sector]):
            code = row[f"{level}_COD"]
            if not code:
                continue
            next_path = f"{current_path}.{code}" if current_path else code
            if current_path not in path_map:
                raise RuntimeError(f"Padre de ruta no disponible en {sector}: {next_path}")
            if next_path not in path_map:
                node = {
                    "id": next_path,
                    "code": code,
                    "label": row[f"{level}_DENOMINACION"],
                    "level": level_index,
                    "type": level,
                    "children": [],
                    "data": row,
                    "parentPath": current_path,
                }
                path_map[current_path]["children"].append(node)
                path_map[next_path] = node
            current_path = next_path
    if "93" in path_map or "9.93" in path_map or "9.92.930" in path_map or "9.930" not in path_map:
        raise RuntimeError(f"La representación de 930 es inválida en {sector}")
    return transformed, lookup, root["children"]


def build_clasificador_tree(rows: list[dict]) -> list[dict]:
    root = {"Ingresos": {"children": [], "code": "ING"}, "Gastos": {"children": [], "code": "GAS"}}
    path_map = {}
    for row in rows:
        sub = row.get("SUB.") or row.get("sub")
        item = row.get("ITEM") or row.get("item")
        asig = row.get("ASIG.") or row.get("asig")
        denom = row.get("DENOMINACIÓN") or row.get("DENOMINACION") or row.get("denominacion") or ""
        detalle = row.get("DETALLE") or row.get("detalle") or ""
        route = row.get("RUTA_JERARQUICA") or row.get("ruta_jerarquica") or ""
        if not sub:
            continue
        section = "Ingresos" if int(sub) <= 15 else "Gastos"
        kind = "SUBTITULO" if not item else ("ITEM" if not asig else "ASIGNACION")
        current_path = section
        parent = root[section]
        parts = route.split(".")
        for index, part in enumerate(parts):
            next_path = current_path + "." + part
            if next_path not in path_map:
                node = {
                    "id": next_path,
                    "code": part,
                    "label": denom if index == len(parts) - 1 else part,
                    "fullDenom": denom,
                    "detalle": detalle,
                    "ruta": route,
                    "tipo": kind,
                    "children": [],
                    "level": index,
                }
                parent["children"].append(node)
                path_map[next_path] = node
            parent = path_map[next_path]
            current_path = next_path
    return [root["Ingresos"], root["Gastos"]]


def generate() -> None:
    verify_sources()
    normativa, search_index = build_normativa()
    write_json(DATA / "normativa.json", normativa)
    write_json(DATA / "normativa_search_index.json", search_index)
    write_json(DATA / "referencias_internas.json", normativa["referencias_internas"])

    # La capa guiada se deriva de la base canónica y de su editorial separado.
    from generar_normativa_guiada import generate_guided
    guided = generate_guided()

    variables = {
        "DATA_normativa": normativa,
        "DATA_normativa_search": search_index,
        "DATA_normativa_guiada": guided,
    }
    for sector in ("municipal", "publico"):
        rows, lookup, tree = transform_plan(sector)
        write_json(DATA / f"plan_{sector}.json", rows)
        write_json(DATA / f"lookup_{sector}.json", lookup)
        write_json(DATA / f"plan_{sector}_tree.json", tree)
        variables[f"DATA_plan_{sector}"] = rows
        variables[f"DATA_lookup_{sector}"] = lookup
        variables[f"DATA_plan_{sector}_tree"] = tree
        total_source = PLANES_DIR / f"plan_{sector}_resultante.jsonl"
        backup_dir = DATA / "canonico_respaldo"
        backup_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(total_source, backup_dir / f"plan_{sector}_resultante_total.jsonl")

    write_json(DATA / "canonico_respaldo" / "manifiesto.json", {
        "rotulo": "Datos canónicos de respaldo: resultado total, no conjunto activo de la interfaz",
        "advertencia": "Estos archivos incluyen cuentas inactivas y no alimentan los conteos, lookups ni árboles de la aplicación.",
        "archivos": {
            "plan_publico_resultante_total.jsonl": {"cuentas_totales": 1374, "cuentas_activas_interfaz": 1354},
            "plan_municipal_resultante_total.jsonl": {"cuentas_totales": 1316, "cuentas_activas_interfaz": 1294},
        },
    })

    for name in FUENTES:
        shutil.copy2(FUENTES_DIR / name, APP / "data_sources" / name)

    passthrough = {
        "DATA_clasificador": "clasificador.json",
        "DATA_procedimientos_municipal": "procedimientos_municipal.json",
        "DATA_procedimientos_publico": "procedimientos_publico.json",
        "DEFINICIONES_MUNICIPAL": "definiciones_municipal.json",
        "DEFINICIONES_PUBLICO": "definiciones_publico.json",
    }
    for variable, filename in passthrough.items():
        variables[variable] = read_json(DATA / filename)
    variables["DATA_clasificador_tree"] = build_clasificador_tree(variables["DATA_clasificador"])

    # Conserva las descargas 4A al regenerar los datos y su empaquetado offline.
    downloads_script = APP / "scripts" / "generar_descargas_4A.py"
    if downloads_script.is_file():
        import importlib.util
        spec = importlib.util.spec_from_file_location("generar_descargas_4A", downloads_script)
        downloads_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(downloads_module)
        variables["DATA_descargas"] = downloads_module.generate_downloads()

    ordered_names = [
        "DATA_normativa", "DATA_normativa_search", "DATA_normativa_guiada", "DATA_clasificador",
        "DATA_plan_municipal", "DATA_plan_publico", "DATA_procedimientos_municipal",
        "DATA_procedimientos_publico", "DATA_lookup_municipal", "DATA_lookup_publico",
        "DEFINICIONES_MUNICIPAL", "DEFINICIONES_PUBLICO", "DATA_plan_municipal_tree",
        "DATA_plan_publico_tree", "DATA_clasificador_tree",
    ]
    if "DATA_descargas" in variables:
        ordered_names.insert(3, "DATA_descargas")
    lines = ["/* Archivo generado por scripts/generar_datos.py. No editar manualmente. */"]
    for name in ordered_names:
        payload = json.dumps(variables[name], ensure_ascii=False, separators=(",", ":"))
        lines.append(f"window.{name} = {payload};")
    (APP / "js" / "data.js").write_text("\n".join(lines) + "\n", encoding="utf-8")
    old_transcription = APP / "data_sources" / "Resolucion_N1_2026_SCGN_Sector_Publico_y_Municipalv2.pdf"
    if old_transcription.exists():
        old_transcription.unlink()
    print(json.dumps({
        "resultado": "datos_generados",
        "normativa": normativa["metadatos_integracion"],
        "plan_publico": len(variables["DATA_plan_publico"]),
        "plan_municipal": len(variables["DATA_plan_municipal"]),
        "data_js_bytes": (APP / "js" / "data.js").stat().st_size,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    generate()
