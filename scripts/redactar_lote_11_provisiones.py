# -*- coding: utf-8 -*-
"""Construye contenido/normativa_guiada/provisiones_activos_contingentes_pasivos_contingentes.json.

Cada una de las 108 unidades oficiales del acápite se asigna a exactamente una
sección editorial, derivando la lista de fuentes desde la jerarquía real de la
base estructurada. La prosa no usa citas parentéticas de numerales: la
trazabilidad se apoya en unidades_fuente y en la navegación oficial.
"""
import json
import pathlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
UNIS = json.loads((RAIZ / "controles/_tmp_unidades_pr.json").read_text(encoding="utf-8"))

TOPIC = "provisiones-activos-contingentes-y-pasivos-contingentes"
A = f"cgr-resolucion-1-2026:acapite:{TOPIC}"


def sec(sid):
    return f"cgr-resolucion-1-2026:seccion:{TOPIC}:{sid}"


hijos = {}
for u in UNIS:
    hijos.setdefault(u["padre"], []).append(u["id"])
for k in hijos:
    hijos[k].sort()


def bloque(sid):
    """IDs de una sección oficial incluyendo la sección y todos sus descendientes."""
    raiz = sec(sid)
    ids = [raiz]
    pila = [raiz]
    while pila:
        padre = pila.pop()
        for h in hijos.get(padre, []):
            ids.append(h)
            pila.append(h)
    return ids


def combo(*sids, con_acapite_raiz=False):
    ids = [A] if con_acapite_raiz else []
    for s in sids:
        ids += bloque(s)
    return ids


def parrafo(texto, fuentes=None):
    b = {"tipo": "parrafo", "texto": texto}
    if fuentes:
        b["unidades_fuente"] = fuentes
    return b


def lista(items, fuentes=None):
    b = {"tipo": "lista", "items": items}
    if fuentes:
        b["unidades_fuente"] = fuentes
    return b


def alerta(texto, fuentes=None):
    b = {"tipo": "alerta", "texto": texto}
    if fuentes:
        b["unidades_fuente"] = fuentes
    return b


def ejemplo(titulo, supuestos, desarrollo, resultado, fuentes):
    return {
        "tipo": "ejemplo",
        "titulo": titulo,
        "supuestos": supuestos,
        "desarrollo": desarrollo,
        "resultado": resultado,
        "unidades_fuente": fuentes,
    }


def relacion(tema_id, unidad_id, texto):
    return {"tema_id": tema_id, "unidad_id": unidad_id, "texto": texto}


N = lambda n: f"cgr-resolucion-1-2026:numeral:{TOPIC}:{n}"

