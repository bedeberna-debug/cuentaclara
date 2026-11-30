#!/usr/bin/env python3
"""Genera el mapa canónico y el paquete offline de Normativa guiada.

La base estructurada y los marcadores PDF son inventarios de solo lectura. La
capa editorial vive separada y nunca reemplaza texto_extraido.
"""
from __future__ import annotations

import copy
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
WORKSPACE = APP.parent
CANONICAL_DIR = WORKSPACE / "trabajo_reconstruccion" / "01_normativa" / "datos"
CONTENT = APP / "contenido" / "normativa_guiada"
DATA = APP / "data"
CONTROLS = APP / "controles"
EDITORIAL_FILES = {
    "errores": {"archivo": "errores.json", "estado": "piloto_detallado"},
    "estimaciones-contables": {"archivo": "estimaciones_contables.json", "estado": "piloto_detallado"},
    "politicas-contables": {"archivo": "politicas_contables.json", "estado": "piloto_detallado"},
    "marco-conceptual": {"archivo": "marco_conceptual.json", "estado": "explicacion_detallada"},
    "instrumentos-financieros": {"archivo": "instrumentos_financieros.json", "estado": "explicacion_detallada"},
    "bienes-de-uso": {"archivo": "bienes_de_uso.json", "estado": "explicacion_detallada"},
    "activos-intangibles": {"archivo": "activos_intangibles.json", "estado": "explicacion_detallada"},
    "existencias": {"archivo": "existencias.json", "estado": "explicacion_detallada"},
    "propiedades-de-inversion": {"archivo": "propiedades_de_inversion.json", "estado": "explicacion_detallada"},
    "costo-de-estudios-proyectos-y-programas-de-inversion": {"archivo": "costo_estudios_proyectos_programas_inversion.json", "estado": "explicacion_detallada"},
    "anticipos-de-fondos": {"archivo": "anticipos_de_fondos.json", "estado": "explicacion_detallada"},
    "fondos-en-administracion": {"archivo": "fondos_en_administracion.json", "estado": "explicacion_detallada"},
    "fondo-comun-municipal": {"archivo": "fondo_comun_municipal.json", "estado": "explicacion_detallada"},
    "inversiones-en-asociadas-y-negocios-conjuntos": {"archivo": "inversiones_en_asociadas_y_negocios_conjuntos.json", "estado": "explicacion_detallada"},
    "impuestos": {"archivo": "impuestos.json", "estado": "explicacion_detallada"},
    "transferencias": {"archivo": "transferencias.json", "estado": "explicacion_detallada"},
    "multas": {"archivo": "multas.json", "estado": "explicacion_detallada"},
    "ajustes-a-disponibilidades": {"archivo": "ajustes_a_disponibilidades.json", "estado": "explicacion_detallada"},
    "detrimento": {"archivo": "detrimento.json", "estado": "explicacion_detallada"},
    "ingresos-de-transacciones-con-contraprestacion": {"archivo": "ingresos_transacciones_contraprestacion.json", "estado": "explicacion_detallada"},
    "efectos-de-las-variaciones-en-lostipos-de-cambio-de-la-moneda-extranjera": {"archivo": "efectos_variaciones_tipos_cambio.json", "estado": "explicacion_detallada"},
    "acuerdos-conjuntos": {"archivo": "acuerdos_conjuntos.json", "estado": "explicacion_detallada"},
    "beneficios-sociales": {"archivo": "beneficios_sociales.json", "estado": "explicacion_detallada"},
    "concesiones": {"archivo": "concesiones.json", "estado": "explicacion_detallada"},
    "agricultura": {"archivo": "agricultura.json", "estado": "explicacion_detallada"},
    "activos-no-corrientes-mantenidos-para-la-venta-y-operaciones-discontinuadas": {"archivo": "activos_no_corrientes_venta_operaciones_discontinuadas.json", "estado": "explicacion_detallada"},
    "beneficios-a-los-empleados": {"archivo": "beneficios_a_los_empleados.json", "estado": "explicacion_detallada"},
    "provisiones-activos-contingentes-y-pasivos-contingentes": {"archivo": "provisiones_activos_contingentes_pasivos_contingentes.json", "estado": "explicacion_detallada"},
    "arrendamientos": {"archivo": "arrendamientos.json", "estado": "explicacion_detallada"},
    "deterioro-de-activos-generadores-y-no-generadores-de-efectivo": {"archivo": "deterioro_activos_generadores_no_generadores.json", "estado": "explicacion_detallada"},
    "estados-financieros": {"archivo": "estados_financieros.json", "estado": "explicacion_detallada"},
    "estado-de-situacion-financiera": {"archivo": "estado_situacion_financiera.json", "estado": "explicacion_detallada"},
    "estado-de-resultados": {"archivo": "estado_resultados.json", "estado": "explicacion_detallada"},
    "estado-de-situacion-presupuestaria": {"archivo": "estado_situacion_presupuestaria.json", "estado": "explicacion_detallada"},
    "estado-de-flujos-de-efectivo": {"archivo": "estado_flujos_efectivo.json", "estado": "explicacion_detallada"},
    "estado-de-cambios-en-el-patrimonio-neto": {"archivo": "estado_cambios_patrimonio_neto.json", "estado": "explicacion_detallada"},
    "notas-a-los-estados-financieros": {"archivo": "notas_estados_financieros.json", "estado": "explicacion_detallada"},
    "informacion-financiera-por-segmentos": {"archivo": "informacion_financiera_segmentos.json", "estado": "explicacion_detallada"},
    "hechos-ocurridos-despues-de-la-fecha-de-presentacion": {"archivo": "hechos_posteriores_presentacion.json", "estado": "explicacion_detallada"},
    "estados-financieros-consolidados": {"archivo": "estados_financieros_consolidados.json", "estado": "explicacion_detallada"},
    "estados-financieros-separados": {"archivo": "estados_financieros_separados.json", "estado": "explicacion_detallada"},
    "combinacion-de-entidades": {"archivo": "combinacion_de_entidades.json", "estado": "explicacion_detallada"},
    "reglas-de-operatoria-contable": {"archivo": "reglas_operatoria_contable.json", "estado": "explicacion_detallada"},
}
PILOT_IDS = {"errores", "estimaciones-contables", "politicas-contables"}
GROUPS = [
    ("orientacion", "Orientación y documento", "Introducción, vigencia, fuente y modo de uso."),
    ("marco-conceptual", "Marco Conceptual", "Capítulo I."),
    ("normas-por-materia", "Normas por materia", "Capítulo II, con un acceso individual para cada acápite."),
    ("estados-financieros", "Estados financieros e información", "Capítulo III y sus materias."),
    ("operatoria", "Operatoria contable", "Capítulo IV."),
    ("glosario", "Glosario normativo", "Capítulo V."),
]
CHAPTER_GROUPS = {
    "1": "marco-conceptual",
    "2": "normas-por-materia",
    "3": "estados-financieros",
    "4": "operatoria",
    "5": "glosario",
}
ROMAN = {"1": "I", "2": "II", "3": "III", "4": "IV", "5": "V"}
ALLOWED_BLOCKS = {"parrafo", "lista", "pasos", "tabla", "ejemplo", "alerta"}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def search_text(value: str) -> str:
    decomposed = unicodedata.normalize("NFD", value.lower())
    without_marks = "".join(char for char in decomposed if unicodedata.category(char) != "Mn")
    return re.sub(r"\s+", " ", without_marks).strip()


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def chapter_title(unit: dict) -> str:
    number = str(unit["metadatos"].get("numero_capitulo", ""))
    lines = [line.strip() for line in unit["texto_extraido"].splitlines() if line.strip()]
    title = " ".join(lines[1:]) if len(lines) > 1 else unit["rotulo_visible"]
    return f"Capítulo {ROMAN.get(number, number)}: {title}"


