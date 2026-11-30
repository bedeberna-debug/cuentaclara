# -*- coding: utf-8 -*-
"""Construye contenido/normativa_guiada/beneficios_a_los_empleados.json (lote 10).

Cada una de las 128 unidades oficiales del acápite se asigna a exactamente una
sección editorial, derivando la lista de fuentes desde la jerarquía real de la
base estructurada. La prosa no usa citas parentéticas de numerales: la
trazabilidad se apoya en unidades_fuente y en la navegación oficial.
"""
import json
import pathlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
UNIS = json.loads((RAIZ / "controles/_tmp_unidades_be.json").read_text(encoding="utf-8"))

A = "cgr-resolucion-1-2026:acapite:beneficios-a-los-empleados"


def sec(sid):
    return f"cgr-resolucion-1-2026:seccion:beneficios-a-los-empleados:{sid}"


# Bloques oficiales por sección (clave = sección oficial), con todos sus descendientes.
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


def con_acapite(sid):
    return [A] + bloque(sid)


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


def pasos(items, fuentes=None):
    b = {"tipo": "pasos", "items": items}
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


N = lambda n: f"cgr-resolucion-1-2026:numeral:beneficios-a-los-empleados:{n}"

secciones = [
    {
        "seccion_id": "be-alcance-y-concepto",
        "titulo": "Alcance y concepto",
        "objetivo": "Delimitar qué regula la norma, qué entidades comprende y qué se entiende por beneficios a los empleados, incluidas las fuentes desde las que pueden proceder.",
        "unidades_fuente": combo("alcance", "concepto", con_acapite_raiz=True),
        "estado_revision_editorial": "lote_10_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("La norma aplica al Gobierno Central y a las Municipalidades. Es el punto de partida para verificar que una obligación con el personal se rija por esta materia y no por otra del documento."),
            parrafo("Los beneficios a los empleados son todas las formas de contraprestación concedida por una entidad a cambio de los servicios prestados por los empleados, o por indemnizaciones por cese. La definición es amplia: cubre cualquier forma de contraprestación, no solo las remuneraciones periódicas."),
            parrafo("El reconocimiento opera con independencia del tipo de vínculo contractual del funcionario: personal de planta, a contrata, a honorarios, jornales, con contrato regido por el Código del Trabajo u otros. Para efectos de la norma, empleado es la persona bajo un vínculo de dependencia laboral con la entidad. La clasificación del contrato no excluye el beneficio, pero el vínculo de dependencia sí delimita quién es empleado a estos efectos."),
            lista([
                "Planes u otro tipo de acuerdos formales celebrados entre la entidad y sus empleados, ya sea individualmente, con grupos particulares o con sus representantes.",
                "Requerimientos legales establecidos.",
                "Acciones que generen obligaciones implícitas.",
            ]),
            alerta("Una obligación puede nacer aunque no exista un acuerdo escrito: los requerimientos legales y las acciones que generan obligaciones implícitas son fuentes válidas de beneficios a los empleados."),
        ],
        "relaciones": [
            relacion("beneficios-sociales", "cgr-resolucion-1-2026:acapite:beneficios-sociales",
                     "Beneficios Sociales regula transferencias de efectivo a individuos u hogares elegibles por criterios de elegibilidad, materia distinta de los beneficios a los empleados, que se vinculan a servicios prestados bajo dependencia laboral o a indemnizaciones por cese. No deben trasladarse reglas de una materia a la otra."),
            relacion("marco-conceptual", "cgr-resolucion-1-2026:acapite:marco-conceptual",
                     "El reconocimiento de un pasivo cuando el empleado prestó servicios a cambio de pagos futuros se apoya en las definiciones de pasivo y gasto del marco conceptual; esta materia desarrolla su aplicación específica al personal."),
        ],
    },
    {
        "seccion_id": "be-clasificacion-y-reconocimiento-general",
        "titulo": "Clasificación y reconocimiento general",
        "objetivo": "Presentar las cuatro categorías de beneficios a los empleados y la regla general de doble reconocimiento en pasivo y gasto.",
        "unidades_fuente": combo("clasificacion-reconocimiento-y-valorizacion"),
        "estado_revision_editorial": "lote_10_editorial_completo_sin_validacion_juridica",
        "bloques": [
            lista([
                "Beneficios a los empleados a corto plazo.",
                "Beneficios post-empleo.",
                "Otros beneficios a largo plazo.",
                "Beneficios por término anticipado del vínculo laboral.",
            ]),
            parrafo("La categoría decide el tratamiento: cada grupo tiene reglas propias de reconocimiento y valorización, desarrolladas en las secciones siguientes. Clasificar el beneficio correctamente es el primer paso antes de aplicar cualquier regla de medición."),
            lista([
                "Un pasivo, cuando el empleado ha prestado servicios a cambio del derecho a recibir pagos en el futuro.",
                "Un gasto, cuando la entidad empleadora consume los beneficios económicos o el potencial de servicio procedente del servicio prestado por un empleado.",
            ]),
        ],
        "relaciones": [
            relacion("estado-de-situacion-financiera", "cgr-resolucion-1-2026:acapite:estado-de-situacion-financiera",
                     "El pasivo por beneficios a los empleados se presenta en el estado de situación financiera conforme a su naturaleza; la norma exige reconocerlo al término del ejercicio cuando corresponda."),
            relacion("estado-de-resultados", "cgr-resolucion-1-2026:acapite:estado-de-resultados",
                     "El gasto por los servicios del personal se reconoce en resultados en el periodo en que la entidad consume los beneficios económicos o el potencial de servicio del trabajo prestado."),
        ],
    },
    {
        "seccion_id": "be-corto-plazo",
        "titulo": "Beneficios a los empleados a corto plazo",
        "objetivo": "Explicar qué son los beneficios de corto plazo, cómo se reconocen durante el año y al cierre, y el tratamiento de los pagos anticipados.",
        "unidades_fuente": combo("beneficios-a-los-empleados-a-corto-plazo",
                                 "reconocimiento-y-valorizacion-de-los-beneficios-a-los-empleados-a-corto-plazo"),
        "estado_revision_editorial": "lote_10_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("Son los beneficios que se otorgan dentro del periodo contable y los que deban liquidarse dentro de los doce meses siguientes al término de dicho periodo anual sobre el que se informa, en que los empleados hayan prestado los servicios relacionados. La fuente ejemplifica: remuneraciones, aportes del empleador a la seguridad social, licencias médicas, incentivos, vacaciones, horas extraordinarias y beneficios no monetarios a los empleados actuales. La lista es referencial: lo determinativo es el plazo de liquidación."),
            parrafo("Se reconocen durante el año como gasto patrimonial y, al término del ejercicio contable, se establece un pasivo por los beneficios de corto plazo pendientes de pago al mes de diciembre. El valor de la obligación se contabiliza sin realizar ningún descuento a valor presente: por su corto plazo, la fuente no exige actualización."),
            parrafo("Si se efectúa un pago anticipado, la entidad reconoce un activo en la medida en que el pago dé lugar, por ejemplo, a una reducción en los pagos a efectuar en el futuro o a un reembolso en efectivo."),
            ejemplo(
                "Pasivo de cierre por beneficios de corto plazo",
                [
                    "Hechos hipotéticos: una municipalidad cierra su ejercicio al 31 de diciembre con remuneraciones devengadas del mes no pagadas y con el valor de días de vacaciones proporcionales pendientes de uso. Las cifras son ilustrativas.",
                    "Pregunta: ¿cómo se reconocen estos beneficios en el cierre?",
                ],
                [
                    "Las remuneraciones y vacaciones son beneficios de corto plazo: se liquidan dentro de los doce meses siguientes al cierre y los servicios ya fueron prestados.",
                    "Durante el año, el costo se reconoció como gasto patrimonial conforme se prestaban los servicios.",
                    "Al término del ejercicio se registra un pasivo por los beneficios pendientes de pago al mes de diciembre, contabilizados sin descuento a valor presente.",
                ],
                "Al cierre existe un pasivo por el valor de los beneficios de corto plazo pendientes de pago, reconocido a su valor nominal, y el gasto del año refleja el consumo de los servicios del personal. Conclusión limitada a los hechos supuestos.",
                [N(7), N(8)],
            ),
        ],
        "relaciones": [],
    },
    {
        "seccion_id": "be-post-empleo-y-tipos-de-plan",
        "titulo": "Beneficios post-empleo y tipos de plan",
        "objetivo": "Definir los beneficios post-empleo y distinguir los planes de contribuciones definidas de los planes de beneficios definidos, identificando quién asume cada riesgo.",
        "unidades_fuente": combo("beneficios-post-empleo"),
        "estado_revision_editorial": "lote_10_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("Los beneficios post-empleo son beneficios a los empleados diferentes de los beneficios por término de contrato, que se pagan después de completar el periodo de empleo en la entidad. La fuente ejemplifica: pensiones relacionadas con el régimen de reparto, indemnización asociada al régimen de alta dirección pública, atención médica post-empleo, contribuciones a planes de pensiones y otros beneficios por retiro, cuando el beneficio se paga después de completado el periodo de empleo."),
            parrafo("En los beneficios post-empleo se distinguen dos tipos de planes. La distinción no es formal sino sustantiva: depende de quién soporta el riesgo de que los activos no alcancen para pagar los beneficios prometidos."),
            {
                "tipo": "tabla",
                "titulo": "Comparación de planes de beneficios post-empleo",
                "columnas": ["Aspecto", "Planes de contribuciones definidas", "Planes de beneficios definidos"],
                "filas": [
                    ["Obligación de la entidad", "Realizar aportes de carácter predeterminado a una entidad separada (un fondo).", "Suministrar los beneficios acordados a empleados actuales y anteriores."],
                    ["Aportes adicionales si el fondo no alcanza", "No tiene obligación legal ni implícita de realizar aportes adicionales.", "La entidad u organismo encargado mantiene la obligación de entregar los beneficios."],
                    ["Riesgo actuarial", "Asumido por el empleado.", "Asumido por la propia entidad o por el organismo encargado de entregar el beneficio."],
                    ["Riesgo de inversión", "Asumido por el empleado.", "Asumido por la propia entidad o por el organismo encargado de entregar el beneficio."],
                ],
                "unidades_fuente": [N(11)],
            },
            alerta("La frontera entre ambos planes la fija la obligación de entregar los beneficios: si la entidad u organismo encargado debe responder cuando el fondo es insuficiente, el plan es de beneficios definidos, con todas las consecuencias de medición actuarial que eso implica."),
        ],
        "relaciones": [],
    },
    {
        "seccion_id": "be-contribuciones-definidas",
        "titulo": "Planes de contribuciones definidas: reconocimiento y valorización",
        "objetivo": "Explicar el reconocimiento de las contribuciones, el pasivo por contribuciones adeudadas y la actualización a valor actual cuando el pago excede los doce meses.",
        "unidades_fuente": combo("reconocimiento-y-valorizacion-de-los-planes-de-contribuciones-definidas"),
        "estado_revision_editorial": "lote_10_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("En los planes de contribuciones definidas se reconocen las contribuciones durante el año como gasto patrimonial y, al término del ejercicio contable, se reconoce un pasivo para las contribuciones adeudadas. La medición es directa porque la obligación de la entidad se agota en el aporte predeterminado."),
            parrafo("Si un plan de contribuciones definidas no se tuviera que pagar en los doce meses siguientes al término del periodo contable en que se produjeron los servicios de los empleados, el monto se descontará al valor actual. El descuento solo opera en esa situación de largo plazo; en el caso corriente el pasivo por contribuciones adeudadas se mantiene a su valor nominal."),
            parrafo("Si se efectúa un pago anticipado, la entidad reconoce un activo en la medida en que se dé lugar, por ejemplo, a una reducción en los pagos a efectuar en el futuro o a un reembolso en efectivo. La regla es la misma que para los beneficios de corto plazo."),
            ejemplo(
                "Contribución adeudada con pago diferido a más de doce meses",
                [
                    "Hechos hipotéticos: una entidad del Gobierno Central pacta con un fondo de pensiones aportes predeterminados por los servicios del año. Al cierre, una parte del aporte adeudado recién podrá pagarse en un plazo mayor a doce meses, por lo que corresponde descontarla al valor actual. Las cifras son ilustrativas.",
                    "Pregunta: ¿cómo se mide la obligación al cierre?",
                ],
                [
                    "El plan es de contribuciones definidas: la entidad solo debe realizar aportes predeterminados, sin obligación de aportes adicionales.",
                    "Las contribuciones del año se reconocen como gasto patrimonial en la medida en que se prestan los servicios.",
                    "Al cierre se reconoce un pasivo por las contribuciones adeudadas; la porción cuyo pago no se efectuará dentro de los doce meses siguientes se descuenta al valor actual.",
                    "Un pago anticipado al fondo, de realizarse, se reconoce como activo en la medida en que reduzca pagos futuros o sea reembolsable en efectivo.",
                ],
                "Al cierre existe un pasivo por contribuciones adeudadas: a valor nominal la porción de corto plazo y a valor actual la porción que vence después de doce meses. Conclusión limitada a los hechos supuestos.",
                [N(11), N(12), N(13)],
            ),
        ],
        "relaciones": [],
    },
    {
        "seccion_id": "be-beneficios-definidos",
        "titulo": "Planes de beneficios definidos: reconocimiento y valorización",
        "objetivo": "Desarrollar la medición actuarial de los planes de beneficios definidos: condición de clasificación, pasos de contabilización, conceptos clave y reconocimiento del pasivo o activo neto.",
        "unidades_fuente": combo("reconocimiento-y-valorizacion-de-los-planes-de-beneficios-definidos"),
        "estado_revision_editorial": "lote_10_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("Para que un plan de beneficios post-empleo se clasifique como plan de beneficios definidos, la entidad empleadora o el organismo encargado debe tener la obligación de entregar dichos beneficios a los empleados, ex empleados u otros beneficiarios. Esa obligación es la que activa el modelo de medición actuarial."),
            parrafo("En los planes de beneficios definidos deben realizarse cálculos actuariales para medir la obligación contraída y el gasto, y la norma recomienda que la entidad se apoye de un actuario calificado en la medición de las obligaciones de los beneficios definidos post-empleo."),
            pasos([
                "Determinar el déficit o superávit del plan: realizar cálculos actuariales aplicando el método de la unidad de crédito proyectada para estimar con fiabilidad el costo final, descontar ese beneficio para determinar el valor presente de la obligación y el costo de los servicios del periodo corriente, y deducir el valor razonable de los activos del plan.",
                "Determinar el monto del pasivo o del activo según exista déficit o superávit del plan, ajustando el valor calculado por los efectos de aplicar un techo del activo.",
                "Determinar los montos a reconocer en el resultado: el costo del servicio del periodo corriente, cualquier costo por servicios pasados, la ganancia o pérdida en el momento de la liquidación excepcional y el interés neto sobre el pasivo (activo) por beneficios definidos neto.",
                "Determinar las nuevas mediciones del pasivo (activo) a reconocer en el Estado de Cambios en el Patrimonio Neto: ganancias y pérdidas actuariales, rendimiento de los activos del plan y cambios en el efecto del techo del activo, excluidos los valores incluidos en el interés neto.",
            ]),
            lista([
                "Cálculo actuarial: técnica matemática que requiere suposiciones actuariales sobre variables demográficas y financieras para estimar el efecto de ciertos hechos económicos, sus posibles consecuencias y los costos que supondrían, permitiendo medir la obligación con la suficiente fiabilidad como para justificar el reconocimiento de un pasivo.",
                "Método de la unidad de crédito proyectada: método que determina el valor presente de las obligaciones por beneficios definidos, el costo por los servicios prestados en el periodo actual y, en su caso, el costo de servicios pasados; contempla cada año de servicio como generador de una unidad adicional de derecho a los beneficios y mide cada unidad por separado para conformar la obligación final.",
                "Costo de los servicios del periodo corriente o presente: incremento en el valor presente de una obligación por beneficios definidos que proviene de servicios prestados por los empleados en el periodo actual.",
                "Costo por servicios pasados: cambio en el valor presente de la obligación por beneficios definidos, por servicios prestados en periodos anteriores, procedente de una modificación del plan o de una reducción significativa del número de empleados cubiertos, y las ganancias o pérdidas en el momento de la liquidación.",
                "Techo del activo: valor presente de cualquier beneficio económico disponible en forma de reembolsos del plan o reducciones en las contribuciones futuras al mismo, cuya ocurrencia es eventual.",
                "Liquidación: transacción que elimina todas las obligaciones legales o implícitas posteriores para una parte o para todos los beneficios proporcionados según un plan, distinta de un pago de beneficios a los empleados o en nombre de éstos, que está establecida en las condiciones del plan e incluida en los supuestos actuariales.",
                "Interés neto sobre el pasivo (activo): cambio que sufre durante el periodo el pasivo (activo) por beneficios definidos neto que surge por el paso del tiempo.",
                "Nuevas mediciones del pasivo (activo): comprenden las ganancias y pérdidas actuariales, el rendimiento de los activos del plan y los cambios en el efecto del techo del activo, en ambos casos excluidos los montos incluidos en el interés neto.",
            ]),
            parrafo("La entidad determinará el pasivo (activo) por beneficios definidos neto antes del término de cada año, considerando la existencia de alguna modificación significativa de las variables que influyen en el cálculo, y reconocerá ese pasivo (activo) neto en el Balance General."),
            ejemplo(
                "Medición conceptual del pasivo por beneficios definidos",
                [
                    "Hechos hipotéticos: al cierre del ejercicio, el valor presente de la obligación por beneficios definidos de un plan municipal asciende a 1.000 y el valor razonable de los activos del plan a 940, expresado todo en una unidad monetaria reajustable; no existen beneficios económicos adicionales disponibles por reembolsos o reducciones de contribuciones. Las cifras son ilustrativas y no constituyen parámetros oficiales.",
                    "Pregunta: ¿qué monto se reconoce en el Balance General?",
                ],
                [
                    "El plan califica como de beneficios definidos porque la entidad mantiene la obligación de entregar los beneficios acordados.",
                    "Siguiendo los pasos oficiales, el déficit del plan se determina restando el valor razonable de los activos del plan al valor presente de la obligación: 1.000 menos 940.",
                    "El ajuste por techo del activo no opera en este supuesto, porque no hay beneficios económicos disponibles en forma de reembolsos o reducciones de contribuciones.",
                    "La medición debe apoyarse en cálculos actuariales, con el método de la unidad de crédito proyectada y, según la recomendación de la norma, con apoyo de un actuario calificado.",
                ],
                "Se reconoce un pasivo neto de 60 en el Balance General, determinado antes del término del año y sin modificaciones significativas de las variables del cálculo. Conclusión limitada a los hechos supuestos.",
                [N(14), N(15), N(16), N(18), N(20)],
            ),
        ],
        "relaciones": [
            relacion("estimaciones-contables", "cgr-resolucion-1-2026:acapite:estimaciones-contables",
                     "Los cálculos actuariales se basan en suposiciones demográficas y financieras que constituyen estimaciones contables; los cambios en esas suposiciones se reflejan como ganancias y pérdidas actuariales dentro de las nuevas mediciones."),
            relacion("estado-de-cambios-en-el-patrimonio-neto", "cgr-resolucion-1-2026:acapite:estado-de-cambios-en-el-patrimonio-neto",
                     "Las nuevas mediciones del pasivo (activo) por beneficios definidos neto se reconocen en el Estado de Cambios en el Patrimonio Neto, no en el resultado del periodo."),
            relacion("instrumentos-financieros", "cgr-resolucion-1-2026:acapite:instrumentos-financieros",
                     "Los activos del plan se miden a valor razonable y su desagregación y revelación distinguen instrumentos financieros; la medición de esos activos remite a la materia de Instrumentos Financieros."),
        ],
    },
    {
        "seccion_id": "be-otros-beneficios-a-largo-plazo",
        "titulo": "Otros beneficios a los empleados a largo plazo",
        "objetivo": "Definir los otros beneficios a largo plazo y su reconocimiento, que sigue el modelo de beneficios definidos pero con nuevas mediciones en el resultado.",
        "unidades_fuente": combo("otros-beneficios-a-los-empleados-a-largo-plazo",
                                 "reconocimiento-y-valorizacion-de-otros-beneficios-a-largo-plazo"),
        "estado_revision_editorial": "lote_10_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("Son aquellos beneficios diferentes a los beneficios post-empleo y a los beneficios por término anticipado del vínculo laboral, que no deban liquidarse dentro de los doce meses siguientes al término del periodo contable. La categoría es residual: se define por exclusión y por el plazo de liquidación."),
            parrafo("El reconocimiento y medición del superávit o déficit en un plan de beneficios a largo plazo, así como cualquier derecho de reembolso, se realiza de acuerdo con lo definido para los planes de beneficios definidos: cálculos actuariales y determinación del pasivo o activo neto bajo las mismas reglas."),
            lista([
                "El costo del servicio.",
                "El interés neto sobre el pasivo (activo) por beneficios definidos neto.",
                "Las nuevas mediciones del pasivo (activo) por beneficios definidos neto.",
            ]),
            alerta("A diferencia de los planes de beneficios definidos post-empleo, donde las nuevas mediciones se reconocen en el Estado de Cambios en el Patrimonio Neto, en otros beneficios a largo plazo la entidad reconoce en el resultado el valor total neto de los tres montos, incluidas las nuevas mediciones."),
        ],
        "relaciones": [],
    },
    {
        "seccion_id": "be-termino-anticipado",
        "titulo": "Beneficios por término anticipado del vínculo laboral",
        "objetivo": "Explicar qué son los beneficios por término anticipado, cuándo se reconocen, la provisión por feriado legal, las reglas de valorización y la Provisión por Incentivo al Retiro.",
        "unidades_fuente": combo("beneficios-por-termino-anticipado",
                                 "reconocimiento-y-valorizacion-de-los-beneficios-por-termino-anticipado-del-vinculo-laboral"),
        "estado_revision_editorial": "lote_10_editorial_completo_sin_validacion_juridica",
        "bloques": [
            lista([
                "La finalización por parte de la entidad del contrato de un empleado antes de la edad normal de retiro.",
                "La aceptación voluntaria por parte del empleado de concluir la relación de trabajo a cambio de tales beneficios.",
            ]),
            parrafo("Se reconocen durante el año como gasto patrimonial y, al término del ejercicio contable, como un pasivo por los beneficios adeudados."),
            parrafo("La entidad que disponga de empleados contratados bajo el régimen laboral del Código del Trabajo deberá constituir una provisión por feriado legal al término de cada ejercicio contable, solo respecto de aquellos cuya relación laboral se encuentre regulada por ese cuerpo legal. El alcance de la provisión sigue al régimen del contrato, no a la totalidad del personal."),
            parrafo("El reconocimiento de los beneficios por término anticipado del vínculo laboral se produce en la primera de las siguientes fechas: cuando la entidad ya no pueda retirar la oferta de estos beneficios, o cuando la entidad reconozca los costos por una reestructuración que quede dentro del alcance de la norma de Provisiones y que involucre el pago de estos beneficios."),
            lista([
                "Si corresponden a una mejora de beneficios post-empleo, se aplican los requerimientos de ese beneficio.",
                "Si se espera que sean liquidados completamente antes de los doce meses después del periodo sobre el que se informa, se aplican los requerimientos de los beneficios a los empleados de corto plazo.",
                "Si no se espera liquidarlos completamente antes de doce meses después del periodo sobre el que se informa, se aplican los requerimientos de los beneficios a los empleados de largo plazo.",
            ]),
            parrafo("En cuanto a la Provisión por Incentivo al Retiro, para su reconocimiento se debe considerar a los empleados que formalmente hayan comunicado su renuncia voluntaria, y se valorizará de acuerdo con la legislación vigente."),
            alerta("La expectativa de que parte del personal podría retirarse no basta para provisionar el incentivo: la fuente exige la comunicación formal de la renuncia voluntaria, y la valorización remite a la legislación vigente."),
            ejemplo(
                "Provisión por Incentivo al Retiro",
                [
                    "Hechos hipotéticos: una municipalidad mantiene un programa de retiro voluntario con incentivo monetario. Al cierre del ejercicio, dos funcionarios han comunicado formalmente su renuncia voluntaria al amparo del programa, y otros cinco solo han manifestado interés de manera informal. Las cifras son ilustrativas.",
                    "Pregunta: ¿a quiénes se extiende el reconocimiento de la provisión al cierre?",
                ],
                [
                    "Los beneficios por término anticipado se reconocen como gasto durante el año y como pasivo por los beneficios adeudados al cierre.",
                    "Para la Provisión por Incentivo al Retiro, la fuente limita el reconocimiento a los empleados que formalmente hayan comunicado su renuncia voluntaria.",
                    "Solo los dos funcionarios con comunicación formal entran en la provisión; el interés informal de los otros cinco no cumple la condición exigida.",
                    "La valorización de la provisión se realiza de acuerdo con la legislación vigente aplicable al incentivo.",
                ],
                "Al cierre se reconoce un pasivo por el incentivo adeudado a los empleados que comunicaron formalmente su renuncia, valorizado conforme a la legislación vigente. Conclusión limitada a los hechos supuestos.",
                [N(25), N(29)],
            ),
        ],
        "relaciones": [
            relacion("provisiones-activos-contingentes-y-pasivos-contingentes", "cgr-resolucion-1-2026:acapite:provisiones-activos-contingentes-y-pasivos-contingentes",
                     "El reconocimiento anticipado de estos beneficios conecta con la norma de provisiones cuando una reestructuración reconocida bajo esa materia involucra el pago de beneficios por término anticipado del vínculo laboral; esta materia conserva sus propias condiciones de reconocimiento y valorización."),
        ],
    },
    {
        "seccion_id": "be-informacion-a-revelar",
        "titulo": "Información a revelar",
        "objetivo": "Organizar las revelaciones exigidas: políticas y gasto, características y riesgos de los planes de beneficios definidos, conciliaciones, activos del plan, suposiciones actuariales, sensibilidad y efecto sobre los flujos de efectivo futuros.",
        "unidades_fuente": combo("informacion-a-revelar"),
        "estado_revision_editorial": "lote_10_editorial_completo_sin_validacion_juridica",
        "bloques": [
            lista([
                "Las políticas contables utilizadas para el reconocimiento de los distintos tipos de beneficios a los empleados.",
                "El monto reconocido como gasto en los planes de contribuciones definidas.",
            ]),
            parrafo("Para los planes de beneficios definidos, la entidad revelará información que explique las características de sus planes y los riesgos asociados, identifique y explique los montos en sus estados financieros que surgen de sus planes, y describa la forma en que sus planes pueden afectar al valor, calendario e incertidumbre de los flujos de efectivo futuros de la entidad."),
            lista([
                "Características de los planes de beneficios definidos, incluyendo la naturaleza de los beneficios proporcionados, una descripción del marco de regulación en que opera el plan y una descripción de cualquier otra responsabilidad de la entidad para el gobierno del plan.",
                "Una descripción de los riesgos a los que el plan expone a la entidad, centrada en los riesgos inusuales, específicos de la entidad y específicos del plan, y en cualquier concentración de riesgo significativa.",
                "Una descripción de las modificaciones del plan, reducciones o liquidaciones.",
                "El criterio sobre el que se ha determinado la tasa de descuento.",
            ]),
            lista([
                "Conciliación del saldo de apertura con el de cierre del pasivo (activo) por beneficios definidos neto, mostrando por separado las conciliaciones sobre los activos del plan, el valor presente de la obligación por beneficios definidos y el efecto del techo del activo.",
                "Conciliación de los derechos de reembolso, con descripción de la relación entre los derechos de reembolso y la obligación relacionada.",
            ]),
            lista([
                "Costo de los servicios del periodo corriente.",
                "Ingresos o gastos por intereses.",
                "Nuevas mediciones del pasivo (activo) de beneficios definidos neto, mostrando por separado el rendimiento de los activos del plan, las ganancias y pérdidas actuariales por cambios en suposiciones demográficas, las ganancias y pérdidas actuariales por cambios en suposiciones financieras, y los cambios en el efecto de limitar un activo al techo del activo, indicando también cómo se determina el beneficio económico máximo disponible.",
                "Costo de servicios pasados y ganancias y pérdidas que surgen de liquidaciones, sin necesidad de distinguirlos cuando ocurren simultáneamente.",
                "Efectos de las variaciones en las tasas de cambio de la moneda extranjera.",
                "Contribuciones al plan, mostrando por separado las del empleador y las de los participantes del plan.",
                "Pagos procedentes del plan, mostrando por separado el monto pagado con respecto a las liquidaciones.",
                "Efectos de las combinaciones de negocios y disposiciones del sector público.",
            ]),
            parrafo("La entidad desagregará el valor razonable de los activos del plan en tipos que distingan su naturaleza y riesgos, subdividiendo cada tipo entre los que tienen precio de mercado cotizado en un mercado activo y los que no lo tienen: efectivo y equivalentes; instrumentos de patrimonio; instrumentos de deuda; propiedad inmobiliaria; derivados; fondos de inversión; títulos valores garantizados por activos; y deuda estructurada. Además, revelará el valor razonable de los instrumentos financieros transferibles propios de la entidad mantenidos como activos del plan, y el de los activos del plan que son propiedades ocupadas por la entidad u otros activos utilizados por esta."),
            parrafo("Las suposiciones actuariales significativas utilizadas para determinar el valor presente de la obligación por beneficios definidos se revelan en términos absolutos, no solo como márgenes entre porcentajes; cuando la información se proporcione en total para una agrupación de planes, se proveerá como promedios ponderados o rangos de valores relativamente pequeños."),
            lista([
                "Un análisis de sensibilidad para cada supuesto actuarial significativo, mostrando cómo la obligación por beneficios definidos habría sido afectada por cambios razonablemente posibles en la suposición relevante al final del periodo.",
                "Los métodos y suposiciones utilizados para preparar los análisis de sensibilidad y las limitaciones de esos métodos.",
                "Los cambios ocurridos desde el periodo anterior en los métodos y suposiciones utilizados, y las razones de estos cambios.",
            ]),
            parrafo("También se revela una descripción de las estrategias para equiparar activos y pasivos utilizadas por el plan o la entidad, incluyendo el uso de rentas vitalicias y otras técnicas, tales como permutas financieras de larga duración para gestionar el riesgo."),
            lista([
                "Una descripción de los acuerdos de financiación y de la política de financiación que afecte a las contribuciones futuras.",
                "Las contribuciones esperadas al plan para el próximo periodo sobre el que se informa.",
                "Información sobre el perfil de vencimientos de la obligación por beneficios definidos, incluyendo el promedio ponderado de la duración de la obligación y, pudiendo incluir, otra información sobre la distribución del calendario de pagos por beneficios.",
            ]),
        ],
        "relaciones": [
            relacion("politicas-contables", "cgr-resolucion-1-2026:acapite:politicas-contables",
                     "La primera revelación exigida son las políticas contables utilizadas para el reconocimiento de los distintos tipos de beneficios a los empleados, que se vincula con los requerimientos generales de revelación de políticas."),
            relacion("efectos-de-las-variaciones-en-lostipos-de-cambio-de-la-moneda-extranjera", "cgr-resolucion-1-2026:acapite:efectos-de-las-variaciones-en-lostipos-de-cambio-de-la-moneda-extranjera",
                     "Las conciliaciones de los planes de beneficios definidos deben mostrar los efectos de las variaciones en las tasas de cambio de la moneda extranjera, cuyo tratamiento general pertenece a esa materia."),
        ],
    },
    {
        "seccion_id": "be-referencia",
        "titulo": "Referencia",
        "objetivo": "Registrar el antecedente de desarrollo de la norma sin incorporarlo como fuente del contenido.",
        "unidades_fuente": combo("referencia"),
        "estado_revision_editorial": "lote_10_editorial_completo_sin_validacion_juridica",
        "bloques": [
            parrafo("La norma de Beneficios a los Empleados se ha desarrollado fundamentalmente a partir de la NICSP 39 Beneficios a los Empleados, contenida en la edición del año 2022 del Manual de Pronunciamientos Internacionales de Contabilidad del Sector Público. Esta mención es de contexto: el contenido explicado se traza únicamente a las unidades oficiales de la Resolución integrada y la NICSP no se incorpora como fuente del material."),
        ],
        "relaciones": [],
    },
]

