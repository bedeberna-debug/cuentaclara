# -*- coding: utf-8 -*-
"""Controles acotados del lote 12 (Arrendamientos).

Valida únicamente lo nuevo o crítico: esquema editorial, cobertura de las
128 unidades, relaciones, preservación de fuentes y editoriales previos,
métricas derivadas del mapa, paquete de consulta y determinismo. No repite
regresiones ya superadas en lotes anteriores.
"""
import hashlib
import json
import pathlib
import re
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
PROYECTO = RAIZ.parent
controles = []


def control(cid, descripcion, ok, detalle=""):
    controles.append({"id": cid, "descripcion": descripcion,
                      "resultado": "superado" if ok else "fallido", "detalle": detalle})
    print(("OK  " if ok else "FAIL") + f" {cid}: {detalle}")


def h(ruta):
    return hashlib.sha256(pathlib.Path(ruta).read_bytes()).hexdigest()


nuevo = json.loads((RAIZ / "contenido/normativa_guiada/arrendamientos.json").read_text(encoding="utf-8"))
mapa = json.loads((RAIZ / "contenido/normativa_guiada/mapa_temas.json").read_text(encoding="utf-8"))
pre = json.loads((RAIZ / "controles/pre_lote_12_arrendamientos_hashes.json").read_text(encoding="utf-8"))
base = json.loads((PROYECTO / "trabajo_reconstruccion/01_normativa/datos/base_estructurada.json").read_text(encoding="utf-8"))
paquete = json.loads((RAIZ / "data/normativa_guiada.json").read_text(encoding="utf-8"))
por_id = {u["id"]: u for u in base["unidades"]}
tema = next(t for t in mapa["temas"] if t["tema_id"] == "arrendamientos")
oficiales = set(tema["unidades_oficiales"])

ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
BLOQUES = {"parrafo", "lista", "pasos", "tabla", "ejemplo", "alerta"}
tema_ids = {t["tema_id"] for t in mapa["temas"]}
unidad_a_tema = mapa["unidad_a_tema"]

# 1. Esquema: propiedades raíz, secciones, bloques y relaciones.
errores = []
if set(nuevo.keys()) != {"tema_id", "estado_revision_editorial", "resumen_orientacion", "secciones"}:
    errores.append("raíz")
if nuevo.get("tema_id") != "arrendamientos" or not ID_RE.match(nuevo["tema_id"]):
    errores.append("tema_id")
for s in nuevo["secciones"]:
    sid = s.get("seccion_id", "")
    if set(s.keys()) - {"relaciones"} != {"seccion_id", "titulo", "objetivo", "unidades_fuente", "estado_revision_editorial", "bloques"}:
        errores.append(f"claves:{sid}")
    if not ID_RE.match(sid):
        errores.append(f"seccion_id:{sid}")
    if not s.get("unidades_fuente") or len(s["unidades_fuente"]) != len(set(s["unidades_fuente"])):
        errores.append(f"fuentes:{sid}")
    if not s.get("estado_revision_editorial") or not s.get("bloques"):
        errores.append(f"estructura:{sid}")
    for r in s.get("relaciones", []):
        if set(r.keys()) != {"tema_id", "unidad_id", "texto"}:
            errores.append(f"relacion-claves:{sid}")
        elif r["tema_id"] not in tema_ids or r["unidad_id"] not in por_id:
            errores.append(f"relacion-destino:{sid}")
    for b in s["bloques"]:
        if b.get("tipo") not in BLOQUES:
            errores.append(f"bloque-tipo:{sid}")
        if b.get("tipo") == "ejemplo":
            for k in ("unidades_fuente", "supuestos", "resultado", "desarrollo", "titulo"):
                if not b.get(k):
                    errores.append(f"ejemplo:{sid}")
control("esquema_editorial", "JSON conforme al esquema vigente y al modelo de bloques admitido",
        not errores, "; ".join(errores) or "sin desviaciones")

# 2. Trazabilidad: fuentes existen y pertenecen exclusivamente a Arrendamientos.
fuentes = [u for s in nuevo["secciones"] for u in s["unidades_fuente"]]
mal = [u for u in fuentes if u not in por_id]
externas = [u for u in fuentes if u in por_id and u not in oficiales]
control("trazabilidad_fuentes", "Todas las unidades_fuente existen y pertenecen a la materia",
        not mal and not externas, f"inexistentes={len(mal)} externas={len(externas)}")