def flatten_block(block: dict) -> str:
    values = []
    for key in ("titulo", "texto", "resultado"):
        if block.get(key):
            values.append(block[key])
    for key in ("items", "supuestos", "desarrollo", "columnas"):
        values.extend(block.get(key, []))
    for row in block.get("filas", []):
        values.extend(row)
    return " ".join(values)


def generate_guided() -> dict:
    base = read_json(CANONICAL_DIR / "base_estructurada.json")
    markers = read_json(CANONICAL_DIR / "marcadores_pdf.json")
    units = base["unidades"]
    by_id = {unit["id"]: unit for unit in units}
    children = defaultdict(list)
    for unit in units:
        children[unit["padre_id"]].append(unit)
    for values in children.values():
        values.sort(key=lambda item: item["orden_lectura"])

    marker_index = {(clean_text(item["titulo"]).casefold(), item["pagina_pdf"]) for item in markers}
    marker_titles = {clean_text(item["titulo"]).casefold() for item in markers}

    def ancestors(unit: dict):
        parent_id = unit["padre_id"]
        while parent_id:
            parent = by_id[parent_id]
            yield parent
            parent_id = parent["padre_id"]

    def nearest(unit: dict, kind: str):
        if unit["tipo"] == kind:
            return unit
        return next((item for item in ancestors(unit) if item["tipo"] == kind), None)

    chapter_units = sorted(
        (unit for unit in units if unit["tipo"] == "capitulo"),
        key=lambda item: item["orden_lectura"],
    )
    chapter_by_id = {unit["id"]: unit for unit in chapter_units}
    acapites = sorted(
        (unit for unit in units if unit["tipo"] == "acapite"),
        key=lambda item: item["orden_lectura"],
    )
    if len(acapites) != 44:
        raise RuntimeError(f"Se esperaban 44 acápites; se obtuvieron {len(acapites)}")

    # Los marcadores se contrastan con el inventario canónico, sin sustituirlo.
    for acapite in acapites:
        title = clean_text(acapite["rotulo_visible"]).casefold()
        first_page = min(acapite["paginas_pdf"])
        if title not in marker_titles:
            raise RuntimeError(f"Acápite ausente en marcadores_pdf.json: {acapite['rotulo_visible']}")
        if (title, first_page) not in marker_index:
            raise RuntimeError(f"Página inicial discrepante en marcadores: {acapite['rotulo_visible']} / {first_page}")

    topic_by_unit = {}
    acapite_by_id = {unit["id"]: unit for unit in acapites}
    for unit in units:
        chapter = nearest(unit, "capitulo")
        acapite = nearest(unit, "acapite")
        if acapite:
            topic_id = acapite["id"].rsplit(":", 1)[-1]
        elif chapter:
            number = str(chapter["metadatos"]["numero_capitulo"])
            topic_id = f"capitulo-{number}"
        else:
            topic_id = "orientacion-documento"
        if unit["id"] in topic_by_unit:
            raise RuntimeError(f"Unidad duplicada: {unit['id']}")
        topic_by_unit[unit["id"]] = topic_id

    topic_units = defaultdict(list)
    for unit in sorted(units, key=lambda item: item["orden_lectura"]):
        topic_units[topic_by_unit[unit["id"]]].append(unit["id"])

    editorial_content = {
        topic_id: read_json(CONTENT / settings["archivo"])
        for topic_id, settings in EDITORIAL_FILES.items()
    }
    for topic_id, content in editorial_content.items():
        if content["tema_id"] != topic_id or topic_id not in topic_units:
            raise RuntimeError(f"Materia editorial mal vinculada: {topic_id}")

    topics = []
    root_by_chapter = {}
    ordered_ids = ["orientacion-documento"]
    for chapter in chapter_units:
        number = str(chapter["metadatos"]["numero_capitulo"])
        root_id = f"capitulo-{number}"
        root_by_chapter[chapter["id"]] = root_id
        ordered_ids.append(root_id)
        ordered_ids.extend(
            unit["id"].rsplit(":", 1)[-1]
            for unit in children[chapter["id"]]
            if unit["tipo"] == "acapite"
        )

    def official_location(topic_id: str) -> tuple[str, str, str]:
        if topic_id == "orientacion-documento":
            return "Documento preliminar", "orientacion", "documento"
        if topic_id.startswith("capitulo-"):
            number = topic_id.split("-", 1)[1]
            chapter = next(item for item in chapter_units if str(item["metadatos"]["numero_capitulo"]) == number)
            return chapter_title(chapter), CHAPTER_GROUPS[number], "capitulo"
        acapite = acapite_by_id[f"cgr-resolucion-1-2026:acapite:{topic_id}"]
        chapter = nearest(acapite, "capitulo")
        number = str(chapter["metadatos"]["numero_capitulo"])
        return chapter_title(chapter), CHAPTER_GROUPS[number], "acapite"

    for order, topic_id in enumerate(ordered_ids, start=1):
        location, group_id, kind = official_location(topic_id)
        if topic_id == "orientacion-documento":
            title = "Orientación y documento"
        elif kind == "capitulo":
            title = location
        else:
            title = acapite_by_id[f"cgr-resolucion-1-2026:acapite:{topic_id}"]["rotulo_visible"]
        content = editorial_content.get(topic_id)
        unit_ids = topic_units[topic_id]
        pages = sorted({page for unit_id in unit_ids for page in by_id[unit_id]["paginas_pdf"]})
        section_index = []
        if content:
            seen_sections = set()
            for section in content["secciones"]:
                if section["seccion_id"] in seen_sections:
                    raise RuntimeError(f"Sección duplicada en {topic_id}: {section['seccion_id']}")
                seen_sections.add(section["seccion_id"])
                section_pages = sorted({page for uid in section["unidades_fuente"] for page in by_id[uid]["paginas_pdf"]})
                section_index.append({
                    "seccion_id": section["seccion_id"],
                    "titulo": section["titulo"],
                    "objetivo": section["objetivo"],
                    "unidades_fuente": section["unidades_fuente"],
                    "paginas_pdf": section_pages,
                })
        topics.append({
            "tema_id": topic_id,
            "titulo_oficial": title,
            "capitulo": location,
            "grupo_id": group_id,
            "tipo_materia": kind,
            "capitulo_raiz_id": None if kind == "documento" else (topic_id if kind == "capitulo" else root_by_chapter[nearest(acapite_by_id[f"cgr-resolucion-1-2026:acapite:{topic_id}"], "capitulo")["id"]]),
            "orden": order,
            "unidades_oficiales": unit_ids,
            "paginas_pdf": pages,
            "estado_explicacion": EDITORIAL_FILES[topic_id]["estado"] if content else "explicacion_pendiente",
            "resumen_orientacion": content["resumen_orientacion"] if content else (
                "Presentación, vigencia, fuente y lectura oficial de las páginas preliminares. La explicación pedagógica detallada está pendiente."
                if topic_id == "orientacion-documento"
                else f"Acceso a la estructura y al texto oficial segmentado de {title}. La explicación pedagógica detallada está pendiente."
            ),
            "secciones": section_index,
        })

    topic_ids = {topic["tema_id"] for topic in topics}
    if topic_ids != set(topic_units) or len(topics) != len(ordered_ids):
        raise RuntimeError("El mapa de materias no coincide con la asignación canónica")
    assigned = [uid for topic in topics for uid in topic["unidades_oficiales"]]
    if len(assigned) != 3005 or len(set(assigned)) != 3005 or set(assigned) != set(by_id):
        raise RuntimeError("Cobertura inválida: las 3.005 unidades deben aparecer exactamente una vez")

    # Validación editorial y enriquecimiento de páginas derivadas.
    enriched_content = {}
    editorial_search = []
    for topic_id, original in editorial_content.items():
        content = copy.deepcopy(original)
        for section in content["secciones"]:
            if not section.get("unidades_fuente") or not section.get("estado_revision_editorial"):
                raise RuntimeError(f"Sección sin trazabilidad o revisión: {topic_id}/{section['seccion_id']}")
            for unit_id in section["unidades_fuente"]:
                if unit_id not in by_id:
                    raise RuntimeError(f"Fuente inexistente: {unit_id}")
            section["paginas_pdf"] = sorted({page for uid in section["unidades_fuente"] for page in by_id[uid]["paginas_pdf"]})
            explanation_parts = [section["titulo"], section["objetivo"]]
            for relation in section.get("relaciones", []):
                if relation["tema_id"] not in topic_ids or relation["unidad_id"] not in by_id:
                    raise RuntimeError(f"Relación inválida en {topic_id}/{section['seccion_id']}")
            for block in section["bloques"]:
                if block["tipo"] not in ALLOWED_BLOCKS:
                    raise RuntimeError(f"Bloque no admitido: {block['tipo']}")
                if block["tipo"] == "ejemplo":
                    if not block.get("unidades_fuente") or not block.get("supuestos") or not block.get("resultado"):
                        raise RuntimeError(f"Ejemplo incompleto en {topic_id}/{section['seccion_id']}")
                    for unit_id in block["unidades_fuente"]:
                        if unit_id not in by_id:
                            raise RuntimeError(f"Fuente de ejemplo inexistente: {unit_id}")
                    editorial_search.append({
                        "id": f"{topic_id}:{section['seccion_id']}:ejemplo",
                        "tema_id": topic_id,
                        "seccion_id": section["seccion_id"],
                        "tipo": "ejemplo",
                        "titulo": block["titulo"],
                        "texto": flatten_block(block),
                        "texto_busqueda": search_text(flatten_block(block)),
                        "paginas_pdf": sorted({page for uid in block["unidades_fuente"] for page in by_id[uid]["paginas_pdf"]}),
                    })
                else:
                    explanation_parts.append(flatten_block(block))
            explanation_text = " ".join(part for part in explanation_parts if part)
            editorial_search.append({
                "id": f"{topic_id}:{section['seccion_id']}:explicacion",
                "tema_id": topic_id,
                "seccion_id": section["seccion_id"],
                "tipo": "explicacion",
                "titulo": section["titulo"],
                "texto": explanation_text,
                "texto_busqueda": search_text(explanation_text),
                "paginas_pdf": section["paginas_pdf"],
            })
        enriched_content[topic_id] = content

    groups = []
    for group_id, title, description in GROUPS:
        ids = [topic["tema_id"] for topic in topics if topic["grupo_id"] == group_id]
        principal = "orientacion-documento" if group_id == "orientacion" else next(
            topic["tema_id"] for topic in topics if topic["grupo_id"] == group_id and topic["tipo_materia"] == "capitulo"
        )
        groups.append({"grupo_id": group_id, "titulo": title, "descripcion": description, "tema_principal_id": principal, "temas": ids})

    topic_by_id = {topic["tema_id"]: topic for topic in topics}
    for index, topic in enumerate(topics):
        topic["anterior_id"] = topics[index - 1]["tema_id"] if index else None
        topic["siguiente_id"] = topics[index + 1]["tema_id"] if index + 1 < len(topics) else None

    references = base["referencias_internas"]
    pages = sorted({page for unit in units for page in unit["paginas_pdf"]})
    glossary = [unit for unit in units if unit["tipo"] == "definicion_glosario"]
    internal = [ref for ref in references if ref["ambito"] == "interno" and ref["estado_resolucion"] == "resuelta"]
    external = [ref for ref in references if ref["ambito"] == "externo"]
    if (len(pages), len(glossary), len(references), len(internal), len(external)) != (234, 120, 186, 169, 17):
        raise RuntimeError("Los totales canónicos de páginas, glosario o referencias no coinciden")

    detailed_topics = [
        topic for topic in topics
        if topic["tipo_materia"] == "acapite"
        and topic["estado_explicacion"] in {"piloto_detallado", "explicacion_detallada"}
    ]
    pending_count = sum(
        topic["tipo_materia"] == "acapite" and topic["estado_explicacion"] == "explicacion_pendiente"
        for topic in topics
    )
    detailed_titles = ", ".join(topic["titulo_oficial"] for topic in detailed_topics)
    mapa = {
        "documento_id": base["documento_id"],
        "titulo_documento": "Sistema de Contabilidad General de la Nación — Resolución N° 1, de 2026, CGR",
        "estado": "modulo_normativa_guiada_lote_01_marco_conceptual_operativo",
        "aplicacion_obligatoria_desde": base["temporalidad"]["aplicacion_obligatoria_desde"],
        "cobertura": {
            "paginas": len(pages),
            "unidades": len(units),
            "definiciones_glosario": len(glossary),
            "referencias": len(references),
            "referencias_internas": len(internal),
            "referencias_externas": len(external),
            "acapites": len(acapites),
            "materias_piloto": len(PILOT_IDS),
            "materias_detalladas": len(detailed_topics),
            "acapites_explicacion_pendiente": pending_count,
        },
        "grupos": groups,
        "temas": topics,
        "unidad_a_tema": topic_by_unit,
    }
    payload = {
        "mapa": mapa,
        "materias": enriched_content,
        "busqueda_editorial": editorial_search,
        "limitaciones": [
            f"La explicación detallada cubre {detailed_titles}.",
            "El resto ofrece lectura oficial jerárquica y explicación pendiente.",
            "El contenido pedagógico no es un documento oficial ni una interpretación de la CGR.",
            "Ante cualquier diferencia prevalece el documento oficial.",
        ],
    }

    matrix = []
    for topic in topics:
        content = enriched_content.get(topic["tema_id"])
        matrix.append({
            "tema_id": topic["tema_id"],
            "titulo_oficial": topic["titulo_oficial"],
            "capitulo": topic["capitulo"],
            "orden": topic["orden"],
            "unidades_oficiales": topic["unidades_oficiales"],
            "cantidad_unidades": len(topic["unidades_oficiales"]),
            "paginas_pdf": topic["paginas_pdf"],
            "estado_explicacion": topic["estado_explicacion"],
            "secciones_disponibles": [
                {
                    "seccion_id": section["seccion_id"],
                    "titulo": section["titulo"],
                    "fuentes_citadas": section["unidades_fuente"],
                    "paginas_pdf": section["paginas_pdf"],
                }
                for section in (content["secciones"] if content else [])
            ],
            "fuentes_citadas": sorted({uid for section in (content["secciones"] if content else []) for uid in section["unidades_fuente"]}) if content else [],
        })

    write_json(CONTENT / "mapa_temas.json", mapa)
    write_json(DATA / "normativa_guiada.json", payload)
    write_json(CONTROLS / "matriz_contenido_normativa_guiada.json", {
        "estado": "matriz_generada_desde_base_y_editorial",
        "cobertura": mapa["cobertura"],
        "materias": matrix,
    })
    return payload


if __name__ == "__main__":
    result = generate_guided()
    print(json.dumps({
        "resultado": "normativa_guiada_generada",
        "cobertura": result["mapa"]["cobertura"],
        "temas": len(result["mapa"]["temas"]),
        "entradas_editoriales_busqueda": len(result["busqueda_editorial"]),
    }, ensure_ascii=False, indent=2))