contenido = {
    "tema_id": "beneficios-a-los-empleados",
    "estado_revision_editorial": "lote_10_editorial_completo_sin_validacion_juridica",
    "resumen_orientacion": "Explica el reconocimiento, valorización e información a revelar de los beneficios a los empleados en el sector público municipal y central: beneficios de corto plazo, beneficios post-empleo en sus dos tipos de plan (contribuciones definidas y beneficios definidos con medición actuarial), otros beneficios a largo plazo y beneficios por término anticipado del vínculo laboral, incluida la provisión por feriado legal y la Provisión por Incentivo al Retiro.",
    "secciones": secciones,
}

# Cobertura: las 128 unidades deben citarse exactamente una vez a nivel de sección.
usadas = [u for s in secciones for u in s["unidades_fuente"]]
oficiales = {u["id"] for u in UNIS}
assert len(usadas) == len(set(usadas)), "Unidades repetidas entre secciones"
assert set(usadas) == oficiales, f"Cobertura incompleta: faltan {len(oficiales - set(usadas))}, sobran {len(set(usadas) - oficiales)}"

destino = RAIZ / "contenido/normativa_guiada/beneficios_a_los_empleados.json"
destino.write_text(json.dumps(contenido, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("secciones:", len(secciones))
print("unidades cubiertas:", len(usadas), "de", len(oficiales))
print("ejemplos:", sum(1 for s in secciones for b in s["bloques"] if b["tipo"] == "ejemplo"))
print("relaciones:", sum(len(s.get("relaciones", [])) for s in secciones))
print("bytes:", destino.stat().st_size)