# 3. Cobertura: las 128 unidades se citan exactamente una vez.
faltan = oficiales - set(fuentes)
control("cobertura_128", "Las 128 unidades oficiales se citan exactamente una vez",
        not faltan and len(fuentes) == 128, f"citadas={len(fuentes)} faltan={len(faltan)}")

# 4. Estilo editorial vigente: sin citas directas parentéticas de numerales u artículos.
texto = json.dumps(nuevo, ensure_ascii=False)
n_citas = len(re.findall(r"\(\s*(?:numeral|n[°º]\.?\s*\d|art[ií]culo)", texto, re.I))
control("estilo_sin_citas_parenteticas", "Sin citas directas «(numeral x)» en los textos explicativos",
        n_citas == 0, f"coincidencias={n_citas}")

# 5. Composición oficial de la materia.
tipos = {}
for u in (por_id[i] for i in oficiales):
    tipos[u["tipo"]] = tipos.get(u["tipo"], 0) + 1
composicion_esperada = {"acapite": 1, "seccion": 23, "numeral": 50, "letra": 49, "parrafo": 1, "numeral_romano": 4}
control("composicion_oficial", "Composición: 1 acápite, 23 secciones, 50 numerales, 49 letras, 1 párrafo y 4 romanos",
        tipos == composicion_esperada, json.dumps(tipos, sort_keys=True))

# 6. Ejemplos hipotéticos rotulados y trazados.
ejemplos = [b for s in nuevo["secciones"] for b in s["bloques"] if b["tipo"] == "ejemplo"]
rotulados = all("hipot" in ((b.get("titulo") or "") + " " + (b.get("resultado") or "")).lower()
                for b in ejemplos)
control("ejemplos_hipoteticos", "Cuatro ejemplos hipotéticos rotulados y con unidades de respaldo",
        len(ejemplos) == 4 and rotulados and all(b["unidades_fuente"] for b in ejemplos),
        f"ejemplos={len(ejemplos)} rotulados={rotulados}")

# 7. Relaciones externas válidas contra el mapa.
rels = [r for s in nuevo["secciones"] for r in s.get("relaciones", [])]
rels_validas = all(r["unidad_id"] in por_id and unidad_a_tema.get(r["unidad_id"]) == r["tema_id"] for r in rels)
control("relaciones", "Relaciones explícitas a otras materias, con unidad y materia coherentes",
        len(rels) >= 6 and rels_validas, f"relaciones={len(rels)} invalidas={sum(not (r['unidad_id'] in por_id and unidad_a_tema.get(r['unidad_id']) == r['tema_id']) for r in rels)}")

# 8. Preservación de fuentes canónicas, 28 editoriales previos y respaldo.
dif = []
for grupo in ("fuentes_canonicas", "editoriales_previos"):
    for f, meta in pre[grupo].items():
        if h(PROYECTO / f) != meta["sha256"]:
            dif.append(f)
respaldo = pathlib.Path(pre["respaldo"]["ruta"])
respaldo_ok = respaldo.is_dir() and len([p for p in respaldo.rglob("*") if p.is_file()]) == pre["respaldo"]["archivos"]
control("preservacion_hashes", "Fuentes canónicas y 28 editoriales previos sin cambios; respaldo disponible",
        not dif and respaldo_ok, f"alterados={len(dif)}" + (": " + ", ".join(dif) if dif else "") + f"; respaldo={respaldo_ok}")

# 9. Métricas derivadas del mapa en data.js.
data_js = (RAIZ / "js/data.js").read_text(encoding="utf-8")
m = re.search(r'"materias_detalladas":(\d+)', data_js)
p = re.search(r'"acapites_explicacion_pendiente":(\d+)', data_js)
pil = re.search(r'"materias_piloto":(\d+)', data_js)
control("metricas_mapa", "data.js reporta 29 detalladas, 15 pendientes, 3 pilotos",
        m and int(m.group(1)) == 29 and p and int(p.group(1)) == 15 and pil and int(pil.group(1)) == 3,
        f"detalladas={m and m.group(1)} pendientes={p and p.group(1)} pilotos={pil and pil.group(1)}")

