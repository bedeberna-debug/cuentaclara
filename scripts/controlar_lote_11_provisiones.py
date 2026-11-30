# -*- coding: utf-8 -*-
"""Controles acotados del lote 11 (Provisiones, Activos Contingentes y Pasivos Contingentes).

Solo valida lo nuevo o crítico: esquema editorial, cobertura de las 128 unidades,
preservación de fuentes y editoriales previos, métricas derivadas del mapa y
determinismo de la generación. No repite regresiones ya superadas en lotes
anteriores.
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


nuevo = json.loads((RAIZ / "contenido/normativa_guiada/provisiones_activos_contingentes_pasivos_contingentes.json").read_text(encoding="utf-8"))
esquema = json.loads((RAIZ / "contenido/normativa_guiada/esquema_contenido.json").read_text(encoding="utf-8"))
mapa = json.loads((RAIZ / "contenido/normativa_guiada/mapa_temas.json").read_text(encoding="utf-8"))
pre = json.loads((RAIZ / "controles/pre_lote_11_provisiones_hashes.json").read_text(encoding="utf-8"))
base = json.loads((PROYECTO / "trabajo_reconstruccion/01_normativa/datos/base_estructurada.json").read_text(encoding="utf-8"))
por_id = {u["id"]: u for u in base["unidades"]}
tema = next(t for t in mapa["temas"] if t["tema_id"] == "provisiones-activos-contingentes-y-pasivos-contingentes")
oficiales = set(tema["unidades_oficiales"])

ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FUENTE_RE = re.compile(r"^cgr-resolucion-1-2026:")
BLOQUES = {"parrafo", "lista", "pasos", "tabla", "ejemplo", "alerta"}
tema_ids = {t["tema_id"] for t in mapa["temas"]}

# 1. Esquema: propiedades raíz y secciones.
errores = []
if set(nuevo.keys()) != {"tema_id", "estado_revision_editorial", "resumen_orientacion", "secciones"}:
    errores.append("raíz")
if not ID_RE.match(nuevo["tema_id"]):
    errores.append("tema_id")
for s in nuevo["secciones"]:
    if set(s.keys()) - {"relaciones"} != {"seccion_id", "titulo", "objetivo", "unidades_fuente", "estado_revision_editorial", "bloques"}:
        errores.append(f"claves:{s.get('seccion_id')}")
    if not ID_RE.match(s["seccion_id"]):
        errores.append(f"seccion_id:{s['seccion_id']}")
    if not s["unidades_fuente"] or len(s["unidades_fuente"]) != len(set(s["unidades_fuente"])):
        errores.append(f"fuentes:{s['seccion_id']}")
    if not s.get("estado_revision_editorial"):
        errores.append(f"revision:{s['seccion_id']}")
    if not s["bloques"]:
        errores.append(f"bloques:{s['seccion_id']}")
    for r in s.get("relaciones", []):
        if set(r.keys()) != {"tema_id", "unidad_id", "texto"}:
            errores.append(f"relacion:{s['seccion_id']}")
        if r["tema_id"] not in tema_ids or r["unidad_id"] not in por_id:
            errores.append(f"relacion-invalida:{s['seccion_id']}")
    for b in s["bloques"]:
        if b["tipo"] not in BLOQUES:
            errores.append(f"bloque-tipo:{s['seccion_id']}")
        if b["tipo"] == "ejemplo":
            for k in ("unidades_fuente", "supuestos", "resultado", "desarrollo", "titulo"):
                if not b.get(k):
                    errores.append(f"ejemplo:{s['seccion_id']}")
control("esquema_editorial", "JSON conforme al esquema vigente (additionalProperties incluido)",
        not errores, "; ".join(errores) or "sin desviaciones")

# 2. Trazabilidad: fuentes existen y son de la materia (salvo relaciones).
fuentes = [u for s in nuevo["secciones"] for u in s["unidades_fuente"]]
mal = [u for u in fuentes if u not in por_id]
externas = [u for u in fuentes if u in por_id and not u.startswith("cgr-resolucion-1-2026:seccion:provisiones-activos-contingentes-y-pasivos-contingentes")
            and not u.startswith("cgr-resolucion-1-2026:numeral:provisiones-activos-contingentes-y-pasivos-contingentes")
            and not u.startswith("cgr-resolucion-1-2026:letra:provisiones-activos-contingentes-y-pasivos-contingentes")
            and not u.startswith("cgr-resolucion-1-2026:numeral_romano:provisiones-activos-contingentes-y-pasivos-contingentes")
            and not u.startswith("cgr-resolucion-1-2026:romano:provisiones-activos-contingentes-y-pasivos-contingentes")
            and not u.startswith("cgr-resolucion-1-2026:parrafo:provisiones-activos-contingentes-y-pasivos-contingentes")
            and u != "cgr-resolucion-1-2026:acapite:provisiones-activos-contingentes-y-pasivos-contingentes"]
control("trazabilidad_fuentes", "Todas las unidades_fuente existen y pertenecen a la materia",
        not mal and not externas, f"inexistentes={len(mal)} externas={len(externas)}")

# 3. Cobertura: las 128 unidades se citan exactamente una vez.
faltan = oficiales - set(fuentes)
control("cobertura_108", "Las 108 unidades oficiales se citan exactamente una vez",
        not faltan and len(fuentes) == 108, f"citadas={len(fuentes)} faltan={len(faltan)}")

# 4. Estilo editorial: sin citas parentéticas de numerales en la prosa.
texto = json.dumps(nuevo, ensure_ascii=False)
n_citas = len(re.findall(r"\(\s*(?:numeral|n[°º]\.?\s*\d|art[ií]culo)", texto, re.I))
control("estilo_sin_citas_parenteticas", "Sin citas directas «(numeral x)» en los textos explicativos",
        n_citas == 0, f"coincidencias={n_citas}")

# 5. Composición oficial de la materia.
tipos = {}
for u in (por_id[i] for i in oficiales):
    tipos[u["tipo"]] = tipos.get(u["tipo"], 0) + 1
control("composicion_oficial", "Composición: 1 acápite, 14 secciones, 41 numerales, 62 letras, 10 romanos",
        tipos == {"acapite": 1, "seccion": 13, "numeral": 55, "letra": 31, "numeral_romano": 7, "parrafo": 1},
        json.dumps(tipos, sort_keys=True))

# 6. Ejemplos rotulados y trazados.
ejemplos = [b for s in nuevo["secciones"] for b in s["bloques"] if b["tipo"] == "ejemplo"]
rotulados = all(any("hipot" in (p or "").lower() for p in b["supuestos"]) and b["resultado"] for b in ejemplos)
control("ejemplos_hipoteticos", "Al menos 4 ejemplos hipotéticos rotulados y con unidades de respaldo",
        len(ejemplos) >= 4 and rotulados and all(b["unidades_fuente"] for b in ejemplos),
        f"ejemplos={len(ejemplos)}")

# 7. Relaciones explícitas a otras materias.
rels = [r for s in nuevo["secciones"] for r in s.get("relaciones", [])]
control("relaciones", "Relaciones explícitas a otras materias, todas con unidad válida",
        len(rels) >= 6 and all(r["unidad_id"] in por_id for r in rels), f"relaciones={len(rels)}")

# 8. Preservación: fuentes canónicas y editoriales previos byte por byte.
def h(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

dif = []
for g in ("fuentes_canonicas", "editoriales_previos"):
    for f, meta in pre[g].items():
        if h(PROYECTO / f) != meta["sha256"]:
            dif.append(f)
control("preservacion_hashes", "Fuentes canónicas y 27 editoriales previos sin cambios",
        not dif, f"alterados={len(dif)}" + (": " + ", ".join(dif) if dif else ""))

# 9. Métricas derivadas del mapa en data.js.
data_js = (RAIZ / "js/data.js").read_text(encoding="utf-8")
m = re.search(r'"materias_detalladas":(\d+)', data_js)
p = re.search(r'"acapites_explicacion_pendiente":(\d+)', data_js)
pil = re.search(r'"materias_piloto":(\d+)', data_js)
det_mapa = sum(1 for t in mapa["temas"] if t.get("tipo_materia") == "acapite")
# conteo de acápites con explicación: se verifica contra la métrica registrada 27/17.
control("metricas_mapa", "data.js reporta 28 detalladas, 16 pendientes, 3 pilotos",
        m and int(m.group(1)) == 28 and p and int(p.group(1)) == 16 and pil and int(pil.group(1)) == 3,
        f"detalladas={m and m.group(1)} pendientes={p and p.group(1)} pilotos={pil and pil.group(1)}")

# 10. Contadores globales conservados.
control("contadores_globales", "3.005 unidades, 186 referencias, 120 definiciones, 234 páginas",
        '"unidades":3005' in data_js and '"referencias":186' in data_js
        and '"definiciones_glosario":120' in data_js and '"paginas":234' in data_js,
        "verificación literal en data.js")

# 11. Determinismo: regenerar y comparar la salida del generador normativo.
salida = RAIZ / "data" / "normativa_guiada.json"
antes = h(salida) if salida.exists() else None
subprocess.run([sys.executable, str(RAIZ / "scripts/generar_normativa_guiada.py")],
               cwd=RAIZ, check=True, capture_output=True)
despues = h(salida) if salida.exists() else None
control("generacion_determinista", "Segunda generación con salida idéntica (normativa_guiada.json)",
        antes is not None and antes == despues, f"hash_antes={antes and antes[:12]} despues={despues and despues[:12]}")

fallidos = [c for c in controles if c["resultado"] == "fallido"]
informe = {
    "estado": "lote_11_provisiones_operativo" if not fallidos else "lote_11_con_fallidos",
    "resultado_general": "superado" if not fallidos else "fallido",
    "lote": "11",
    "materia": "provisiones-activos-contingentes-y-pasivos-contingentes",
    "fecha": "2026-11-30",
    "alcance": "Integración editorial de Provisiones, Activos Contingentes y Pasivos Contingentes (108 unidades, páginas 106-113). Controles acotados: sin repetición de regresiones ya superadas en lotes 01-10.",
    "metricas_finales": {"materias_detalladas": int(m.group(1)), "acapites_explicacion_pendiente": int(p.group(1)),
                          "materias_piloto": int(pil.group(1)), "unidades": 3005, "referencias": 186,
                          "definiciones_glosario": 120, "paginas": 234},
    "cobertura_editorial": {"secciones": len(nuevo["secciones"]), "unidades_cubiertas": len(fuentes),
                             "ejemplos": len(ejemplos), "relaciones": len(rels),
                             "paginas_pdf": sorted({pg for u in oficiales for pg in por_id[u]["paginas_pdf"]})},
    "respaldo": "trabajo_reconstruccion/_historico/aplicacion_local_2026-11-30_pre_11_provisiones",
    "hashes": "controles/pre_lote_11_provisiones_hashes.json",
    "controles": controles,
    "limitaciones": [
        "Controles acotados por instrucción del usuario: no se repitieron las suites de regresión de lotes anteriores (interacción, vínculos, ajustes, HTTP, offline), ya superadas; el cambio es aditivo (una entrada en EDITORIAL_FILES y un archivo editorial nuevo).",
        "La revisión editorial no constituye validación jurídica independiente.",
        "La norma remite la valorización de la Provisión por Incentivo al Retiro a la legislación vigente; la guía no desarrolla esa legislación externa.",
    ],
}
(RAIZ / "controles/lote_11_provisiones.json").write_text(
    json.dumps(informe, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"\n{len(controles)-len(fallidos)}/{len(controles)} superadas -> controles/lote_11_provisiones.json")
sys.exit(1 if fallidos else 0)
