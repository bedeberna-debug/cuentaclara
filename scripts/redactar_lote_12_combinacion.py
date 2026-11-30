# -*- coding: utf-8 -*-
"""Construye contenido/normativa_guiada/combinacion_de_entidades.json.

Cada una de las 114 unidades oficiales del acápite se asigna a exactamente una
sección editorial, derivando la lista de fuentes desde la jerarquía real de la
base estructurada. La prosa no usa citas parentéticas de numerales: la
trazabilidad se apoya en unidades_fuente y en la navegación oficial.
"""
import json
import pathlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
UNIS = json.loads((RAIZ / "controles/_tmp_unidades_cb.json").read_text(encoding="utf-8"))

TOPIC = "combinacion-de-entidades"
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
        "seccion_id": "cb-alcance-y-concepto",
        "titulo": "Alcance y concepto",
        "objetivo": "Explicar qué es una combinación del sector público, qué se entiende por operación y cómo se distingue una fusión de una adquisición según la esencia económica y los indicadores oficiales.",
        "unidades_fuente": [A] + bloque("alcance") + bloque("concepto"),
        "estado_revision_editorial": "lote_12_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("La norma aplica al Gobierno Central y a las Municipalidades. Una combinación del sector público es la unión de operaciones separadas en una única entidad del sector público, clasificable en dos tipos: fusiones o adquisiciones. Se entiende por operación un conjunto integrado de actividades y de activos o pasivos relacionados, susceptible de ser dirigido y gestionado con el propósito de lograr los objetivos de una entidad, proporcionando bienes o servicios."),
            parrafo("Si una parte de la combinación obtiene el control de una o más operaciones como resultado de la combinación, la entidad considerará la esencia económica de la combinación al clasificarla como fusión o adquisición. La esencia económica de una fusión es generalmente que se forma una entidad nueva, con independencia de la forma legal de la entidad resultante. Una entidad resultante puede tener forma legal de entidad nueva o conservar la identidad legal de una de las operaciones que se combinan, pero habitualmente tiene la esencia económica de una entidad nueva."),
            lista([
                "Una combinación del sector público en la cual ninguna parte de la combinación obtiene el control de una o más operaciones.",
                "Una combinación del sector público en la que una parte obtiene el control de una o más operaciones y existe evidencia de que la combinación tiene la esencia económica de una fusión.",
            ]),
            {
                "tipo": "tabla",
                "titulo": "Indicadores de que la combinación es una fusión",
                "columnas": ["Grupo de indicadores", "Indicadores oficiales"],
                "filas": [
                    ["Relacionados con la contraprestación",
                     "La contraprestación se paga por razones distintas a compensar a quienes tienen derecho a los activos netos de una operación transferida; o no se paga a quienes tienen ese derecho; o no se paga porque no hay nadie, individuo o entidad, con un derecho a los activos netos de la entidad transferida."],
                    ["Relacionados con el proceso de toma de decisiones",
                     "La combinación se impone por un tercero sin que ninguna parte esté implicada en la toma de decisiones; o está sujeta a la aprobación de los ciudadanos de cada parte mediante refrendos; o se produce bajo control común."],
                ],
                "unidades_fuente": [N(7), N(8)],
            },
            parrafo("Una adquisición habitualmente requiere la participación voluntaria de todas las partes de la combinación y habitualmente tiene esencia comercial. Por el contrario, si una combinación se impone a un tercero, sin que ninguna parte esté implicada en el proceso de toma de decisiones, ello puede proporcionar evidencia de que su esencia económica es la de una fusión."),
            alerta("La forma legal de la entidad resultante no decide la clasificación: una operación puede conservar la identidad legal de una de las partes y aun así tener la esencia económica de una entidad nueva. La clasificación se apoya en el control y en los indicadores de esencia económica."),
            ejemplo(
                "Clasificación de una combinación como fusión",
                [
                    "Hechos hipotéticos: una reforma administrativa impone por ley la unión de dos servicios descentralizados en una sola entidad. Ninguna de las partes participa en la decisión, no existe contraprestación pagada a quienes tuvieran derecho a los activos netos de las operaciones transferidas y la medida se somete a refrendo ciudadano. Una de las operaciones conservará su personalidad jurídica como entidad resultante. Las cifras son ilustrativas.",
                    "Pregunta: ¿la combinación se clasifica como fusión o como adquisición?",
                ],
                [
                    "Aunque una parte conserva su identidad legal, la forma legal no decide la clasificación: la entidad resultante habitualmente tiene la esencia económica de una entidad nueva.",
                    "La combinación se impone por un tercero sin participación de las partes en la toma de decisiones, está sujeta a refrendo ciudadano y no hay contraprestación a quienes tienen derecho a los activos netos transferidos.",
                    "Esos hechos son indicadores oficiales de que la combinación tiene la esencia económica de una fusión.",
                    "La participación voluntaria y la esencia comercial son propias de la adquisición, y aquí no concurren.",
                ],
                "La combinación se clasifica como fusión, pues los indicadores de contraprestación y de toma de decisiones evidencian su esencia económica, con independencia de la forma legal de la entidad resultante. Conclusión limitada a los hechos supuestos.",
                [N(4), N(6), N(7), N(8), N(9)],
            ),
        ],
        "relaciones": [
            relacion("estados-financieros-consolidados", "cgr-resolucion-1-2026:acapite:estados-financieros-consolidados",
                     "El criterio de control que distingue una fusión de una adquisición es el mismo eje con que la materia de estados financieros consolidados delimita el perímetro de consolidación; ambas materias lo emplean con propósitos distintos."),
        ],
    },
    {
        "seccion_id": "cb-contabilizacion-fusiones",
        "titulo": "Contabilización de las fusiones",
        "objetivo": "Desarrollar el método de la unión de intereses: requisitos, medición a valores en libros, ausencia de plusvalía, ajustes de patrimonio, periodo de medición y costos de fusión.",
        "unidades_fuente": bloque("contabilizacion-de-las-fusiones"),
        "estado_revision_editorial": "lote_12_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("La entidad resultante contabilizará cada fusión aplicando el método de contabilización de la unión de intereses, cuya aplicación requiere: identificar la entidad resultante; determinar la fecha de la fusión; reconocer y medir los activos recibidos, los pasivos asumidos identificables y cualquier participación no controladora en las operaciones que se combinan, en congruencia con los requerimientos de las normas; y reconocer y medir los componentes de patrimonio y otros ajustes de la fusión."),
            parrafo("En cada fusión se determinará una entidad resultante, que identificará la fecha de la fusión: aquella en la que se obtiene el control de las operaciones que se combinan. Los efectos de todas las transacciones entre las operaciones que se combinan se eliminan al preparar los estados financieros de la entidad resultante."),
            parrafo("En la fecha de la fusión, la entidad resultante clasificará o designará los activos y pasivos recibidos usando las clasificaciones o designaciones anteriormente aplicadas por las operaciones que se combinan, y no adoptará clasificaciones o designaciones diferentes en el reconocimiento inicial, aunque otras normas lo permitan. Medirá los activos y pasivos identificables por sus valores en libros en la fecha de la fusión, ajustando esos importes cuando se requiera para cumplir con las políticas contables de la entidad resultante."),
            alerta("Una fusión no da lugar a plusvalía: la entidad resultante reconocerá dentro del patrimonio, como contrapartidas, los valores en libros de los activos de las operaciones que se combinan, de sus pasivos y de las participaciones no controladoras."),
            parrafo("Dentro del patrimonio también se reconocerán los ajustes correspondientes a la eliminación de las transacciones entre las entidades que se combinan y a los ajustes realizados en los valores en libros de los activos y pasivos identificables cuando se requiera para cumplir con las políticas contables de la entidad resultante. Los importes reconocidos dentro del patrimonio podrán presentarse como un saldo de apertura único o como componentes separados del patrimonio."),
            parrafo("Si la contabilización inicial de una fusión está incompleta al final del periodo contable en el que la fusión ocurre, la entidad resultante informará los importes provisionales de las partidas cuya contabilización está incompleta; este periodo no excederá de un año a partir de la fecha de fusión."),
            parrafo("Los costos relacionados con la fusión, tales como asesoramiento, honorarios jurídicos, contables, de valoración y otros profesionales o de consultoría, costos de administración generales y costos de registro y emisión de títulos de deuda y de patrimonio, se contabilizan como gastos en los periodos en que se incurren y se reciben los servicios, con una excepción: los costos de emisión de deuda o títulos de patrimonio se reconocen de acuerdo con la norma de Instrumentos Financieros."),
            parrafo("En general, la entidad resultante medirá y contabilizará posteriormente los activos y pasivos recibidos y los instrumentos de patrimonio emitidos en una fusión de acuerdo con otras normas aplicables a esas partidas, dependiendo de su naturaleza."),
            ejemplo(
                "Fusión contabilizada por la unión de intereses",
                [
                    "Hechos hipotéticos: dos servicios públicos municipales se fusionan en una entidad resultante única, sin que ninguna parte obtenga el control y con aprobación ciudadana mediante refrendo. En la fecha de la fusión, la suma de los valores en libros de los activos de ambas operaciones asciende a 800, la de sus pasivos a 300, y existe una participación no controladora con valor en libros de 40, en una unidad monetaria reajustable; los registros usaban políticas contables distintas de las de la entidad resultante en algunas partidas. Las cifras son ilustrativas.",
                    "Pregunta: ¿qué monto se reconoce dentro del patrimonio y hay plusvalía?",
                ],
                [
                    "Los indicadores del proceso de toma de decisiones refrendan la esencia económica de fusión.",
                    "Los activos y pasivos identificables se miden por sus valores en libros en la fecha de la fusión, ajustados solo para cumplir las políticas contables de la entidad resultante.",
                    "Una fusión no da lugar a plusvalía; dentro del patrimonio se reconocen los valores en libros de los activos, los pasivos y las participaciones no controladoras, más los ajustes por homogeneización de políticas y eliminación de transacciones entre las operaciones combinadas.",
                    "Los importes reconocidos pueden presentarse como saldo de apertura único o como componentes separados del patrimonio.",
                ],
                "No se reconoce plusvalía; dentro del patrimonio se registran los valores en libros combinados con sus ajustes de políticas y de eliminación. Conclusión limitada a los hechos supuestos.",
                [N(5), N(8), N(10), N(15), N(16), N(17), N(18)],
            ),
        ],
        "relaciones": [
            relacion("politicas-contables", "cgr-resolucion-1-2026:acapite:politicas-contables",
                     "El ajuste de los valores en libros de los activos y pasivos recibidos para cumplir con las políticas contables de la entidad resultante conecta con la materia de políticas contables; la fusión exige homogeneizar criterios sin alterar la base de medición."),
            relacion("instrumentos-financieros", "cgr-resolucion-1-2026:acapite:instrumentos-financieros",
                     "La excepción a la regla de gasto inmediato de los costos de la fusión son los costos de emisión de deuda o títulos de patrimonio, que se reconocen según la norma de Instrumentos Financieros."),
        ],
    },
    {
        "seccion_id": "cb-presentacion-estados-financieros",
        "titulo": "Presentación de estados financieros",
        "objetivo": "Explicar el primer conjunto de estados financieros cuando surge una entidad nueva y las revelaciones cuando la entidad resultante no es nueva.",
        "unidades_fuente": bloque("presentacion-de-estados-financieros"),
        "estado_revision_editorial": "lote_12_editorial_completo_sin_validacion_juridica",
        "bloques": [
            lista([
                "Un estado de situación financiera de apertura a la fecha de la fusión.",
                "Un estado de situación financiera a la fecha de presentación.",
                "Un estado de resultado para el periodo desde la fecha de fusión a la fecha de presentación.",
                "Un estado de cambios en el patrimonio neto para el periodo desde la fecha de fusión a la fecha de presentación.",
                "Un estado de flujos de efectivo para el periodo desde la fecha de fusión a la fecha de presentación.",
                "Una comparación del presupuesto y los montos reales para el periodo desde la fecha de la fusión a la fecha de presentación, como un estado de situación presupuestaria adicional.",
                "Notas, incluyendo un resumen de las políticas contables significativas y otras notas explicativas.",
            ]),
            parrafo("Estos componentes corresponden al primer conjunto de estados financieros cuando, después de la combinación, surge una nueva entidad. Si la entidad resultante no es una entidad nueva, revelará en cambio: los montos reconocidos de cada clase principal de activos, pasivos y componentes del patrimonio de las operaciones que se combinan incluidas en ella; los ajustes realizados en los componentes del patrimonio cuando se requiera para cumplir con las políticas contables de la entidad resultante; y los ajustes realizados para eliminar transacciones entre las operaciones que se combinan."),
        ],
        "relaciones": [
            relacion("estados-financieros", "cgr-resolucion-1-2026:acapite:estados-financieros",
                     "El primer conjunto de estados financieros de una entidad nueva tras la fusión se estructura sobre los estados del modelo general, con la comparación presupuestaria como estado de situación presupuestaria adicional."),
        ],
    },
    {
        "seccion_id": "cb-contabilizacion-adquisiciones",
        "titulo": "Contabilización de las adquisiciones",
        "objetivo": "Desarrollar el método contable de la adquisición: identificación de la adquirente, fecha, medición a valor razonable, plusvalía, adquisiciones por etapas y periodo de medición.",
        "unidades_fuente": bloque("contabilizacion-de-las-adquisiciones"),
        "estado_revision_editorial": "lote_12_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("Cada adquisición se contabiliza mediante el método contable de la adquisición, lo cual requiere: identificar a la adquirente; determinar la fecha de la adquisición; reconocer y medir los activos adquiridos, los pasivos asumidos identificables y cualquier participación no controladora en la operación adquirida; y reconocer y medir la plusvalía o la ganancia o pérdida de la adquisición."),
            parrafo("La adquirente identificará la fecha de la adquisición, aquella en la que obtiene el control de las operaciones adquiridas, y medirá los activos adquiridos y los pasivos asumidos identificables a sus valores razonables a esa fecha. A la fecha de adquisición reconocerá, por separado de cualquier plusvalía, los activos adquiridos, los pasivos asumidos y cualquier participación no controladora identificables en la operación adquirida."),
            lista([
                "La generación de entradas de efectivo, tales como la adquisición de una operación generadora de efectivo.",
                "Una reducción en las salidas de efectivo de la adquirente.",
            ]),
            parrafo("En una adquisición realizada por etapas, la adquirente medirá nuevamente su participación previa en el patrimonio de la operación adquirida por su valor razonable a la fecha de adquisición y reconocerá la ganancia o pérdida resultante, si la hubiera, en el resultado o en patrimonio según proceda. Si en periodos anteriores la adquirente reconoció en patrimonio cambios en el valor de esa participación, el importe reconocido se tratará sobre la misma base que se requeriría si la adquirente hubiera dispuesto directamente de la participación mantenida."),
            parrafo("Si la contabilización inicial de una adquisición está incompleta al final del periodo contable en el que la adquisición ocurre, la adquirente informará los importes provisionales de las partidas cuya contabilización está incompleta, dentro de un periodo que no excederá de un año. En general, la adquirente medirá y contabilizará posteriormente los activos adquiridos, los pasivos asumidos o incurridos y los instrumentos de patrimonio emitidos de acuerdo con otras normas aplicables, según su naturaleza."),
            alerta("La plusvalía no es automática en el sector público: solo se reconoce en la medida en que la adquisición dé lugar a entradas de efectivo o a una reducción en las salidas de efectivo de la adquirente."),
            ejemplo(
                "Reconocimiento condicionado de la plusvalía",
                [
                    "Hechos hipotéticos: una municipalidad adquiere el control de una operación que presta un servicio público sin generar entradas de efectivo propias ni producir ahorros en las salidas de efectivo de la adquirente. Los activos adquiridos y los pasivos asumidos se miden a valor razonable a la fecha de adquisición, y surge una diferencia a favor de la adquirente. Las cifras son ilustrativas.",
                    "Pregunta: ¿se reconoce plusvalía por esa diferencia?",
                ],
                [
                    "La adquisición se contabiliza por el método de la adquisición: los activos adquiridos y los pasivos asumidos identificables se miden a valor razonable a la fecha en que se obtiene el control.",
                    "La plusvalía solo se reconoce en la medida en que la adquisición dé lugar a la generación de entradas de efectivo o a una reducción en las salidas de efectivo de la adquirente.",
                    "En los hechos supuestos no concurre ninguno de esos efectos, por lo que la diferencia no constituye plusvalía reconocible bajo esta norma.",
                    "La operación adquirida y sus efectos se revelan según la sección de información a revelar de las adquisiciones.",
                ],
                "Sin entradas de efectivo ni reducción de salidas de efectivo, no se reconoce plusvalía; la adquisición se mide a valor razonable y se informa conforme a las revelaciones exigidas. Conclusión limitada a los hechos supuestos.",
                [N(26), N(27), N(28), N(36)],
            ),
            ejemplo(
                "Adquisición por etapas y medición a valor razonable",
                [
                    "Hechos hipotéticos: una entidad del Gobierno Central mantenía desde años anteriores una participación del treinta por ciento en una operación adquirida, con cambios de valor reconocidos en patrimonio. En el ejercicio actual obtiene el control al adquirir una participación adicional; el valor razonable de la participación previa a la fecha de adquisición difiere de su importe en libros. Las cifras son ilustrativas.",
                    "Pregunta: ¿cómo se trata la participación previa al alcanzar el control?",
                ],
                [
                    "La fecha de la adquisición es aquella en la que la adquirente obtiene el control de las operaciones adquiridas.",
                    "Los activos adquiridos y los pasivos asumidos identificables se miden a sus valores razonables a esa fecha.",
                    "Por tratarse de una adquisición por etapas, la participación previa se mide nuevamente por su valor razonable a la fecha de adquisición, reconociéndose la ganancia o pérdida resultante en el resultado o en patrimonio según proceda.",
                    "Los cambios de valor de la participación previa reconocidos en periodos anteriores se tratan sobre la misma base que si la adquirente hubiera dispuesto directamente de esa participación.",
                ],
                "Al obtener el control, la participación previa se remide a valor razonable con reconocimiento del efecto correspondiente, y la operación se contabiliza por el método de la adquisición. Conclusión limitada a los hechos supuestos.",
                [N(25), N(26), N(29)],
            ),
        ],
        "relaciones": [
            relacion("activos-intangibles", "cgr-resolucion-1-2026:acapite:activos-intangibles",
                     "Entre los factores que constituyen la plusvalía reconocida en una adquisición pueden figurar activos intangibles que no cumplen las condiciones para su reconocimiento por separado; su identificación conecta con la materia de Activos Intangibles."),
        ],
    },
    {
        "seccion_id": "cb-informacion-fusiones",
        "titulo": "Información a revelar de las fusiones",
        "objetivo": "Organizar las revelaciones que permiten evaluar la naturaleza y los efectos financieros de cada fusión y de los ajustes del periodo de medición.",
        "unidades_fuente": [sec("informacion-a-revelar")] + bloque("fusiones"),
        "estado_revision_editorial": "lote_12_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("La entidad resultante revelará información que permita a los usuarios de sus estados financieros evaluar la naturaleza y efectos financieros de una fusión. Para cada fusión ocurrida dentro del periodo contable revelará:"),
            lista([
                "El nombre y una descripción de cada operación que se combina.",
                "La fecha de la fusión.",
                "Las principales razones para la fusión, incluyendo cuando proceda la base legal de la fusión.",
                "Los montos reconocidos a partir de la fecha de la fusión para cada clase principal de activos y pasivos transferidos.",
                "Los ajustes realizados en los valores en libros de los activos y pasivos registrados por cada operación que se combina en la fecha de la fusión: la eliminación del efecto de las transacciones entre las operaciones que se combinan, y el cumplimiento con las políticas contables de la entidad resultante.",
            ]),
            parrafo("Además, la entidad resultante presentará un análisis del patrimonio, incluyendo los componentes que se presentan por separado y los ajustes significativos."),
            parrafo("Para que los usuarios evalúen los efectos financieros de los ajustes reconocidos en el periodo relacionados con fusiones del mismo o de periodos anteriores, si la contabilización inicial de una fusión está incompleta se revelarán las razones de esa situación, los activos o pasivos cuya contabilización inicial está incompleta, y la naturaleza y montos de todos los ajustes del periodo de medición reconocidos durante el periodo contable."),
        ],
        "relaciones": [],
    },
    {
        "seccion_id": "cb-informacion-adquisiciones",
        "titulo": "Información a revelar de las adquisiciones",
        "objetivo": "Organizar las revelaciones que permiten evaluar la naturaleza y los efectos financieros de cada adquisición, incluidas la contraprestación, la plusvalía y los ajustes del periodo de medición.",
        "unidades_fuente": bloque("adquisiciones"),
        "estado_revision_editorial": "lote_12_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("La adquirente revelará información que permita a los usuarios de sus estados financieros evaluar la naturaleza y efectos financieros de una adquisición. Para cada adquisición ocurrida dentro del periodo contable revelará:"),
            lista([
                "El nombre y una descripción de cada operación adquirida.",
                "La fecha de adquisición.",
                "El porcentaje de participaciones en el patrimonio o equivalente adquirido.",
                "Las principales razones para la adquisición y una descripción de la forma en que la adquirente obtiene el control de la operación adquirida, incluyendo cuando proceda la base legal para la adquisición.",
                "Una descripción cualitativa de los factores que constituyen la plusvalía reconocida, tales como sinergias esperadas de combinar las operaciones, activos intangibles que no cumplen las condiciones para su reconocimiento por separado u otros factores.",
                "El valor razonable en la fecha de adquisición del total de la contraprestación transferida y de cada clase principal de contraprestación: efectivo; otros activos tangibles o intangibles, incluyendo una operación o una entidad controlada de la adquirente; pasivos incurridos, por ejemplo un pasivo por contraprestación contingente; y participaciones en el patrimonio de la adquirente, incluyendo el número de instrumentos o participaciones emitidas o a emitir y el método de medición de su valor razonable.",
            ]),
            parrafo("También revelará los montos reconocidos a partir de la fecha de la adquisición para cada clase principal de activos y pasivos asumidos. En una adquisición en la que se reconozca una pérdida en el resultado, revelará el monto de la pérdida y la partida del Estado de Resultados en que se ha reconocido, con una descripción de las razones por las que la transacción ocasionó una pérdida."),
            parrafo("Finalmente, revelará los montos de ingresos y gastos y el resultado de la operación adquirida desde la fecha de adquisición incluidos en el Estado de Resultados consolidado del periodo, así como el ingreso, el gasto y el resultado de la entidad combinada para el periodo corriente como si la fecha de adquisición de todas las adquisiciones del año se hubiese producido al comienzo del periodo anual sobre el que se informa."),
            parrafo("Para evaluar los efectos financieros de los ajustes relacionados con adquisiciones del mismo o de periodos anteriores, si la contabilización inicial está incompleta se revelarán las razones de ello, los activos, pasivos, participaciones en el patrimonio cuantificables o partidas de contraprestación cuya contabilización inicial esté incompleta, y la naturaleza y el importe de todos los ajustes del periodo de medición reconocidos durante el periodo contable."),
        ],
        "relaciones": [],
    },
    {
        "seccion_id": "cb-referencia",
        "titulo": "Referencia",
        "objetivo": "Registrar el antecedente de desarrollo de la norma sin incorporarlo como fuente del contenido.",
        "unidades_fuente": bloque("referencia"),
        "estado_revision_editorial": "lote_12_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("La norma de Combinaciones del Sector Público se ha desarrollado fundamentalmente a partir de la NICSP 40 Combinaciones del Sector Público, contenida en la edición del año 2022 del Manual de Pronunciamientos Internacionales de Contabilidad del Sector Público. La mención es de contexto: el contenido explicado se traza únicamente a las unidades oficiales de la Resolución integrada y la NICSP no se incorpora como fuente del material."),
        ],
        "relaciones": [],
    },
]