secciones = [
    {
        "seccion_id": "pr-alcance-y-concepto",
        "titulo": "Alcance y concepto de provisión",
        "objetivo": "Delimitar a qué obligaciones se aplica la norma y explicar qué es una provisión, de dónde nace la obligación y cómo se distingue de otros pasivos.",
        "unidades_fuente": combo("alcance", "provisiones", "concepto", con_acapite_raiz=True),
        "estado_revision_editorial": "lote_11_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("Las Normas aplican al Gobierno Central y a las Municipalidades. Sus criterios rigen para todas las provisiones, con tres exclusiones: las asociadas a beneficios a los empleados, las asociadas a beneficios sociales y las que hayan sido tratadas en otra norma. Antes de aplicar esta materia conviene descartar que la obligación pertenezca a una de esas materias específicas."),
            parrafo("Una provisión es un pasivo: constituye una obligación presente y es probable que, para liquidarla, la entidad tenga que desprenderse de recursos que incorporen beneficios económicos o potencial de servicio. Nace de una obligación de tipo legal o implícita de la entidad, cuyo monto o vencimiento es incierto."),
            lista([
                "Un contrato.",
                "Legislación.",
                "Otra causa de tipo legal.",
            ]),
            lista([
                "Debido a un patrón de comportamiento establecido en el pasado, a políticas de la entidad que son de dominio público o a una declaración efectuada de forma suficientemente concreta, la entidad haya puesto de manifiesto ante terceros que está dispuesta a aceptar cierto tipo de responsabilidades.",
                "Como consecuencia de lo anterior, la entidad haya creado una expectativa válida, ante aquellos terceros con los que debe cumplir sus compromisos o responsabilidades.",
            ]),
            parrafo("Las provisiones se distinguen de otros pasivos, tales como los acreedores comerciales y otras obligaciones devengadas, por la incertidumbre acerca del momento del vencimiento o de la cuantía de los desembolsos futuros. Esa incertidumbre es la señal distintiva: si monto y vencimiento son ciertos, la obligación no es una provisión en sentido estricto."),
            alerta("La obligación puede ser implícita: no se requiere un contrato ni una ley expresa. Basta con que la propia conducta de la entidad, sostenida en el tiempo o anunciada de forma concreta, haya creado una expectativa válida de asumir la responsabilidad ante terceros."),
        ],
        "relaciones": [
            relacion("beneficios-a-los-empleados", "cgr-resolucion-1-2026:acapite:beneficios-a-los-empleados",
                     "Las provisiones asociadas a beneficios a los empleados quedan excluidas del alcance de esta materia y se rigen por su propia norma; la delimitación del alcance sigue esa exclusión."),
            relacion("beneficios-sociales", "cgr-resolucion-1-2026:acapite:beneficios-sociales",
                     "Las provisiones asociadas a beneficios sociales también se excluyen de este alcance; los pasivos por planes de beneficios sociales se reconocen y miden en esa materia."),
            relacion("estado-de-situacion-financiera", "cgr-resolucion-1-2026:acapite:estado-de-situacion-financiera",
                     "La provisión es un pasivo que se presenta en el estado de situación financiera cuando se cumplen las condiciones de reconocimiento; la definición de pasivo del marco se aplica aquí con las reglas específicas de esta norma."),
        ],
    },
    {
        "seccion_id": "pr-reconocimiento",
        "titulo": "Reconocimiento de las provisiones",
        "objetivo": "Desarrollar las condiciones de reconocimiento, los supuestos especiales (contratos onerosos, litigios, reestructuraciones, desmantelamiento) y los límites al reconocimiento.",
        "unidades_fuente": combo("reconocimiento"),
        "estado_revision_editorial": "lote_11_editorial_completo_sin_validacion_juridica",
        "bloques": [
            lista([
                "La entidad tenga una obligación presente, ya sea legal o implícita, como resultado de un suceso pasado.",
                "La entidad tenga la probabilidad mayor, esto es, igual o mayor al cincuenta por ciento, de entregar recursos con la capacidad de generar beneficios económicos o potencial de servicio para pagar tal obligación.",
                "La entidad pueda hacer una estimación fiable del monto de la obligación.",
            ]),
            parrafo("En el caso extremadamente raro de que no se pueda hacer ninguna estimación fiable, se estará ante un pasivo que no puede ser objeto de reconocimiento; ello deberá ser debidamente justificado y revelado de acuerdo con la norma de Activos Contingentes y Pasivos Contingentes. Cuando existe una serie de obligaciones de similar naturaleza u originadas a partir de un mismo evento, la probabilidad de una salida de recursos se determina considerando esa clase de obligación como un todo."),
            parrafo("El suceso que da origen a la obligación es aquel que crea una obligación legal o implícita de tal manera que a la entidad no le queda otra alternativa que pagarla. Se reconocen como provisiones solo las obligaciones que provienen de hechos pasados cuya existencia sea independiente de las acciones futuras de la entidad. En los casos inusuales en que no queda claro si un suceso pasado originó una obligación presente, se evalúa si, de acuerdo con toda la evidencia disponible, existe una probabilidad mayor de que la entidad deberá responder por ella."),
            parrafo("Un suceso que no haya dado lugar al nacimiento inmediato de una obligación puede hacerlo en una fecha posterior por causa de cambios legales o por actuaciones de la entidad; también se consideran los aprobados que aún no hayan entrado en vigencia."),
            parrafo("Si una entidad tiene un contrato de carácter oneroso, las obligaciones presentes bajo tal contrato, después de deducir los montos recuperados, deben reconocerse y medirse como provisión. Un contrato oneroso es aquel en el cual los costos inevitables para cubrir las obligaciones establecidas en el contrato exceden los beneficios económicos o potencial de servicio que se espera recibir bajo el mismo, incluidos los valores recuperables."),
            alerta("Cada provisión debe utilizarse solo para afrontar los desembolsos para los cuales fue originalmente reconocida, y no se reconoce ninguna provisión para los gastos en que se necesite incurrir para que las actividades en marcha de la entidad continúen en el futuro: provisionar no es anticipar gastos operativos."),
            parrafo("Independiente de la fuente de financiamiento, la entidad obligada a pagar reconocerá la provisión por la totalidad de su monto. Cuando la entidad sea responsable de forma conjunta y solidaria frente a una obligación, reconocerá una provisión solo por la parte en que es probable una salida de recursos."),
            parrafo("Las provisiones que se originan en litigios pueden cumplir las condiciones de reconocimiento con anterioridad a que exista una sentencia ejecutoriada, sobre todo si existe información histórica que permita efectuar estimaciones respecto a probabilidades y posibles montos a pagar."),
            parrafo("Se reconocerá una provisión por costos de reestructuración solo cuando se cumplan las condiciones generales de reconocimiento. Una reestructuración es un programa planificado y controlado por la entidad cuyo efecto es un cambio significativo en el alcance de la actividad que lleva a cabo o en la manera en que tal actividad se lleva a cabo. La obligación implícita de proceder a una reestructuración surge solo cuando la entidad tiene un plan formal y detallado que identifique, al menos, la actividad o unidad de operaciones involucrada, las principales ubicaciones afectadas, la ubicación, función y número aproximado de empleados que serán indemnizados por prescindir de sus servicios, los desembolsos que se llevarán a cabo y cuándo se implementará el plan, y además ha producido una expectativa válida entre los afectados, ya sea por haber comenzado a implementar el plan o por haber anunciado sus principales características."),
            parrafo("La provisión por reestructuración debe incluir solo los desembolsos que surjan directamente de la reestructuración: aquellos que de forma simultánea están necesariamente impuestos por ella y no se encuentran asociados con las actividades que no se reestructuran."),
            parrafo("En el caso de los bienes de uso, los cambios en la provisión por desmantelamiento o rehabilitación del lugar, cuando sean consecuencia de cambios en las estimaciones o de un cambio en la tasa de descuento, aumentan o disminuyen los costos del activo correspondiente; si la disminución del pasivo excede el valor contable del activo, el exceso se reconocerá en el resultado del ejercicio; y como consecuencia del ajuste del activo, la base sujeta a depreciación deberá modificarse con el efecto correspondiente en las depreciaciones futuras."),
            ejemplo(
                "Reconocimiento de provisión por litigio",
                [
                    "Hechos hipotéticos: una municipalidad es demandada civilmente por daños derivados de la caída de un cerco perimetral de una dependencia municipal. Al cierre del ejercicio no existe sentencia ejecutoriada, pero la asesoría jurídica estima, con base en antecedentes históricos de causas similares, que es más probable que la entidad deba pagar, y el monto puede estimarse con fiabilidad en una franja razonable. Las cifras son ilustrativas.",
                    "Pregunta: ¿se reconoce una provisión al cierre?",
                ],
                [
                    "El suceso pasado, el colapso del cerco, creó una obligación presente frente al demandante: la entidad no tiene otra alternativa que responder por el daño.",
                    "Con la evidencia disponible, la probabilidad de entregar recursos es mayor, es decir, igual o superior al cincuenta por ciento.",
                    "La información histórica de causas similares permite hacer una estimación fiable del monto.",
                    "Las provisiones originadas en litigios pueden reconocerse antes de una sentencia ejecutoriada cuando se cumplen las condiciones generales.",
                ],
                "Se reconocen una provisión por el monto estimado y su contrapartida de gasto en el ejercicio del cierre. Conclusión limitada a los hechos supuestos.",
                [N(8), N(11), N(21)],
            ),
            ejemplo(
                "Provisión por reestructuración y expectativa válida",
                [
                    "Hechos hipotéticos: el concejo municipal aprueba cerrar una oficina descentralizada. La entidad prepara un plan formal que identifica la unidad afectada, sus ubicaciones, el número aproximado de funcionarios indemnizados, los desembolsos previstos y el calendario de implementación, y anuncia esas características al personal. A la fecha de cierre aún no se ha pagado ningún desembolso. Las cifras son ilustrativas.",
                    "Pregunta: ¿ha nacido la obligación que permite reconocer la provisión por costos de reestructuración?",
                ],
                [
                    "La medida es una reestructuración: un programa planificado y controlado por la entidad con un cambio significativo en el alcance de su actividad.",
                    "La obligación implícita de proceder no surge solo con la aprobación: exige un plan formal y detallado con los elementos mínimos que la fuente enumera.",
                    "El anuncio de las principales características del plan a los afectados crea la expectativa válida exigida.",
                    "La provisión incluirá solo los desembolsos que surjan directamente de la reestructuración y que no se asocien con actividades que no se reestructuran.",
                ],
                "Al cierre se reconoce la provisión por costos de reestructuración, limitada a los desembolsos directos e impuestos por el plan. Conclusión limitada a los hechos supuestos.",
                [N(22), N(23), N(24), N(26)],
            ),
        ],
        "relaciones": [
            relacion("estimaciones-contables", "cgr-resolucion-1-2026:acapite:estimaciones-contables",
                     "La condición de estimación fiable conecta con la materia de estimaciones contables: la provisión es el caso típico de pasivo cuyo monto se mide con incertidumbre y se revisa cuando cambian las circunstancias."),
            relacion("bienes-de-uso", "cgr-resolucion-1-2026:acapite:bienes-de-uso",
                     "Los cambios en la provisión por desmantelamiento o rehabilitación del lugar ajustan el costo del bien de uso y su base depreciable; el tratamiento específico de esa provisión se coordina con la materia de Bienes de Uso."),
            relacion("beneficios-a-los-empleados", "cgr-resolucion-1-2026:acapite:beneficios-a-los-empleados",
                     "Los empleados indemnizados por prescindir de sus servicios en una reestructuración conectan con los beneficios por término anticipado del vínculo laboral, cuyo reconocimiento sigue las reglas de esa materia."),
        ],
    },
    {
        "seccion_id": "pr-valorizacion-inicial",
        "titulo": "Valorización inicial de las provisiones",
        "objetivo": "Explicar la mejor estimación, los métodos de estimación según el tipo de obligación, el descuento a valor actual y el tratamiento de los reembolsos.",
        "unidades_fuente": combo("valorizacion-inicial"),
        "estado_revision_editorial": "lote_11_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("El monto reconocido como provisión debe ser la mejor estimación para pagar la obligación presente, es decir, el monto que racionalmente la entidad desembolsaría para extinguirla o transferirla a un tercero. Para llegar a esa mejor estimación deben considerarse los riesgos e incertidumbres que inevitablemente rodean muchos sucesos y circunstancias, con el objeto de no sobreestimar los ingresos o los activos, ni subestimar los gastos o los pasivos, evitando la duplicidad de ajustes. El juicio de la entidad se complementa con la experiencia en situaciones similares y, cuando corresponda, con informes de expertos."),
            {
                "tipo": "tabla",
                "titulo": "Métodos de estimación según el tipo de obligación",
                "columnas": ["Situación", "Método de estimación", "Regla de medición"],
                "filas": [
                    ["Obligación referida a un número amplio de casos", "Valor esperado", "Se estima la obligación presente promediando todos los posibles desenlaces por sus probabilidades asociadas."],
                    ["Obligación aislada", "Desenlace más probable", "La mejor estimación corresponde al desenlace individual más probable; si otros desenlaces posibles difieren significativamente, la mejor estimación puede ser una cuantía mayor o menor."],
                ],
                "unidades_fuente": [N(30), N(31)],
            },
            parrafo("Para provisiones de más de tres años, el monto debe ser el valor actual de los desembolsos que se espera sean necesarios para pagar la obligación, aplicando como tasa de descuento la tasa de endeudamiento del Fisco para un plazo de vencimiento análogo. No se aplica ningún tipo de descuento para las provisiones con vencimiento igual o inferior a ese periodo."),
            parrafo("Si la entidad tiene asegurado que una parte o la totalidad del desembolso necesario para liquidar la provisión le será reembolsado por un tercero, ese reembolso se considera un activo independiente y su monto no debe exceder al registrado en la provisión."),
            ejemplo(
                "Valor esperado frente a desenlace más probable",
                [
                    "Hechos hipotéticos: una entidad del Gobierno Central enfrenta, al cierre, diez demandas por montos similares por un mismo tipo de reclamo administrativo; para cada una, las probabilidades estimadas son: éxito del reclamo con cuantía alta, con cuantía media o rechazo, con porcentajes que la entidad documenta por experiencia histórica. Por separado, enfrenta una única demanda de mayor cuantía con dos desenlaces posibles muy distintos. Las cifras son ilustrativas.",
                    "Pregunta: ¿qué método de estimación corresponde a cada grupo?",
                ],
                [
                    "Las diez demandas constituyen una serie de obligaciones de similar naturaleza originadas a partir de un mismo evento: la probabilidad se considera para la clase como un todo.",
                    "Para ese grupo, la obligación se estima promediando todos los posibles desenlaces por sus probabilidades asociadas: el método del valor esperado.",
                    "La demanda aislada se mide por el desenlace individual más probable, sin descartar otros desenlaces; si difieren significativamente, la mejor estimación puede ser mayor o menor que ese desenlace.",
                    "Si alguna provisión venciera en más de tres años, su monto sería el valor actual de los desembolsos esperados, con la tasa de endeudamiento del Fisco para un plazo análogo.",
                ],
                "El grupo de demandas se mide por valor esperado y la demanda aislada por el desenlace más probable, ajustado si otros desenlaces difieren significativamente. Conclusión limitada a los hechos supuestos.",
                [N(10), N(30), N(31), N(32)],
            ),
        ],
        "relaciones": [],
    },
    {
        "seccion_id": "pr-valorizacion-posterior",
        "titulo": "Valorización posterior de las provisiones",
        "objetivo": "Explicar la revisión periódica, la reversión cuando ya no es probable el desembolso y el incremento por paso del tiempo de las provisiones descontadas.",
        "unidades_fuente": combo("valorizacion-posterior"),
        "estado_revision_editorial": "lote_11_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("Las provisiones se deben revisar al menos en cada fecha de presentación y ajustarse si corresponde, para reflejar la mejor estimación existente en ese momento. Si ya no es probable que, para liquidar la obligación, se vaya a requerir un flujo de salida de recursos, la provisión debe revertirse, con contrapartida en la cuenta de ajustes de provisiones correspondiente."),
            parrafo("Para las provisiones medidas a su valor actual, este aumentará en cada periodo para reflejar el paso del tiempo, utilizando la tasa de endeudamiento del Fisco. Ese incremento se reconoce como un gasto por intereses de forma periódica, por lo menos en cada fecha de presentación."),
            alerta("La reversión no es optativa: si la obligación deja de ser probable, la provisión debe revertirse en el periodo en que se constata el cambio, y el efecto del descuento se acumula como gasto por intereses hasta la fecha de presentación."),
        ],
        "relaciones": [],
    },
    {
        "seccion_id": "pr-informacion-a-revelar-provisiones",
        "titulo": "Información a revelar de las provisiones",
        "objetivo": "Organizar las revelaciones por clase de provisión: movimientos del periodo, descripción de la obligación y la excepción por disputas con terceros.",
        "unidades_fuente": combo("informacion-a-revelar"),
        "estado_revision_editorial": "lote_11_editorial_completo_sin_validacion_juridica",
        "bloques": [
            lista([
                "El valor en libros al inicio y al final del periodo.",
                "Las nuevas provisiones efectuadas en el periodo.",
                "Los incrementos en las provisiones existentes.",
                "Los montos aplicados contra la provisión durante el periodo, es decir, valores cargados y abonados contra ella.",
                "Los montos ajustados durante el periodo, producto de cambios en las estimaciones.",
                "El incremento durante el periodo en el monto descontado, resultante del paso del tiempo y del efecto de los cambios en la tasa de descuento.",
                "El monto no utilizado de las provisiones revertidas durante el periodo.",
            ]),
            parrafo("La fuente precisa, además, que no se requiere información comparativa para estas revelaciones."),
            lista([
                "Una breve descripción de la naturaleza de la obligación y del momento previsible en el tiempo en que se producirán las salidas de beneficios económicos o de potencial de servicio.",
                "Una indicación de las incertidumbres sobre el monto o vencimiento de dichos flujos de salida, revelando cuando sea necesario los principales supuestos tomados en relación con los hechos futuros.",
                "El monto de los reembolsos probables, expresando el valor de cualquier activo reconocido con respecto a dicho reembolso.",
            ]),
            parrafo("En casos poco frecuentes puede esperarse que la revelación del monto de una provisión, de alguna parte de la información requerida o de su totalidad perjudique la posición de la entidad en disputas con terceros; en tales casos no es preciso revelarla, pero la entidad deberá describir la naturaleza genérica del litigio y la razón por la cual no se ha revelado."),
        ],
        "relaciones": [],
    },
    {
        "seccion_id": "pr-contingentes-concepto",
        "titulo": "Activos y pasivos contingentes: concepto",
        "objetivo": "Delimitar el alcance de las reglas de contingentes y explicar qué se entiende por partida contingente.",
        "unidades_fuente": combo("activos-contingentes-y-pasivos-contingentes", "concepto-2"),
        "estado_revision_editorial": "lote_11_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("Los criterios de esta parte de la Norma son aplicables a activos y pasivos contingentes, con las mismas exclusiones del caso de las provisiones: quedan fuera los asociados a beneficios a los empleados, a beneficios sociales y los tratados en otra norma."),
            parrafo("El término contingente se utiliza para activos y pasivos que no se reconocen contablemente, porque su existencia será confirmada solo si sucede o no sucede uno o más eventos inciertos en el futuro que no están completamente bajo el control de la entidad; no obstante, sí debe efectuarse revelaciones respecto de ellos en notas a los estados financieros."),
            parrafo("Los activos y pasivos contingentes podrán agruparse de acuerdo con su naturaleza o considerarse de forma unitaria."),
        ],
        "relaciones": [
            relacion("notas-a-los-estados-financieros", "cgr-resolucion-1-2026:acapite:notas-a-los-estados-financieros",
                     "Las partidas contingentes no se reconocen contablemente y su información se comunica en notas a los estados financieros, conforme a la función de revelación complementaria de esa materia."),
        ],
    },
    {
        "seccion_id": "pr-activos-contingentes",
        "titulo": "Activos contingentes",
        "objetivo": "Definir el activo contingente y explicar su evaluación periódica y el paso al reconocimiento cuando la entrada de beneficios se vuelve probable y medible.",
        "unidades_fuente": combo("activos-contingentes"),
        "estado_revision_editorial": "lote_11_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("Un activo contingente es un recurso surgido a raíz de sucesos pasados, cuya existencia ha de ser confirmada por la ocurrencia o no ocurrencia de uno o más eventos inciertos en el futuro, que no están enteramente bajo el control de la entidad."),
            parrafo("Los activos contingentes se deben evaluar al menos en cada fecha de presentación, con el objeto de asegurar que su evolución se refleje apropiadamente en los estados financieros. De volverse cierta la probabilidad de que se va a producir un flujo de entrada de beneficios económicos o de potencial de servicio, y si el valor del activo se puede medir de manera fiable, el activo y el correspondiente ingreso se reconocen en los estados financieros del ejercicio en que se produce el cambio."),
            alerta("El activo contingente no se reconoce antes de tiempo: espera a que la entrada de beneficios económicos o de potencial de servicio sea probable y el valor sea fiablemente medible; hasta entonces solo se evalúa y revela."),
        ],
        "relaciones": [],
    },
    {
        "seccion_id": "pr-pasivos-contingentes",
        "titulo": "Pasivos contingentes",
        "objetivo": "Definir el pasivo contingente, sus dos supuestos, la responsabilidad conjunta y solidaria y la transición a provisión cuando cambia la probabilidad.",
        "unidades_fuente": combo("pasivos-contingentes"),
        "estado_revision_editorial": "lote_11_editorial_completo_sin_validacion_juridica",
        "bloques": [
            lista([
                "Una obligación posible, ya sea legal, contractual o implícita, como resultado de un suceso pasado, cuya existencia y exigibilidad han de ser confirmadas por la ocurrencia o no ocurrencia de uno o más eventos inciertos en el futuro que no están enteramente bajo el control de la entidad.",
                "Una obligación presente surgida a raíz de sucesos pasados que no se ha reconocido contablemente porque existe una probabilidad menor, esto es, inferior al cincuenta por ciento, de tener que entregar recursos, o porque la entidad no puede hacer una estimación fiable del monto de la obligación.",
            ]),
            parrafo("Cuando la entidad sea responsable de forma conjunta y solidaria frente a una obligación, la parte de la deuda que se espera que cubran las otras partes se tratará como un pasivo contingente."),
            parrafo("Los pasivos contingentes deben evaluarse al menos en cada fecha de presentación para determinar si se ha producido o no la probabilidad de un flujo de salida de recursos. Si se estimara probable que una partida tratada como pasivo contingente va a requerir un flujo de salida de beneficios económicos futuros o de potencial de servicio, se reconoce una provisión y un gasto en los estados financieros del ejercicio en que se reconoce el cambio en la probabilidad."),
            ejemplo(
                "Pasivo contingente que se vuelve provisión",
                [
                    "Hechos hipotéticos: al cierre del ejercicio anterior, una municipalidad había informado como pasivo contingente una reclamación en su contra, porque estimaba la probabilidad de salida de recursos en un porcentaje inferior al cincuenta por ciento. Durante el ejercicio actual, una resolución administrativa desfavorable eleva la probabilidad por encima de ese umbral y permite estimar el monto con fiabilidad. Las cifras son ilustrativas.",
                    "Pregunta: ¿qué ocurre con esa partida en el ejercicio del cambio?",
                ],
                [
                    "Mientras la probabilidad de salida de recursos fue inferior al cincuenta por ciento, la partida se mantuvo como pasivo contingente, sin reconocimiento contable.",
                    "Los pasivos contingentes se evalúan al menos en cada fecha de presentación; durante el ejercicio se constató el cambio en la probabilidad.",
                    "Al volverse probable la salida de recursos y ser fiable la estimación del monto, se cumplen las condiciones de reconocimiento de una provisión.",
                    "La provisión y su gasto se reconocen en los estados financieros del ejercicio en que se reconoce el cambio en la probabilidad.",
                ],
                "La partida deja de tratarse como pasivo contingente y se reconoce como provisión, con su correspondiente gasto, en el ejercicio del cambio. Conclusión limitada a los hechos supuestos.",
                [N(44), N(46), N(47), N(8)],
            ),
        ],
        "relaciones": [],
    },
    {
        "seccion_id": "pr-informacion-a-revelar-contingentes",
        "titulo": "Información a revelar de contingentes",
        "objetivo": "Organizar las revelaciones de activos y pasivos contingentes, sus umbrales de revelación y las excepciones.",
        "unidades_fuente": combo("informacion-a-revelar-2"),
        "estado_revision_editorial": "lote_11_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("Un activo contingente se revelará, salvo que la entidad considere que la entrada de recursos asociada no sea probable, en cuyo caso no se exige señalar información alguna. La información revelada debe evitar ofrecer indicios que tergiversen las probabilidades de que tengan lugar ingresos. Para cada clase de activo contingente se presenta una breve descripción de su naturaleza y, cuando sea técnicamente posible, una estimación de su valor aplicando los principios de medición establecidos en la norma de Provisiones."),
            parrafo("Un pasivo contingente se revelará, salvo que la entidad considere que la salida de recursos asociada sea muy poco probable, esto es, inferior al cinco por ciento, en cuyo caso no se exige revelar ningún tipo de información relativa a este."),
            lista([
                "Una estimación de su valor de acuerdo con las indicaciones establecidas en la norma de Provisiones.",
                "Una indicación de las incertidumbres relacionadas con el monto o el calendario de las salidas de recursos correspondientes.",
                "Una indicación de la posibilidad de obtener eventuales reembolsos.",
                "Una descripción de la vinculación entre un pasivo contingente y una provisión, cuando tal relación exista.",
            ]),
            parrafo("Cuando de un mismo conjunto de circunstancias surge una provisión y un pasivo contingente, la entidad deberá describir dichas circunstancias y la vinculación existente entre ambas partidas."),
            parrafo("En casos poco frecuentes puede esperarse que la revelación perjudique la posición de la entidad en disputas con terceros; en tales casos no es preciso revelar la información, pero debe describirse la naturaleza genérica del litigio y la razón de la omisión. Cuando no existan herramientas técnicas para efectuar alguna de las revelaciones requeridas, deberá indicarse tal circunstancia."),
            alerta("Los umbrales de revelación son distintos: para el activo contingente basta que la entrada de recursos no sea probable para omitirlo; para el pasivo contingente la omisión exige que la salida de recursos sea muy poco probable, es decir, inferior al cinco por ciento."),
        ],
        "relaciones": [],
    },
    {
        "seccion_id": "pr-referencia",
        "titulo": "Referencia",
        "objetivo": "Registrar el antecedente de desarrollo de la norma sin incorporarlo como fuente del contenido.",
        "unidades_fuente": combo("referencia"),
        "estado_revision_editorial": "lote_11_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("La norma de Provisiones, Activos Contingentes y Pasivos Contingentes se ha desarrollado fundamentalmente a partir de la NICSP 19 Provisiones, Pasivos Contingentes y Activos Contingentes, contenida en la edición del año 2022 del Manual de Pronunciamientos Internacionales de Contabilidad del Sector Público. La mención es de contexto: el contenido explicado se traza únicamente a las unidades oficiales de la Resolución integrada y la NICSP no se incorpora como fuente del material."),
        ],
        "relaciones": [],
    },
]