# 10. Contadores globales conservados.
control("contadores_globales", "3.005 unidades, 186 referencias, 120 definiciones, 234 páginas",
        '"unidades":3005' in data_js and '"referencias":186' in data_js
        and '"definiciones_glosario":120' in data_js and '"paginas":234' in data_js,
        "verificación literal en data.js")

# 11. Paquete de consulta integrado y trazable.
materia_paquete = paquete.get("materias", {}).get("arrendamientos", {})
busqueda_arr = [x for x in paquete.get("busqueda_editorial", []) if x.get("tema_id") == "arrendamientos"]
paginas_ok = True
for s in nuevo["secciones"]:
    empaquetada = next((x for x in materia_paquete.get("secciones", []) if x.get("seccion_id") == s["seccion_id"]), None)
    esperadas = sorted({pg for uid in s["unidades_fuente"] for pg in por_id[uid]["paginas_pdf"]})
    if not empaquetada or empaquetada.get("paginas_pdf") != esperadas:
        paginas_ok = False
control("paquete_consulta", "La materia y sus páginas derivadas están integradas en data/normativa_guiada.json",
        tema.get("estado_explicacion") == "explicacion_detallada"
        and len(materia_paquete.get("secciones", [])) == len(nuevo["secciones"])
        and len(busqueda_arr) > 0 and paginas_ok,
        f"estado={tema.get('estado_explicacion')} secciones={len(materia_paquete.get('secciones', []))} busqueda={len(busqueda_arr)} paginas_ok={paginas_ok}")

# 12. Determinismo: regenerar y comparar la salida del generador normativo.
salida = RAIZ / "data" / "normativa_guiada.json"
antes = h(salida) if salida.exists() else None
subprocess.run([sys.executable, str(RAIZ / "scripts/generar_normativa_guiada.py")],
               cwd=RAIZ, check=True, capture_output=True)
despues = h(salida) if salida.exists() else None
control("generacion_determinista", "Segunda generación con salida idéntica (normativa_guiada.json)",
        antes is not None and antes == despues, f"hash_antes={antes and antes[:12]} despues={despues and despues[:12]}")

fallidos = [c for c in controles if c["resultado"] == "fallido"]
informe = {
    "estado": "lote_12_arrendamientos_operativo" if not fallidos else "lote_12_con_fallidos",
    "resultado_general": "superado" if not fallidos else "fallido",
    "lote": "12",
    "materia": "arrendamientos",
    "fecha": "2026-11-30",
    "alcance": "Integración editorial de Arrendamientos (128 unidades, páginas 91-99). Controles acotados: sin repetición de regresiones ya superadas en lotes anteriores.",
    "metricas_finales": {"materias_detalladas": int(m.group(1)), "acapites_explicacion_pendiente": int(p.group(1)),
                          "materias_piloto": int(pil.group(1)), "unidades": 3005, "referencias": 186,
                          "definiciones_glosario": 120, "paginas": 234},
    "cobertura_editorial": {"secciones": len(nuevo["secciones"]), "unidades_cubiertas": len(fuentes),
                             "ejemplos": len(ejemplos), "relaciones": len(rels),
                             "paginas_pdf": sorted({pg for u in oficiales for pg in por_id[u]["paginas_pdf"]})},
    "respaldo": "trabajo_reconstruccion/_historico/aplicacion_local_2026-11-30_pre_12_arrendamientos",
    "hashes": "controles/pre_lote_12_arrendamientos_hashes.json",
    "controles": controles,
    "limitaciones": [
        "Controles acotados por instrucción del usuario: no se repitieron las suites de regresión de lotes anteriores (interacción, vínculos, ajustes, HTTP, offline), ya superadas; el cambio es aditivo (una entrada en EDITORIAL_FILES y un archivo editorial nuevo).",
        "La revisión editorial no constituye validación jurídica independiente.",
        "La contabilización específica de la entrega de un activo en arrendamiento financiero requiere instrucciones de la Contraloría General; esta guía no crea un asiento modelo.",
    ],
}
(RAIZ / "controles/lote_12_arrendamientos.json").write_text(
    json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"\n{len(controles)-len(fallidos)}/{len(controles)} superadas -> controles/lote_12_arrendamientos.json")
sys.exit(1 if fallidos else 0)