contenido = {
    "tema_id": TOPIC,
    "estado_revision_editorial": "lote_12_editorial_completo_sin_validacion_juridica",
    "resumen_orientacion": "Explica cómo reconocer, medir y revelar las combinaciones del sector público en el Gobierno Central y las Municipalidades: la distinción entre fusiones y adquisiciones según la esencia económica, la contabilización de las fusiones por el método de la unión de intereses a valores en libros sin plusvalía, la contabilización de las adquisiciones por el método de la adquisición a valores razonables con plusvalía limitada a sus efectos en efectivo, la presentación del primer conjunto de estados financieros y las revelaciones de fusiones y adquisiciones.",
    "secciones": secciones,
}

usadas = [u for s in secciones for u in s["unidades_fuente"]]
oficiales = {u["id"] for u in UNIS}
assert len(usadas) == len(set(usadas)), "Unidades repetidas entre secciones"
assert set(usadas) == oficiales, f"Cobertura incompleta: faltan {len(oficiales - set(usadas))}, sobran {len(set(usadas) - oficiales)}"

destino = RAIZ / "contenido/normativa_guiada/combinacion_de_entidades.json"
destino.write_text(json.dumps(contenido, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("secciones:", len(secciones))
print("unidades cubiertas:", len(usadas), "de", len(oficiales))
print("ejemplos:", sum(1 for s in secciones for b in s["bloques"] if b["tipo"] == "ejemplo"))
print("relaciones:", sum(len(s.get("relaciones", [])) for s in secciones))
print("bytes:", destino.stat().st_size)