contenido = {
    "tema_id": TOPIC,
    "estado_revision_editorial": "lote_11_editorial_completo_sin_validacion_juridica",
    "resumen_orientacion": "Explica el reconocimiento, la valorización inicial y posterior y la información a revelar de las provisiones del sector público municipal y central, y el tratamiento y revelación de activos y pasivos contingentes, incluidos los contratos onerosos, las reestructuraciones y la conexión entre pasivos contingentes y provisiones.",
    "secciones": secciones,
}

usadas = [u for s in secciones for u in s["unidades_fuente"]]
oficiales = {u["id"] for u in UNIS}
assert len(usadas) == len(set(usadas)), "Unidades repetidas entre secciones"
assert set(usadas) == oficiales, f"Cobertura incompleta: faltan {len(oficiales - set(usadas))}, sobran {len(set(usadas) - oficiales)}"

destino = RAIZ / "contenido/normativa_guiada/provisiones_activos_contingentes_pasivos_contingentes.json"
destino.write_text(json.dumps(contenido, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("secciones:", len(secciones))
print("unidades cubiertas:", len(usadas), "de", len(oficiales))
print("ejemplos:", sum(1 for s in secciones for b in s["bloques"] if b["tipo"] == "ejemplo"))
print("relaciones:", sum(len(s.get("relaciones", [])) for s in secciones))
print("bytes:", destino.stat().st_size)
