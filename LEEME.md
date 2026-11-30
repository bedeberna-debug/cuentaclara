# Aplicación Normativa Contable — prototipo local

Copia ejecutable y actualizada del prototipo recuperado. Es un **prototipo local**, no una versión productiva ni un despliegue publicado.

La normativa y los planes de cuentas resultantes tienen **aplicación obligatoria desde el 1 de enero de 2027**. Normativa conserva el estado documental `corregido_acotado_sin_revalidacion_adicional`.

## Requisitos

- Node.js 18 o superior para el servidor local.
- Python 3 para regenerar datos y ejecutar controles.
- No hay dependencias npm externas: no es necesario ejecutar `npm install`.

## Ejecutar

Desde esta carpeta:

```bash
npm run dev
```

El servidor escucha de forma predeterminada en `127.0.0.1:7100`. También acepta argumentos de host y puerto:

```bash
npm run dev -- --host 127.0.0.1 --port 7100
```

Abrir `http://127.0.0.1:7100/`. Para detener el servidor, usar `Ctrl+C`. No se deja ningún servidor ejecutándose con la entrega.

### Uso offline comprobado

Se comprobó la apertura directa de `index.html` mediante `file://` en Microsoft Edge, sin servidor. El empaquetado `js/data.js` contiene los datos necesarios y la aplicación no depende de CDN, API remota ni conexión a internet.

## Datos integrados

- Normativa: 234 páginas, 3.005 unidades, 120 definiciones de glosario, 186 referencias, 169 referencias internas resueltas y 17 externas identificadas.
- El índice de búsqueda contiene las 3.005 unidades. El texto literal para presentación y el texto derivado para búsqueda se mantienen separados.
- Plan Público activo: 1.354 cuentas.
- Plan Municipal activo: 1.294 cuentas.
- Los resultados totales —1.374 y 1.316 cuentas— se conservan en `data/canonico_respaldo/`, rotulados como respaldo canónico y separados de la interfaz activa.
- La cuenta 930 se representa bajo el contenedor documental 9. No se crea la cuenta o nodo 93 ni se reasigna 930 a 92; sus campos de excepción se conservan.
- Clasificador, Procedimientos y definiciones auxiliares se conservaron sin cambios sustantivos.

El PDF oficial está en `data_sources/NICSP 2026.pdf` y es el enlace de descarga visible en Normativa. Los dos Oficios también se copiaron sin modificaciones a `data_sources/`. Los tres hashes se registran en `controles/integracion_local.json`.

## Normativa guiada: arquitectura y alcance

El módulo organiza la consulta en cuatro niveles, sin alterar el texto canónico:

1. **Portada:** vigencia, buscador, leyenda editorial, cobertura y seis accesos estructurales.
2. **Materia:** mapa de 50 temas —orientación, cinco raíces de capítulo y 44 acápites— con estado explicativo y lectura oficial disponible.
3. **Sección explicativa:** índice local, contenido pedagógico separado, ejemplos hipotéticos y enlaces a sus unidades fuente.
4. **Lectura oficial:** lector jerárquico reutilizable por secciones, numerales y letras, construido desde `tipo`, `padre_id` y `orden_lectura`. Presenta `texto_extraido` literal, expansiones independientes y una ficha auxiliar por unidad con metadatos, referencias, PDF en la página correspondiente y enlace profundo.

Las rutas profundas permiten abrir y compartir un destino exacto. Al abrir una unidad se montan solo sus ancestros necesarios, se desplaza la vista y se sitúa el foco en el destino:

```text
#/normativa
#/normativa/materia/<tema>
#/normativa/materia/<tema>/seccion/<seccion>
#/normativa/materia/<tema>/oficial/<unidad>
#/normativa/buscar?q=<consulta>&materia=<tema>&tipo=<oficial|explicacion|ejemplo|glosario>
```

La explicación detallada cubre **Errores, Estimaciones Contables, Políticas Contables, Marco Conceptual, Instrumentos Financieros, Bienes de Uso, Existencias, Propiedades de Inversión, Costo de Estudios, Proyectos y Programas de Inversión y Activos Intangibles**. Las tres primeras conservan su contenido piloto; Marco Conceptual incorpora 13 secciones y tres ejemplos hipotéticos trazados; Instrumentos Financieros y Bienes de Uso añaden 9 y 10 secciones guiadas, respectivamente, con cuatro ejemplos hipotéticos cada una. El lote 04 incorpora 8 secciones y un caso para Existencias, 11 secciones y dos casos para Propiedades de Inversión, y 6 secciones y un caso para Costo de Estudios, Proyectos y Programas de Inversión. El lote 05 añade 12 secciones y cuatro casos para Activos Intangibles. Los otros **34 acápites** ofrecen lectura oficial jerárquica y permanecen marcados como `explicacion_pendiente`, sin textos de relleno. Las raíces de capítulo y `orientacion-documento` no alteran estos recuentos.

El buscador distingue texto oficial, explicación, ejemplo y glosario; conserva los filtros y enlaza a la sección o unidad exacta. El glosario incluye 120 definiciones. Las referencias `REF-00189` y `REF-00190` se resuelven a sus destinos canónicos; las 17 referencias externas se identifican sin crear enlaces internos ficticios.

El contenido editorial editable reside en:

- `contenido/normativa_guiada/errores.json`
- `contenido/normativa_guiada/estimaciones_contables.json`
- `contenido/normativa_guiada/politicas_contables.json`
- `contenido/normativa_guiada/marco_conceptual.json`
- `contenido/normativa_guiada/instrumentos_financieros.json`
- `contenido/normativa_guiada/bienes_de_uso.json`
- `contenido/normativa_guiada/existencias.json`
- `contenido/normativa_guiada/propiedades_de_inversion.json`
- `contenido/normativa_guiada/costo_estudios_proyectos_programas_inversion.json`
- `contenido/normativa_guiada/activos_intangibles.json`
- `contenido/normativa_guiada/anticipos_de_fondos.json`
- `contenido/normativa_guiada/fondos_en_administracion.json`
- `contenido/normativa_guiada/fondo_comun_municipal.json`
- `contenido/normativa_guiada/inversiones_en_asociadas_y_negocios_conjuntos.json`
- `contenido/normativa_guiada/impuestos.json`
- `contenido/normativa_guiada/transferencias.json`
- `contenido/normativa_guiada/multas.json`
- `contenido/normativa_guiada/ajustes_a_disponibilidades.json`
- `contenido/normativa_guiada/detrimento.json`
- `contenido/normativa_guiada/ingresos_transacciones_contraprestacion.json`
- `contenido/normativa_guiada/efectos_variaciones_tipos_cambio.json`
- `contenido/normativa_guiada/acuerdos_conjuntos.json`
- `contenido/normativa_guiada/beneficios_sociales.json`
- `contenido/normativa_guiada/concesiones.json`
- `contenido/normativa_guiada/agricultura.json`
- `contenido/normativa_guiada/activos_no_corrientes_venta_operaciones_discontinuadas.json`
- `contenido/normativa_guiada/deterioro_activos_generadores_no_generadores.json`
- `contenido/normativa_guiada/estados_financieros.json`
- `contenido/normativa_guiada/estado_situacion_financiera.json`
- `contenido/normativa_guiada/estado_resultados.json`
- `contenido/normativa_guiada/estado_situacion_presupuestaria.json`
- `contenido/normativa_guiada/estado_flujos_efectivo.json`
- `contenido/normativa_guiada/estado_cambios_patrimonio_neto.json`
- `contenido/normativa_guiada/notas_estados_financieros.json`
- `contenido/normativa_guiada/informacion_financiera_segmentos.json`
- `contenido/normativa_guiada/hechos_posteriores_presentacion.json`
- `contenido/normativa_guiada/estados_financieros_consolidados.json`
- `contenido/normativa_guiada/estados_financieros_separados.json`
- `contenido/normativa_guiada/reglas_operatoria_contable.json`
- `contenido/normativa_guiada/esquema_contenido.json`

`scripts/generar_normativa_guiada.py` contrasta la base y los marcadores, deriva las páginas desde `unidad_id` y genera el mapa, el paquete de consulta y la matriz de trazabilidad. Las explicaciones son material de estudio elaborado para la aplicación: **no son texto oficial, interpretación de la CGR ni validación jurídica**. Ante cualquier diferencia prevalece el documento oficial.

**Convención editorial vigente:** las explicaciones detalladas no repiten menciones parentéticas como «(numeral x)», porque la trazabilidad ya está disponible en las fuentes estructuradas por sección. Se conservan las remisiones normativas cuando forman parte del razonamiento y no funcionan meramente como cita de respaldo.

## Descargas por módulo — Anexo 4A

Todos los módulos con archivos tienen un menú **Descargas**, operable con teclado y disponible también al abrir `index.html` sin servidor. El manifiesto `data/descargas.json` declara procedencia, conjunto, temporalidad, advertencias, tamaño y SHA-256; los enlaces usan rutas relativas y atributo `download`.

- **Normativa:** PDF oficial NICSP 2026 y copia canónica JSON completa de `base_estructurada.json`.
- **Clasificador:** XLSX, CSV UTF-8 con BOM y PDF de consulta para los 451 registros. No se identificó un PDF oficial del Clasificador en las fuentes aportadas; el PDF generado está rotulado expresamente como exportación de consulta no oficial.
- **Plan Público:** los dos PDF oficiales y XLSX/CSV de las 1.354 cuentas activas de 2027.
- **Plan Municipal:** los dos PDF oficiales y XLSX/CSV de las 1.294 cuentas activas de 2027.
- **Procedimientos Municipal y Público:** un paquete JSON por sector que conserva por separado procedimientos, asientos modelo, notas explicativas, documentos de respaldo y variantes condicionales, con conteos y hashes fuente.

No se generan descargas adicionales de los resultados totales de los planes: solo se exportan los conjuntos activos. Tampoco se genera XLSX de Procedimientos, porque las fichas principales contienen colecciones relacionales anidadas; JSON evita aplanarlas o perder estructura.

El archivo `Manual de Procedimientos Contables Para el Sector Público 2026.pdf` no está disponible en este espacio. No se ofrece ni se crea un sustituto. Los datos interactivos de Procedimientos **no fueron actualizados** con dicho Manual, y los menús lo advierten expresamente. Los contenidos sustantivos de los demás módulos y las descargas 4A se conservaron sin cambios.

## Regenerar datos

La copia espera que los paquetes canónicos y las fuentes oficiales permanezcan en sus carpetas hermanas originales del espacio de trabajo. Antes de generar, el script comprueba los tres hashes y se detiene ante cualquier discrepancia.

```bash
python scripts/generar_datos.py
```

Este comando ejecuta también `generar_normativa_guiada.py` y regenera Normativa, el mapa y contenido guiado, índices, planes activos, lookups, árboles, respaldos rotulados, las descargas 4A, su manifiesto y `js/data.js`. Los archivos generados no deben editarse manualmente. Las fechas variables de XLSX/PDF se normalizan para que dos ejecuciones produzcan exactamente los mismos hashes.

Para regenerar solamente el mapa y el paquete editorial a partir de los archivos de `contenido/normativa_guiada/`:

```bash
python scripts/generar_normativa_guiada.py
```

Después de este comando independiente debe ejecutarse `generar_datos.py` para actualizar el paquete offline `js/data.js`. Para regenerar únicamente las descargas y actualizar el manifiesto embebido:

```bash
python scripts/generar_descargas_4A.py
```

## Controles

Controles de datos, empaquetado, preservación y repetibilidad, incluidos los 25 controles específicos de Normativa guiada:

```bash
python scripts/controlar_integracion.py
python scripts/controlar_normativa_guiada.py
```

Puerta `recalc`/`verify` de los tres XLSX, usando copias temporales que se eliminan, y control integral 4A:

```bash
python scripts/puerta_xlsx_4A.py
python scripts/controlar_descargas_4A.py
```

Con el servidor local ejecutándose en otra terminal:

```bash
python scripts/probar_http.py
python scripts/probar_http_4A.py
```

Apertura offline con Edge instalado:

```bash
python scripts/probar_offline.py
python scripts/probar_offline_4A.py
```

La prueba específica de Normativa abre todas las rutas profundas y casos editoriales por HTTP y `file://`. Inicia y detiene su propio servidor en un puerto temporal libre, verifica la identidad de la aplicación servida y elimina los perfiles de Edge:

```bash
python scripts/probar_normativa_guiada_5.py
```

`controlar_normativa_guiada.py` es el control histórico del Encargo 5 y exige que `controles/navegador_normativa_guiada_5.json` y `controles/visual_normativa_guiada_5.json` estén superados para declarar el resultado de aquel alcance inicial. Tras las materias detalladas posteriores no representa el estado global; este se verifica con `controlar_integracion.py` y los controles vigentes por lote.

Resultados:

- `controles/integracion_local.json`: fuentes, hashes, entradas, salidas, conteos, reglas, controles y diferencias respecto de la copia original.
- `controles/http.json`: respuestas HTTP, MIME y seguridad de rutas.
- `controles/offline.json`: apertura directa sin servidor.
- `controles/pruebas_humo.json` y `controles/pruebas_humo.md`: recorrido de aplicación del Encargo 4.
- `controles/descargas_4A.json`: control integral de los 15 enlaces, conciliación de formatos, preservación y evidencias.
- `controles/xlsx_4A.json`: recálculo en copias y verificación de los XLSX entregables.
- `controles/pdf_4A.json`: inspección automática y visual del PDF de consulta.
- `controles/http_4A.json`: descarga HTTP efectiva de los 15 enlaces, con MIME, tamaño y hash, más rutas principales.
- `controles/navegador_4A.json`: siete rutas, menús, teclado, etiquetas, regresiones y recuperación de archivos dentro del navegador. El visor no confirmó el guardado en disco del clic de prueba; no se afirma ese guardado.
- `controles/offline_4A.json`: siete rutas mediante `file://` y lectura local de todos los archivos enlazados.
- `controles/matriz_contenido_normativa_guiada.json`: trazabilidad de secciones, ejemplos, unidades fuente y páginas.
- `controles/navegador_normativa_guiada_5.json`: resultados por ruta y transporte HTTP/`file://`.
- `controles/visual_normativa_guiada_5.json` y `controles/visuales_5/`: revisión visual responsive, modo oscuro, objetivos táctiles, teclado, red y consola.
- `controles/normativa_guiada_5.json`: cobertura, identidad canónica, preservación, alcance editorial, sintaxis, repetibilidad y estado consolidado **histórico del Encargo 5**.

## Defectos técnicos corregidos

- Se adaptaron los datos canónicos a las estructuras de capítulos, jerarquías y lookups que consume el prototipo.
- La búsqueda normativa utiliza el texto derivado, pero presenta el texto literal; cada resultado abre su unidad estable correspondiente.
- El constructor de árboles admite niveles intermedios no publicados, necesario para ubicar 930 bajo 9 sin inventar 93.
- La búsqueda por denominación de planes usa `denominacion_busqueda`; la presentación conserva `denominacion_fiel`.
- Se sustituyó la transcripción anterior por el PDF oficial de Normativa.
- Se añadió un servidor estático local con módulos nativos de Node.js, tipos MIME y protección de rutas.
- Normativa dispone ahora de navegación completa por materias y unidades, rutas profundas, búsqueda diferenciada y explicaciones pilotos trazables.


## Ajustes de interacción y vínculos — Encargo 6

Estado: `ajustes_interaccion_y_vinculos_operativos`. Respaldo previo en
`../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-28_pre_6_interaccion`
(hashes en `controles/pre_6_hashes.json`).

### Selector lateral de módulos

- Botón conmutador **Minimizar/Expandir** en un recuadro de color distintivo, junto al título
  "Normativa Contable — Sector Público y Municipal". `aria-expanded` refleja el estado y la
  preferencia se recuerda entre sesiones.
- Minimizado, cada módulo se reduce a su icono atenuado más una **pastilla de color permanente**
  identificatoria del módulo (visible sin hover y sin selección). El módulo activo se
  diferencia además por recuadro y borde de su color.
- En pantallas estrechas (≤ 768 px) el selector permanece como riel de 56 px y el botón lo
  abre como **panel temporal** con fondo oscuro, cierre por el mismo botón, selección de
  módulo, clic fuera y tecla Escape; el foco se gestiona al abrir y cerrar.

### Interacción de árboles y jerarquía

- El control de expansión de Clasificador, Plan Municipal y Plan Público es ahora un botón
  real (`type="button"`, `aria-expanded`, `aria-label`), de 32 × 32 px en escritorio y
  44 × 44 px en táctil, con recuadro en tinte del módulo; pulsarlo expande/contrae **sin**
  abrir la ficha, y el resto de la fila sigue abriéndola. Las hojas conservan un espacio
  no interactivo para la alineación.
- Ingresos y Gastos del Clasificador inician contraídos y mantienen **estado independiente**:
  expandir o contraer una rama no modifica la otra; `collapseAll` no las reagrega y
  `expandAll` las abre por orden explícito; la navegación desde el índice expande solo la
  ruta del resultado.
- Cada fila de árbol lleva un color de fondo según su nivel jerárquico (`data-level`): el nivel
  superior conserva el acento del módulo y los niveles inferiores usan tonos base diferenciados
  (azul, verde, ámbar, violeta, teal, terracota y pizarra), con variantes para modo oscuro;
  hover y selección siguen siendo distinguibles.
- Botón **Color nivel** en la barra de Clasificador, Plan Municipal y Plan Público: retira el
  color de fondo de todas las filas y deja la vista plana anterior; `aria-pressed` refleja el
  estado y la preferencia se recuerda entre sesiones.

### Color por identidad de módulo

- Tarjetas de Inicio, opciones del menú y selector de descargas usan el color de **su propio**
  módulo mediante `data-module-id` y variantes para modo claro y oscuro, sin depender solo
  del color: se conservan icono, título, código, nivel y etiquetas.

### Vínculos de cuentas citadas en Procedimientos

- Resolución compartida (`js/cuentas.js`) para ambos sectores: coincidencia exacta,
  normalización sin separadores de presentación (puntos/espacios) y aceptación solo cuando
  la clave normalizada conduce a **una única cuenta activa**; sin truncamiento de dígitos.
- Resultado: 2.106 citas municipales y 1.680 públicas resueltas; quedan **10 y 30 pendientes
  clasificadas como `no_encontrada`** (no figuran en el resultado total). No se repararon ni
  se forzaron a cero. 0 ambiguas.
- El popover muestra la denominación del plan activo 2027 y, cuando difiere, la equivalencia
  entre código citado y canónico; la navegación usa el código canónico codificado en la URL y
  expande exactamente su ruta. Las citas sin cuenta activa conservan apariencia no
  interactiva con explicación específica.

### Controles del encargo

- `controles/ajustes_interaccion_6.json` (HTTP, DOM y capturas en `controles/visuales_6/`),
  `controles/vinculos_cuentas_6.json` (línea base, resultados, pendientes, integridad),
  `controles/linea_base_vinculos_6.json` y `scripts/probar_*_6.*`.

### app.html

`app.html` es un **archivo histórico no utilizado** por la aplicación vigente; la entrada
ejecutable es `index.html`. No actualizar `app.html` como segunda implementación.

## Ajustes del 28-11-2026 (post Encargo 6)

Tres correcciones sobre el módulo interactivo, verificadas en navegador Edge
headless (`scripts/verificar_alcances_28.js`, 8/8 superados; capturas 16–18 en
`controles/visuales_6/`; registro en `controles/ajustes_interaccion_6.json`):

1. **Independencia ING/GAS en Clasificador.** Las raíces del árbol no traían `id`
   en el archivo de datos, así que ambas resolvían a `undefined` y compartían la
   misma clave de expansión: al desplegar Ingresos también se desplegaba Gastos.
   Corrección sin tocar datos: `js/modules/clasificador.js` normaliza en memoria
   las raíces a `Ingresos`/`Gastos` (la convención que ya usan sus hijos y la
   vista plana), y `renderTree` en `js/app.js` usa un respaldo por `code` si un
   nodo no trae `id`.
2. **Procedimientos: «expandir todas» no mostraba el contenido.** `renderList`
   invocaba `renderProcDetail` antes de anclar el cuerpo a la tarjeta, y el
   detalle se busca por `querySelector('#proc-body-<cod>')`: quedaba vacío y el
   clic solo ensanchaba la fila. Corrección: anclar `header` y `body` antes de
   renderizar el detalle (ambos archivos de Procedimientos).
3. **Tarjeta de presentación superior.** Clasificador, Plan Municipal, Plan
   Público y ambos Procedimientos muestran ahora, al inicio de la página, una
   tarjeta con el título del módulo y una leyenda breve (helper
   `renderModuleHero` en `js/app.js`, estilos `.module-hero` con acento del
   módulo), al estilo del hero de Normativa.

## Lote 01 — Marco Conceptual

Estado: `lote_01_marco_conceptual_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-28_pre_7_marco_conceptual`; los hashes iniciales están en `controles/pre_7_marco_conceptual_hashes.json`.

Para repetir el control editorial, de esquema, preservación y doble generación:

```bash
npm run controlar:lote01
```

Para las pruebas reales en Edge, con el servidor temporal escuchando en `127.0.0.1:7317`:

```bash
npm run dev -- --host 127.0.0.1 --port 7317
npm run probar:lote01
```

El resultado se registra en `controles/lote_01_marco_conceptual.json`, `controles/navegador_lote_01_marco_conceptual.json`, `controles/visual_lote_01_marco_conceptual.json` y `controles/regresiones_lote_01_marco_conceptual.json`. Las capturas revisadas están en `controles/visuales_7/`. El estado indica integración editorial y controles técnicos superados, no validación jurídica independiente ni cobertura completa del módulo.

## Anexo 7A — Mapa de materias y lectura oficial

Estado: `anexo_7a_mapa_y_lectura_oficial_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-29_pre_7a_mapa_lectura` (144 archivos, comparación de hashes sin diferencias); los hashes iniciales están en `controles/pre_7a_hashes.json` y la línea base del comportamiento anterior en `controles/linea_base_7a_pre.json`.

Qué se corrigió:

- **Mapa de materias.** La Orientación deja de presentarse como materia; abre directamente el lector oficial. Los capítulos estructurales (I a IV, Anexos) se presentan como índice de hijos, con nota de encabezado estructural y sin ficha de materia. El grupo cuyo tema principal es un documento ya no genera el botón «Abrir acceso estructural» en la portada.
- **Lector oficial.** Se eliminaron el rótulo «Texto oficial» repetido y el número de página bajo cada texto; las acciones pasaron a iconos SVG locales 24×24 con leyenda superior (ficha, expandir, tamaño de letra, contenido) en recuadros de color diferenciado, con aria-label y title. El cierre de unidades usa un botón de icono en el propio recuadro.
- **Ficha lateral estable en escritorio.** La causa del salto al inicio era la devolución de foco sin `preventScroll` al cerrar la ficha; además el host lateral no reservaba espacio, de modo que abrir o cerrar la ficha reordenaba el texto. Ahora el carril lateral reserva la columna en escritorio, el panel es `sticky` con `max-height: calc(100vh - 32px)` y scroll interno solo cuando el contenido es largo, y el foco se devuelve con `focus({ preventScroll: true })` al elemento que abrió la ficha. Medido en Edge: con el panel visible, scroll 697 antes y después de cambiar de ficha; apertura y cierre sin reordenamiento.

Para repetir el control estático (respaldo, hashes, métricas, datos, módulos ajenos, descargas, sintaxis y regresiones):

```bash
npm run controlar:7a
```

Para medir de nuevo la línea base del comportamiento:

```bash
npm run linea-base:7a
```

Para las pruebas reales en Edge, con el servidor temporal escuchando en `127.0.0.1:7317`:

```bash
npm run dev -- --host 127.0.0.1 --port 7317
npm run probar:lote01
```

El resultado se registra en `controles/anexo_7a_mapa_y_lectura_oficial.json`; las capturas revisadas están en `controles/visuales_7/`. La última ejecución de la batería interactiva fue de 78/78 pruebas superadas, con las regresiones del Encargo 6 (47/47) y los controles de integración (19/19) y descargas 4A también superados.

Límites: la columna lateral queda reservada en escritorio (solo se libera en vista ≤1100 px); el buscador conserva los temas estructurales en su filtro por materia; y el control offline heredado del Anexo 4A queda obsoleto y no se presenta como superado.

## Anexo 7B — Selector de lectura, controles compactos y navegación de secciones

Estado: `anexo_7b_lector_y_secciones_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-29_pre_7b_lector_secciones` (152 archivos, comparación de hashes sin diferencias); los hashes iniciales están en `controles/pre_7b_hashes.json` y la línea base del comportamiento anterior en `controles/linea_base_7b_pre.json`.

Qué se corrigió:

- **Selector junto al título.** El enlace «Lectura oficial segmentada» dejó de estar al final del índice lateral y ahora se ubica en el encabezado de la materia, al costado del título.
- **Controles del lector compactos.** Los botones de ficha, expandir y tamaño de letra pasaron de 44 px a 30 px y el recuadro +/− de las secciones de 30 px a 24 px, quedando dentro del margen del título de cada unidad. En pantallas ≤ 768 px se restauran 44 px por media query.
- **Cambio de sección sin salto.** Elegir otra sección en «En esta materia» ya no reinicia el scroll: el clic se intercepta, solo se intercambia el panel central (`article.ng-section`), se actualiza el estado activo y la URL con `history.pushState` (sin `hashchange`). Medido en Edge: scroll 600 se conserva (±4 px) al cambiar de sección; antes saltaba a 0. Entrar desde el buscador o el mapa sigue cargando la vista completa (scroll al inicio), comportamiento estándar.
- **Conexiones en desplegable.** El listado de enlaces a páginas del PDF oficial («Base oficial de la sección», «Regla oficial que ilustra») quedó contenido en un `<details>` cerrado por defecto, con resumen que muestra la condición de texto oficial y el número de conexiones.

Para repetir el control estático del Anexo 7B (respaldo, hashes, métricas, datos, módulos ajenos, descargas, correcciones aplicadas y regresiones de los Anexos 4A, 6 y 7A):

```bash
npm run controlar:7b
```

Para medir de nuevo la línea base del salto de sección:

```bash
npm run linea-base:7b
```

Para las pruebas reales en Edge, con el servidor temporal escuchando en `127.0.0.1:7317`:

```bash
npm run dev -- --host 127.0.0.1 --port 7317
npm run probar:lote01
```

El resultado se registra en `controles/anexo_7b_lector_y_secciones.json`; la batería interactiva fue de 86/86 pruebas superadas (78 anteriores más 8 del Anexo 7B) y el control estático de 25/25. Las capturas revisadas están en `controles/visuales_7/`.

## Lote 02 — Instrumentos Financieros

Estado: `lote_02_instrumentos_financieros_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-29_pre_8_instrumentos_financieros` (159 archivos, comparación de hashes sin diferencias); los hashes iniciales están en `controles/pre_8_hashes.json` y `controles/pre_8_instrumentos_financieros_hashes.json`.

Qué se integró:

- **Explicación editorial detallada** de Instrumentos Financieros (páginas 35–49 del PDF oficial, 253 unidades) en `contenido/normativa_guiada/instrumentos_financieros.json`: 9 secciones guiadas y 4 ejemplos hipotéticos con supuestos, desarrollo, resultado y trazabilidad a las unidades oficiales. Las 227 unidades sustantivas de la materia (96 numerales, 108 letras, 22 numerales romanos y 1 párrafo) quedan citadas como fuente, sin unidades externas como fuente principal y con relaciones a otras materias validadas contra el mapa.
- **Métricas finales:** 5 materias con explicación detallada (3 pilotos, Marco Conceptual e Instrumentos Financieros) y 39 acápites con explicación pendiente.
- **Lector y contadores sin cambios de código:** el lector oficial del Anexo 7B renderiza la nueva materia; los contadores se derivan del mapa.

Para repetir la generación y el control editorial, de esquema, preservación y doble generación:

```bash
python scripts/generar_datos.py
python scripts/controlar_lote_02_instrumentos_financieros.py
```

Para las pruebas reales en Edge, con el servidor temporal escuchando en `127.0.0.1:7319`:

```bash
node servidor.mjs --host 127.0.0.1 --port 7319
node scripts/probar_lote_02_instrumentos_financieros.js
```

El resultado se registra en `controles/lote_02_instrumentos_financieros.json`, `controles/navegador_lote_02_instrumentos_financieros.json` y `controles/regresiones_lote_02_instrumentos_financieros.json`. Las capturas revisadas están en `controles/visuales_8/`. La batería del lote fue de 40/40 pruebas superadas y las regresiones (interacción, vínculos, integración, descargas, ajustes, HTTP, offline y lector) quedaron superadas. El estado indica integración editorial y controles técnicos superados, no validación jurídica independiente ni cobertura completa del módulo.

Límites: los controles de los Anexos 7A y 7B no se re-ejecutaron en este lote (sus scripts hardcodean las métricas 4/40 anteriores a la integración); su conservación se acredita con los informes vigentes y las pruebas del lote 02. Los cuatro archivos editoriales anteriores y las fuentes canónicas quedaron byte por byte iguales al respaldo.

## Lote 03 — Bienes de Uso

Estado: `lote_03_bienes_de_uso_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-29_pre_9_bienes_de_uso` (174 archivos, comparación de hashes sin diferencias); los hashes iniciales están en `controles/pre_9_bienes_de_uso_hashes.json` y `controles/pre_9_hashes.json`.

Qué se integró:

- **Explicación editorial detallada** de Bienes de Uso (páginas 55–66 del PDF oficial, 160 unidades: 1 acápite, 19 secciones, 87 numerales, 45 letras, 2 notas al pie y 6 numerales romanos) en `contenido/normativa_guiada/bienes_de_uso.json`: 10 secciones guiadas y 4 ejemplos hipotéticos con supuestos, desarrollo, resultado y trazabilidad a las unidades oficiales. Las 138 unidades sustantivas de la materia quedan citadas como fuente, sin unidades externas como fuente principal y con relaciones a otras materias validadas contra el mapa. Incluye tabla comparativa del Modelo del Costo y del Modelo de Revaluación y guía de aplicabilidad de las cinco categorías de bienes especiales con sus ámbitos (FNDR a Gobiernos Regionales; militares especializados exclusivos del Gobierno Central).
- **Métricas finales:** 6 materias con explicación detallada (3 pilotos, Marco Conceptual, Instrumentos Financieros y Bienes de Uso) y 38 acápites con explicación pendiente.
- **Lector y contadores sin cambios de código:** el lector oficial del Anexo 7B renderiza la nueva materia; las dos notas al pie se muestran asociadas al acápite sin convertirse en numerales; los 6 numerales romanos del numeral 80 e) conservan jerarquía, ficha y enlaces profundos; los contadores se derivan del mapa.

Para repetir la generación y el control editorial, de esquema, preservación y doble generación:

```bash
python scripts/generar_datos.py
python scripts/controlar_lote_03_bienes_de_uso.py
```

Para las pruebas reales en Edge, con el servidor temporal escuchando en `127.0.0.1:7319`:

```bash
node servidor.mjs --host 127.0.0.1 --port 7319
node scripts/probar_lote_03_bienes_de_uso.js
```

El resultado se registra en `controles/lote_03_bienes_de_uso.json`, `controles/navegador_lote_03_bienes_de_uso.json` y `controles/regresiones_lote_03_bienes_de_uso.json`. Las capturas revisadas están en `controles/visuales_9/`. La batería del lote fue de 42/42 pruebas superadas y las regresiones (interacción, vínculos, integración, descargas, ajustes, HTTP, offline y lector) quedaron superadas. El estado indica integración editorial y controles técnicos superados, no validación jurídica independiente ni cobertura completa del módulo.

Límites: los controles de los Anexos 7A y 7B no se re-ejecutaron en este lote (sus scripts hardcodean las métricas 4/40 anteriores a la integración); su conservación se acredita con los informes vigentes y las pruebas del lote 03. Los cinco archivos editoriales anteriores y las fuentes canónicas quedaron byte por byte iguales al respaldo.

## Lote 04 — Activos y mediciones específicas

Estado: `lote_04_activos_mediciones_especificas_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-29_pre_10_activos_mediciones` (191 archivos y 82.344.571 bytes, comparación inicial sin diferencias); los hashes iniciales están en `controles/pre_10_activos_mediciones_hashes.json`.

Qué se integró:

- **Existencias** (`existencias.json`): 59 unidades en páginas 51–54, ocho secciones guiadas y un caso hipotético. Distingue valorización inicial, valorización posterior, asignación del costo mediante FIFO o CPP y reconocimiento como gasto; cita las 50 unidades sustantivas de la materia.
- **Propiedades de Inversión** (`propiedades_de_inversion.json`): 61 unidades en páginas 78–81, once secciones guiadas y dos casos hipotéticos. Cita las 49 unidades sustantivas, incluida la nota al pie 3 asociada al acápite; separa baja, deterioro y reclasificación, y mantiene los tres ejemplos del numeral 24 como ejemplos oficiales, no pedagógicos.
- **Costo de Estudios, Proyectos y Programas de Inversión** (`costo_estudios_proyectos_programas_inversion.json`): 36 unidades en páginas 82–84, seis secciones guiadas y un caso hipotético. Cita las 29 unidades sustantivas, limita los programas al Gobierno Central y diferencia Anticipos a contratistas de Anticipos de Fondos sin importar el tratamiento del otro acápite.
- **Trazabilidad y métricas:** las 128 unidades sustantivas del lote están citadas en sus propias materias; las unidades externas aparecen solo como relaciones. El mapa deriva 9 materias detalladas, 3 pilotos conservados y 35 acápites pendientes. No se modificaron el esquema, el renderizador ni los seis archivos editoriales anteriores.

Para repetir la generación y los controles editoriales, de esquema, preservación y doble generación:

```bash
python scripts/generar_datos.py
python scripts/controlar_lote_04_activos_mediciones.py
```

Para las pruebas reales en Edge, con un servidor temporal en `127.0.0.1:7319` que debe detenerse al terminar:

```bash
node servidor.mjs --host 127.0.0.1 --port 7319
node scripts/probar_lote_04_activos_mediciones.js
```

El resultado se registra en `controles/lote_04_activos_mediciones_especificas.json`, `controles/navegador_lote_04_activos_mediciones.json` y `controles/regresiones_lote_04_activos_mediciones.json`; las capturas están en `controles/visuales_10/`. La batería específica en Edge terminó con **48/48 pruebas superadas**, sin errores de consola ni HTTP. Los controles estáticos suman **70/70**: 35/35 del control integral del lote, 19/19 de integración y 16/16 de descargas 4A. Las siete regresiones aplicables quedaron superadas, incluidos ajustes 47/47, HTTP 4A con 15 descargas y 21 rutas, y offline 4A con siete rutas. El estado representa integración editorial y controles técnicos superados, no validación jurídica independiente ni cobertura completa del módulo.

Límites: los controles de los Anexos 7A y 7B no se re-ejecutan porque hardcodean las métricas 4/40 anteriores a los lotes editoriales. El legado `probar_offline.py` tampoco se presenta como superado por su expectativa obsoleta `js/data.js?v=3`; el offline vigente se verifica con `probar_offline_4A.py` y las rutas `file://` del lote 04. Procedimientos conserva su pendiente preexistente respecto del Manual 2026.

## Lote 05 — Activos Intangibles

Estado: `lote_05_activos_intangibles_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-29_pre_11_activos_intangibles` (210 archivos y 84.111.445 bytes, comparación inicial byte por byte); los hashes iniciales están en `controles/pre_11_activos_intangibles_hashes.json`.

Qué se integró:

- **Explicación editorial detallada** (`activos_intangibles.json`): 160 unidades en páginas 67–77, organizadas en 12 secciones guiadas y cuatro casos hipotéticos. Desarrolla alcance, identificabilidad, control, reconocimiento, adquisición y generación interna, valorización, erogaciones posteriores, amortización, deterioro, disminuciones, categorías de intangibles, revelación y referencia. Las 138 unidades sustantivas están citadas en su propia materia; las externas aparecen solo como relaciones delimitadas.
- **Recursos de comprensión:** cuatro casos con hechos, pregunta, desarrollo, conclusión limitada y fuentes oficiales, más una tabla comparativa de vida útil finita e indefinida. No se añadieron vidas útiles, tasas, fórmulas ni tratamientos externos. Las remisiones literales de 26 d) al numeral 19 y del numeral 40 al numeral 33 se conservaron sin corrección doctrinal.
- **Compatibilidad oficial comprobada:** el párrafo de Valorización Inicial conserva tipo, ubicación y literal; los seis numerales romanos mantienen jerarquía y enlaces profundos; Generados Internamente reúne 31 descendientes e Información a Revelar 23; «Principales tipos de Intangibles» permanece como rótulo sin descendientes ni controles vacíos.
- **Trazabilidad y métricas:** 10 materias detalladas, 3 pilotos conservados y 34 acápites pendientes. No se modificaron el esquema, el renderizador, las fuentes canónicas ni los nueve archivos editoriales anteriores.

Para repetir la generación y los controles editoriales, de esquema, preservación y doble generación:

```bash
python scripts/generar_datos.py
python scripts/controlar_lote_05_activos_intangibles.py
```

Para las pruebas reales en Edge, con un servidor temporal en `127.0.0.1:7319` que debe detenerse al terminar:

```bash
node servidor.mjs --host 127.0.0.1 --port 7319
node scripts/probar_lote_05_activos_intangibles.js
```

El resultado se registra en `controles/lote_05_activos_intangibles.json`, `controles/navegador_lote_05_activos_intangibles.json` y `controles/regresiones_lote_05_activos_intangibles.json`; las capturas están en `controles/visuales_11/`. La batería específica en Edge terminó con **48/48 pruebas superadas**, sin errores de consola ni HTTP. Los controles estáticos suman **70/70**: 35/35 del control integral del lote, 19/19 de integración y 16/16 de descargas 4A. Las siete regresiones aplicables quedaron superadas, incluidos ajustes 47/47, HTTP 4A con 15 descargas y 21 rutas, y offline 4A con siete rutas. El estado representa integración editorial y controles técnicos superados, no validación jurídica independiente ni cobertura completa del módulo.

Límites: los controles de los Anexos 7A y 7B no se re-ejecutan porque hardcodean las métricas 4/40 anteriores a los lotes editoriales. El legado `probar_offline.py` tampoco se presenta como superado por su expectativa obsoleta `js/data.js?v=3`; el offline vigente se verifica con `probar_offline_4A.py` y las rutas `file://` del lote 05. Procedimientos conserva su pendiente preexistente respecto del Manual 2026.

## Lote 06 — Operaciones con fondos e inversiones

Estado: `lote_06_operaciones_fondos_inversiones_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-29_pre_lote_06_operaciones_fondos_inversiones` —227 archivos y 85.713.503 bytes—; los hashes iniciales están en `controles/pre_lote_06_operaciones_fondos_inversiones_hashes.json`.

Qué se integró:

- **Anticipos de Fondos** (`anticipos_de_fondos.json`): 13 unidades oficiales en la página 50, cinco secciones guiadas y un caso hipotético. Desarrolla naturaleza, reconocimiento al valor nominal, aprobación de la rendición, reintegro, incorporación presupuestaria legal y reclasificación por falta oportuna de rendición. Cita sus ocho unidades sustantivas.
- **Fondos en Administración** (`fondos_en_administracion.json`): 14 unidades oficiales en la página 105, cinco secciones guiadas y un caso hipotético bilateral. Distingue la mirada del receptor y del otorgante, la aplicación, la rendición mensual, el cierre aprobado, la restitución y los bienes que pasan al patrimonio receptor. Cita sus nueve unidades sustantivas.
- **Fondo Común Municipal** (`fondo_comun_municipal.json`): 32 unidades oficiales en páginas 159–161, cinco secciones guiadas y un caso hipotético. Explica la conformación por ocho aportes, recaudación, aporte municipal, reajustes, distribución, anticipos, remesas y participación; preserva la nota oficial sobre multas TAG. Cita sus 26 unidades sustantivas.
- **Inversiones en Asociadas y Negocios Conjuntos** (`inversiones_en_asociadas_y_negocios_conjuntos.json`): 55 unidades oficiales en páginas 162–166, siete secciones guiadas y un caso hipotético. Desarrolla influencia significativa, límites frente a Instrumentos Financieros y Consolidados, método de la participación, discontinuación y deterioro. Cita sus 48 unidades sustantivas, incluidos 17 letras y dos numerales romanos.
- **Trazabilidad y métricas:** 91 unidades sustantivas citadas en sus propias materias, 22 secciones y cuatro casos hipotéticos. Las relaciones externas quedan separadas como relaciones. El mapa deriva **14 materias detalladas** —tres pilotos y once explicaciones posteriores—, 3 pilotos conservados y **30 acápites pendientes**. No se modificaron el esquema, el renderizador, las fuentes canónicas ni los diez contenidos editoriales anteriores.

Para repetir la generación y el control dirigido:

```bash
python scripts/generar_datos.py
python scripts/controlar_lote_06_operaciones_fondos_inversiones.py
```

El resultado se registra en `controles/lote_06_operaciones_fondos_inversiones.json`. El control específico terminó con **20/20 pruebas superadas** y la integración general vigente con **19/19**. El paquete offline `js/data.js` quedó actualizado. A petición del encargo no se repitió la batería completa de navegador ya superada para el lector. El estado representa integración editorial y controles técnicos dirigidos, no validación jurídica independiente.

Límites: se conservan las excepciones heredadas de los Anexos 7A/7B y de `probar_offline.py`, y Procedimientos mantiene su pendiente respecto del Manual 2026.

## Lote 07 — Impuestos, Transferencias, Multas, Ajustes y Detrimento

Estado: `lote_07_impuestos_transferencias_multas_disponibilidades_detrimento_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-29_pre_lote_07_impuestos_transferencias_multas_disponibilidades_detrimento` —211 archivos y 82.052.309 bytes—; los hashes iniciales están en `controles/pre_lote_07_impuestos_transferencias_multas_disponibilidades_detrimento_hashes.json`.

Qué se integró:

- **Impuestos** (`impuestos.json`): 32 unidades oficiales en páginas 123–124, cinco secciones guiadas y un caso hipotético. Desarrolla concepto, tributos municipales, reconocimiento desde el hecho imponible, ingreso bruto con gastos separados, intereses y multas en cuentas propias, medición legal, estimaciones de cierre, ajustes por cambios de estimación, anticipos, créditos tributarios y presentación neta. Cita sus 25 unidades sustantivas.
- **Transferencias** (`transferencias.json`): 48 unidades oficiales en páginas 125–128, siete secciones guiadas y un caso hipotético. Desarrolla concepto, estipulaciones, condiciones y restricciones, donaciones, reconocimiento por control del activo, transferencias monetarias con y sin condiciones, transferencias en especies, aporte fiscal y revelaciones. Cita sus 37 unidades sustantivas.
- **Multas** (`multas.json`): 43 unidades oficiales en páginas 129–131, seis secciones guiadas y un caso hipotético. Desarrolla concepto y exclusiones, reconocimiento desde la cuenta por cobrar, cumplimiento en modalidades no monetarias, recaudación por cuenta de terceros, condonaciones, principales tipos municipales y frecuentes del sector público, medición al valor nominal con rebajas y revelaciones. Cita sus 35 unidades sustantivas.
- **Ajustes a Disponibilidades** (`ajustes_a_disponibilidades.json`): 20 unidades oficiales en páginas 136–137, cinco secciones guiadas y un caso hipotético. Desarrolla propósito, documentos caducados y protestados, la declaración de incobrabilidad con efecto solo contable y financiero —sin extinguir la deuda— y la remisión a Detrimento e Instrumentos Financieros. Cita sus 15 unidades sustantivas.
- **Detrimento** (`detrimento.json`): 24 unidades oficiales en páginas 138–139, seis secciones guiadas y un caso hipotético. Desarrolla concepto, detrimento patrimonial de fondos, detrimento de bienes según su causa, constitución del deudor por sentencia, reajustes e intereses, y reposición en dinero o especies. Cita sus 17 unidades sustantivas.
- **Trazabilidad y métricas:** 129 unidades sustantivas citadas en sus propias materias, 29 secciones y cinco casos hipotéticos. Las relaciones externas quedan separadas como relaciones. El mapa deriva **19 materias detalladas** —tres pilotos y dieciséis explicaciones posteriores— y **25 acápites pendientes**. No se modificaron el esquema, el renderizador, las fuentes canónicas —3.005 unidades, 234 páginas, 186 referencias y 120 definiciones sin cambios— ni los catorce contenidos editoriales anteriores.

Para repetir la generación y el control dirigido:

```bash
python scripts/generar_datos.py
python scripts/controlar_lote_07_impuestos_transferencias_multas_disponibilidades_detrimento.py
```

El resultado se registra en `controles/lote_07_impuestos_transferencias_multas_disponibilidades_detrimento.json`. El control específico terminó con **22/22 pruebas superadas** y la integración general vigente con **19/19**. El paquete offline `js/data.js` quedó actualizado. A petición del encargo no se repitió la batería completa de navegador ya superada para el lector. El estado representa integración editorial y controles técnicos dirigidos, no validación jurídica independiente.

Límites: se conservan las excepciones heredadas de los Anexos 7A/7B y de `probar_offline.py`, y Procedimientos mantiene su pendiente respecto del Manual 2026. El control del lote lee el respaldo con rutas extendidas de Windows, porque la profundidad del árbol heredado supera el límite clásico de 260 caracteres en cinco rutas de contenido.

## Lote 08 — Ingresos con Contraprestación, Tipos de Cambio, Acuerdos Conjuntos y Beneficios Sociales

Estado: `lote_08_ingresos_tipos_cambio_acuerdos_beneficios_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-29_pre_lote_08` —244 archivos y 86.812.715 bytes—; los hashes iniciales están en `controles/pre_lote_08_ingresos_tipos_cambio_acuerdos_beneficios_hashes.json`.

Qué se integró:

- **Ingresos de Transacciones con Contraprestación** (`ingresos_transacciones_contraprestacion.json`): 54 unidades oficiales en páginas 132–135, ocho secciones guiadas y un caso hipotético. Desarrolla concepto, transacciones comprendidas, exclusión de la venta de bienes de uso, reglas de canje, reconocimiento, anticipos, prestación de servicios por grado de realización, venta de bienes, uso de activos por terceros, multas por incumplimiento de contrato, valorización al valor razonable y revelaciones. Cita sus 43 unidades sustantivas.
- **Efectos de las Variaciones en los Tipos de Cambio de la Moneda Extranjera** (`efectos_variaciones_tipos_cambio.json`): 47 unidades oficiales en páginas 140–143, siete secciones guiadas y un caso hipotético. Desarrolla moneda funcional y de presentación en pesos, reconocimiento inicial al tipo de cambio observado, los tres conjuntos de registros del Gobierno Central, valorización posterior de partidas monetarias y no monetarias, efectos en el Estado de Flujos de Efectivo y revelaciones. Cita sus 39 unidades sustantivas.
- **Acuerdos Conjuntos** (`acuerdos_conjuntos.json`): 40 unidades oficiales en páginas 167–169, seis secciones guiadas y un caso hipotético. Desarrolla control conjunto, acuerdo contractual, clasificación entre operación y negocio conjunto, rol de la entidad separada, reconocimiento por partes en operaciones conjuntas, estados financieros separados y la remisión a Inversiones en Asociadas y Negocios Conjuntos. Cita sus 32 unidades sustantivas.
- **Beneficios Sociales** (`beneficios_sociales.json`): 47 unidades oficiales en páginas 170–172, seis secciones guiadas y un caso hipotético. Desarrolla definición y exclusiones, suceso pasado de elegibilidad, reconocimiento de pasivo y gasto, mejor estimación, valor presente con la tasa de endeudamiento del Fisco, actualización de unidades reajustables UF y UTM y revelaciones. Cita sus 39 unidades sustantivas.
- **Trazabilidad y métricas:** 153 unidades sustantivas citadas en sus propias materias, 27 secciones y cuatro casos hipotéticos. Las relaciones externas quedan separadas como relaciones. El mapa deriva **23 materias detalladas** —tres pilotos y veinte explicaciones posteriores— y **21 acápites pendientes**. No se modificaron el esquema, el renderizador, las fuentes canónicas —3.005 unidades, 234 páginas, 186 referencias y 120 definiciones sin cambios— ni los diecinueve contenidos editoriales anteriores.

Para repetir la generación y el control dirigido:

```bash
python scripts/generar_datos.py
python scripts/controlar_lote_08_ingresos_tipos_cambio_acuerdos_beneficios.py
```

El resultado se registra en `controles/lote_08_ingresos_tipos_cambio_acuerdos_beneficios.json`. El control específico terminó con **20/20 pruebas superadas** y la integración general vigente con **19/19**. El paquete offline `js/data.js` quedó actualizado. A petición del encargo no se repitió la batería completa de navegador ya superada para el lector. El estado representa integración editorial y controles técnicos dirigidos, no validación jurídica independiente.

Límites: se conservan las excepciones heredadas de los Anexos 7A/7B y de `probar_offline.py`, y Procedimientos mantiene su pendiente respecto del Manual 2026.

## Lote 09 — Concesiones, Agricultura y Activos No Corrientes Mantenidos para la Venta y Operaciones Discontinuadas

Estado: `lote_09_concesiones_agricultura_activos_venta_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-29_pre_lote_09` —251 archivos y 87.351.885 bytes—; los hashes iniciales están en `controles/pre_lote_09_concesiones_agricultura_activos_venta_hashes.json`.

Qué se integró:

- **Concesiones** (`concesiones.json`): 86 unidades oficiales en páginas 85–90, ocho secciones guiadas y un caso hipotético. Desarrolla alcance y concepto del acuerdo de concesión, reconocimiento del activo concesionado, pasivo asociado y métodos de compensación, fase de construcción, fase de explotación, reclasificación y término de la concesión, otros ingresos, gastos, provisiones y partidas contingentes, e información a revelar con referencia a la NICSP 32. Cita sus 69 unidades sustantivas.
- **Agricultura** (`agricultura.json`): 69 unidades oficiales en páginas 100–104, ocho secciones guiadas y un caso hipotético. Desarrolla alcance y conceptos de la actividad agrícola, plantas productoras, exclusiones y reconocimiento, valorización al valor razonable menos costos de venta, determinación del valor razonable, ganancias y pérdidas, información a revelar y el tratamiento cuando el valor razonable no es fiable, con referencia a la NICSP 27. Cita sus 63 unidades sustantivas.
- **Activos No Corrientes Mantenidos para la Venta y Operaciones Discontinuadas** (`activos_no_corrientes_venta_operaciones_discontinuadas.json`): 73 unidades oficiales en páginas 173–178, ocho secciones guiadas y un caso hipotético. Desarrolla alcance, conceptos y exclusiones de medición, criterios de clasificación, valorización inicial y posterior, deterioro y ganancias posteriores, cambios en el plan de venta, operaciones discontinuadas, presentación separada e información adicional a revelar, con referencia a la NICSP 44. Cita sus 59 unidades sustantivas.
- **Trazabilidad y métricas:** 191 unidades sustantivas citadas en sus propias materias, 24 secciones y tres casos hipotéticos. Las relaciones externas quedan separadas como relaciones. El mapa deriva **26 materias detalladas** —tres pilotos y veintitrés explicaciones posteriores— y **18 acápites pendientes**. No se modificaron el esquema, el renderizador, las fuentes canónicas —3.005 unidades, 234 páginas, 186 referencias y 120 definiciones sin cambios— ni los veintitrés contenidos editoriales anteriores.

Para repetir la generación y el control dirigido:

```bash
python scripts/generar_datos.py
python scripts/controlar_lote_09_concesiones_agricultura_activos_venta.py
```

El resultado se registra en `controles/lote_09_concesiones_agricultura_activos_venta.json`. El control específico terminó con **18/18 pruebas superadas** y la integración general vigente con **19/19**. El paquete offline `js/data.js` quedó actualizado. A petición del encargo no se repitió la batería completa de navegador ya superada para el lector. El estado representa integración editorial y controles técnicos dirigidos, no validación jurídica independiente.

Límites: se conservan las excepciones heredadas de los Anexos 7A/7B y de `probar_offline.py`, y Procedimientos mantiene su pendiente respecto del Manual 2026.

## Lote 10 — Beneficios a los Empleados

Estado: `lote_10_beneficios_a_empleados_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-30_pre_10_beneficios_a_empleados`; los hashes iniciales están en `controles/pre_lote_10_beneficios_a_empleados_hashes.json`.

Qué se integró:

- **Beneficios a los Empleados** (`beneficios_a_los_empleados.json`): 128 unidades oficiales en páginas 114–122, diez secciones guiadas y cuatro casos hipotéticos. Desarrolla alcance y concepto —incluidas las fuentes formales, legales e implícitas de los beneficios—, la clasificación en corto plazo, post-empleo, otros largo plazo y término anticipado del vínculo laboral, la tabla comparativa entre planes de contribuciones definidas y planes de beneficios definidos, los cuatro pasos de medición actuarial con sus conceptos clave, la provisión por feriado legal del Código del Trabajo, la Provisión por Incentivo al Retiro, la información a revelar de los planes definidos y la referencia de desarrollo a partir de la NICSP 39. Cita las 128 unidades de la materia, una sola vez cada una.
- **Convención editorial aplicada:** sin menciones parentéticas de respaldo «(numeral x)» en la prosa, conforme al ajuste vigente; la trazabilidad se apoya en las fuentes estructuradas por sección y en la navegación oficial.
- **Trazabilidad y métricas:** el mapa deriva **27 materias detalladas** —tres pilotos y veinticuatro explicaciones posteriores— y **17 acápites pendientes**. No se modificaron el esquema, el renderizador, las fuentes canónicas —3.005 unidades, 234 páginas, 186 referencias y 120 definiciones sin cambios— ni los veintiséis contenidos editoriales anteriores.

Para repetir la generación y el control dirigido:

```bash
python scripts/generar_normativa_guiada.py
python scripts/generar_datos.py
python scripts/controlar_lote_10_beneficios_a_empleados.py
```

El resultado se registra en `controles/lote_10_beneficios_a_empleados.json` —**11/11 controles superados**— y la prueba de navegador específica en `controles/navegador_lote_10_beneficios_a_empleados.json` —**25/25 pruebas superadas** con 0 errores de consola y de red. A petición del usuario no se repitieron las suites de regresión ya superadas en lotes anteriores; el cambio es aditivo (una entrada en `EDITORIAL_FILES` y un archivo editorial nuevo). El paquete offline `js/data.js` quedó actualizado. El estado representa integración editorial y controles técnicos dirigidos, no validación jurídica independiente.

Límites: se conservan las excepciones heredadas de los Anexos 7A/7B y de `probar_offline.py`; la valorización de la Provisión por Incentivo al Retiro remite a la legislación vigente, que esta guía no desarrolla; y Procedimientos mantiene su pendiente respecto del Manual 2026.

## Lote 11 (primera materia) — Provisiones, Activos Contingentes y Pasivos Contingentes

Estado: `lote_11_provisiones_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-30_pre_11_provisiones`; los hashes iniciales están en `controles/pre_lote_11_provisiones_hashes.json`.

Qué se integró:

- **Provisiones, Activos Contingentes y Pasivos Contingentes** (`provisiones_activos_contingentes_pasivos_contingentes.json`): 108 unidades oficiales en páginas 106–113, diez secciones guiadas y cuatro casos hipotéticos. Desarrolla alcance y exclusiones, concepto de provisión y obligaciones legal e implícita, las tres condiciones de reconocimiento con el umbral del cincuenta por ciento, contratos onerosos, litigios, reestructuraciones y la provisión por desmantelamiento de bienes de uso, la mejor estimación con la tabla valor esperado frente a desenlace más probable, el descuento con tasa de endeudamiento del Fisco para plazos mayores a tres años, la reversión y el incremento por paso del tiempo, las revelaciones por clase —incluido el párrafo oficial «No se requiere información comparativa»—, el concepto y tratamiento de activos y pasivos contingentes con sus umbrales de revelación y la referencia de desarrollo a partir de la NICSP 19. Cita las 108 unidades de la materia, una sola vez cada una.
- **Convención editorial aplicada:** sin menciones parentéticas de respaldo «(numeral x)» en la prosa; la trazabilidad se apoya en las fuentes estructuradas por sección y en la navegación oficial.
- **Trazabilidad y métricas:** el mapa deriva **28 materias detalladas** —tres pilotos y veinticinco explicaciones posteriores— y **16 acápites pendientes**. No se modificaron el esquema, el renderizador, las fuentes canónicas —3.005 unidades, 234 páginas, 186 referencias y 120 definiciones sin cambios— ni los veintisiete contenidos editoriales anteriores.

Para repetir la generación y el control dirigido:

```bash
python scripts/generar_normativa_guiada.py
python scripts/generar_datos.py
python scripts/controlar_lote_11_provisiones.py
```

El resultado se registra en `controles/lote_11_provisiones.json` —**11/11 controles superados**— y la prueba de navegador específica en `controles/navegador_lote_11_provisiones.json` —**22/22 pruebas superadas** con 0 errores de consola y de red. A petición del usuario no se repitieron las suites de regresión ya superadas en lotes anteriores; el cambio es aditivo (una entrada en `EDITORIAL_FILES` y un archivo editorial nuevo). El paquete offline `js/data.js` quedó actualizado. El estado representa integración editorial y controles técnicos dirigidos, no validación jurídica independiente.

Límites: las mismas excepciones heredadas de los Anexos 7A/7B y de `probar_offline.py`; la estimación de valores de contingentes remite a los principios de medición de la propia norma de Provisiones, sin desarrollar herramientas actuariales externas; y Procedimientos mantiene su pendiente respecto del Manual 2026.

## Lote 12 — Arrendamientos

Estado: `lote_12_arrendamientos_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-30_pre_12_arrendamientos` —281 archivos y 89.879.799 bytes—; los hashes iniciales están en `controles/pre_lote_12_arrendamientos_hashes.json`.

Qué se integró:

- **Arrendamientos** (`arrendamientos.json`): 128 unidades oficiales en páginas 91–99, trece secciones guiadas y cuatro casos hipotéticos. Desarrolla conceptos y clasificación financiera u operativa, identificación y reconocimiento del activo por derecho de uso y del pasivo por arrendamiento, reglas del arrendador, exenciones y plazo, valorización inicial y posterior, venta con arrendamiento posterior e información a revelar. Distingue la exigencia de solicitar instrucciones a la Contraloría General para contabilizar la entrega de un activo en arrendamiento financiero, sin crear un asiento modelo.
- **Convención editorial aplicada:** sin menciones parentéticas de respaldo «(numeral x)» en la prosa; la trazabilidad se apoya en las fuentes estructuradas por sección y en la navegación oficial.
- **Trazabilidad y métricas:** el mapa deriva **29 materias detalladas** —tres pilotos y veintiséis explicaciones posteriores— y **15 acápites pendientes**. No se modificaron el esquema, el renderizador, las fuentes canónicas —3.005 unidades, 234 páginas, 186 referencias y 120 definiciones sin cambios— ni los veintiocho contenidos editoriales anteriores.

Para repetir la generación y el control dirigido:

```bash
python scripts/generar_normativa_guiada.py
python scripts/generar_datos.py
python scripts/controlar_lote_12_arrendamientos.py
```

El resultado se registra en `controles/lote_12_arrendamientos.json` —**12/12 controles superados**—. A petición del usuario no se repitieron las suites de regresión ya superadas en lotes anteriores; el cambio es aditivo (una entrada en `EDITORIAL_FILES` y un archivo editorial nuevo). El paquete offline `js/data.js` quedó actualizado. El estado representa integración editorial y controles técnicos dirigidos, no validación jurídica independiente.

Límites: se conservan las excepciones heredadas de los Anexos 7A/7B y de `probar_offline.py`; la contabilización de arrendamientos financieros requiere instrucciones de la Contraloría General, que esta guía no anticipa; y Procedimientos mantiene su pendiente respecto del Manual 2026.

## Cierre del capítulo II — Deterioro de Activos Generadores y No Generadores de Efectivo y leyenda unificada

Estado: `cierre_capitulo_ii_deterioro_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-30_pre_deterioro` —286 archivos y 90.192.572 bytes—; los hashes iniciales están en `controles/pre_deterioro_hashes.json`.

Qué se integró:

- **Deterioro de Activos Generadores y No Generadores de Efectivo** (`deterioro_activos_generadores_no_generadores.json`): 123 unidades oficiales en páginas 144–151, diez secciones guiadas y un caso hipotético. Desarrolla alcance, concepto y exclusiones, activos generadores y no generadores, fuentes de información sobre indicios, reconocimiento y monto recuperable, valor en uso de activos no generadores con sus tres enfoques, unidades generadoras de efectivo, valor en uso de activos generadores y distribución de la pérdida, reversión y compensaciones, particularidades de los intangibles e información a revelar, con referencia a las NICSP 21 y 26. Cita sus 103 unidades sustantivas.
- **Leyenda de estado unificada:** el distintivo «Piloto detallado» se reemplazó por «Explicación detallada» en el módulo de normativa (`js/modules/normativa.js`); los tres contenidos piloto conservan su trazabilidad interna, pero la interfaz ya no los diferencia de las demás explicaciones detalladas.
- **Trazabilidad y métricas:** el mapa deriva **30 materias detalladas** —tres pilotos y veintisiete explicaciones posteriores— y **14 acápites pendientes**, quedando el **capítulo II completo**. No se modificaron el esquema, las fuentes canónicas —3.005 unidades, 234 páginas, 186 referencias y 120 definiciones sin cambios— ni los veintinueve contenidos editoriales anteriores.

Para repetir la generación y el control dirigido:

```bash
python scripts/generar_datos.py
python scripts/controlar_cierre_capitulo_ii_deterioro.py
```

El resultado se registra en `controles/cierre_capitulo_ii_deterioro.json` —**15/15 controles superados**— y la integración general vigente terminó con **19/19**. El paquete offline `js/data.js` quedó actualizado. A petición del encargo no se repitió la batería completa de navegador ya superada para el lector. El estado representa integración editorial y controles técnicos dirigidos, no validación jurídica independiente.

Límites: se conservan las excepciones heredadas de los Anexos 7A/7B y de `probar_offline.py`, y Procedimientos mantiene su pendiente respecto del Manual 2026.

## Lote 13 — Capítulo III: Estados Financieros, Situación Financiera, Resultados, Situación Presupuestaria y Flujos de Efectivo

Estado: `lote_13_capitulo_iii_estados_financieros_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-30_pre_lote_13_capitulo_iii_estados` —290 archivos y 90.536.942 bytes—; los hashes iniciales están en `controles/pre_lote_13_capitulo_iii_estados_hashes.json`.

Qué se integró:

- **Estados Financieros** (`estados_financieros.json`): 22 unidades oficiales en páginas 181–182, dos secciones guiadas y un caso hipotético. Desarrolla concepto y objetivo, responsabilidad de su preparación, modalidades y presentación anual comparativa en pesos, y los seis componentes que los integran. Cita sus 17 unidades sustantivas.
- **Estado de Situación Financiera** (`estado_situacion_financiera.json`): 20 unidades oficiales en la página 183, tres secciones guiadas y un caso hipotético. Desarrolla objeto y elementos constitutivos, clasificación del Activo y del Pasivo en corriente y no corriente, y la definición de Patrimonio. Cita sus 12 unidades sustantivas.
- **Estado de Resultados** (`estado_resultados.json`): una unidad oficial en la página 184 y una sección guiada. Desarrolla su objeto de mostrar el desempeño de la gestión mediante las variaciones indirectas del patrimonio, esto es, los ingresos y gastos patrimoniales habituales. Cita su unidad sustantiva.
- **Estado de Situación Presupuestaria** (`estado_situacion_presupuestaria.json`): 15 unidades oficiales en páginas 185–186, tres secciones guiadas y un caso hipotético. Desarrolla objeto y componentes de ingresos y gastos presupuestarios, la integración contable presupuestaria con Deudores y Acreedores Presupuestarios, el nivel agregado de subtítulos y el reconocimiento en instancias de devengado y efectivo. Cita sus 12 unidades sustantivas.
- **Estado de Flujos de Efectivo** (`estado_flujos_efectivo.json`): 48 unidades oficiales en páginas 187–189, cinco secciones guiadas y un caso hipotético. Desarrolla concepto y método directo, y la clasificación de los flujos en actividades de operación, inversión y financiación, el tratamiento de flujos en moneda extranjera y los ajustes de presentación. Cita sus 40 unidades sustantivas.
- **Trazabilidad y métricas:** 82 unidades sustantivas citadas en sus propias materias, 14 secciones y cuatro casos hipotéticos. Las relaciones externas quedan separadas como relaciones. El mapa deriva **35 materias detalladas** —tres pilotos y treinta y dos explicaciones posteriores— y **9 acápites pendientes**. No se modificaron el esquema, el renderizador, las fuentes canónicas —3.005 unidades, 234 páginas, 186 referencias y 120 definiciones sin cambios— ni los treinta contenidos editoriales anteriores.

Para repetir la generación y el control dirigido:

```bash
python scripts/generar_datos.py
python scripts/controlar_lote_13_capitulo_iii_estados.py
```

El resultado se registra en `controles/lote_13_capitulo_iii_estados_financieros.json` —**22/22 controles superados**— y la integración general vigente terminó con **19/19**. El paquete offline `js/data.js` quedó actualizado. A petición del encargo no se repitió la batería completa de navegador ya superada para el lector. El estado representa integración editorial y controles técnicos dirigidos, no validación jurídica independiente.

Límites: se conservan las excepciones heredadas de los Anexos 7A/7B y de `probar_offline.py`, y Procedimientos mantiene su pendiente respecto del Manual 2026.

## Lote 14 — Capítulo III: Cambios en el Patrimonio Neto, Notas, Segmentos, Hechos Posteriores, Consolidados y Separados

Estado: `lote_14_capitulo_iii_estados_2_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-30_pre_lote_14_capitulo_iii_estados_2` —298 archivos y 90.886.447 bytes—; los hashes iniciales están en `controles/pre_lote_14_capitulo_iii_estados_2_hashes.json`.

Qué se integró:

- **Estado de Cambios en el Patrimonio Neto** (`estado_cambios_patrimonio_neto.json`): 11 unidades oficiales en la página 190 y dos secciones guiadas. Desarrolla el objeto del estado y las variaciones directas al patrimonio que no pasan por el Estado de Resultados —ajustes por cambios en políticas contables, por corrección de errores y otras—, y la información a revelar: partidas reconocidas directamente en patrimonio, resultado del período, efectos de cambios normativos y corrección de errores, y saldos y movimientos de resultados acumulados. Cita sus 9 unidades sustantivas.
- **Notas a los Estados Financieros** (`notas_estados_financieros.json`): 15 unidades oficiales en páginas 191–192 y dos secciones guiadas. Desarrolla la función de las notas como parte integrante de los estados, su presentación sistemática vinculada a cada estado, el principio de revelar solo lo aplicable con justificación de lo omitido, y el contenido que antecede a las demás revelaciones: bases de medición, disposiciones transitorias de la Contraloría General y demás políticas contables relevantes. Cita sus 12 unidades sustantivas.
- **Información Financiera por Segmentos** (`informacion_financiera_segmentos.json`): 37 unidades oficiales en páginas 193–195, cinco secciones guiadas y un caso hipotético. Desarrolla el concepto de segmento y su determinación según el tipo de entidad —Gestión Municipal y Servicios Traspasados en municipalidades, cada actividad en corporaciones y fundaciones—, las definiciones y reglas de atribución de activos, pasivos, ingresos y gastos, las políticas contables y la reexpresión de comparativos, y el detalle de revelaciones por segmento con conciliación. Cita sus 32 unidades sustantivas.
- **Hechos Ocurridos después de la Fecha de Presentación** (`hechos_posteriores_presentacion.json`): 31 unidades oficiales en páginas 196–197, tres secciones guiadas y un caso hipotético. Desarrolla la ventana entre fecha de presentación y autorización de emisión, los hechos que implican ajuste —resolución de litigios, deterioro existente, costos determinados posteriormente, reparto de ingresos, incentivos con obligación implícita y fraudes o errores—, los que no lo implican y las revelaciones de fechas, actualización de notas y eventos no ajustables. Cita sus 24 unidades sustantivas.
- **Estados Financieros Consolidados** (`estados_financieros_consolidados.json`): 52 unidades oficiales en páginas 198–201, siete secciones guiadas y un caso hipotético. Desarrolla el modelo de control basado en poder, beneficios variables y su vinculación, los límites del poder —regulación y dependencia de financiamiento—, los procedimientos de consolidación con combinación y eliminación de partidas internas, el tratamiento de participaciones no controladoras y las consecuencias de la pérdida de control. Cita sus 41 unidades sustantivas.
- **Estados Financieros Separados** (`estados_financieros_separados.json`): 21 unidades oficiales en páginas 202–203 y cuatro secciones guiadas. Desarrolla su diferencia con los estados individuales, la autorización requerida para aplicarlos en reemplazo de la consolidación, la contabilización de inversiones por el método de la participación, el reconocimiento de dividendos y la información a revelar, incluida la lista de inversiones significativas con nombre, jurisdicción y proporción de participación. Cita sus 15 unidades sustantivas.
- **Trazabilidad y métricas:** 133 unidades sustantivas citadas en sus propias materias, 23 secciones y tres casos hipotéticos. Las relaciones externas quedan separadas como relaciones. El mapa deriva **41 materias detalladas** —tres pilotos y treinta y ocho explicaciones posteriores— y **3 acápites pendientes**. No se modificaron el esquema, el renderizador, las fuentes canónicas —3.005 unidades, 234 páginas, 186 referencias y 120 definiciones sin cambios— ni los treinta y cinco contenidos editoriales anteriores.

Para repetir la generación y el control dirigido:

```bash
python scripts/generar_datos.py
python scripts/controlar_lote_14_capitulo_iii_estados_2.py
```

El resultado se registra en `controles/lote_14_capitulo_iii_estados_2.json` —**24/24 controles superados**— y la integración general vigente terminó con **19/19**. El paquete offline `js/data.js` quedó actualizado. A petición del encargo no se repitió la batería completa de navegador ya superada para el lector. El estado representa integración editorial y controles técnicos dirigidos, no validación jurídica independiente.

Límites: se conservan las excepciones heredadas de los Anexos 7A/7B y de `probar_offline.py`, y Procedimientos mantiene su pendiente respecto del Manual 2026.

## Lote 15 — Combinación de Entidades

- **Respaldo previo:** `trabajo_reconstruccion/_historico/aplicacion_local_2026-11-30_pre_12_combinacion` con hashes en `aplicacion_local/controles/pre_lote_12_combinacion_hashes.json`.
- **Contenido editorial:** explicación detallada de Combinación de Entidades —114 unidades, páginas 204 a 210 del PDF oficial— en siete secciones: alcance y concepto (con tabla de indicadores de fusión y ejemplo de clasificación), contabilización de las fusiones (con ejemplo de unión de intereses), presentación de estados financieros, contabilización de las adquisiciones (con alerta de plusvalía condicionada a efectivo y ejemplo de adquisición por etapas), información a revelar en fusiones, información a revelar en adquisiciones y referencia a la NICSP 40 como contexto. Cuatro casos hipotéticos y cinco relaciones a otras materias. Sin citas directas entre paréntesis en la prosa; la trazabilidad se conserva en `unidades_fuente`.
- **Trazabilidad y métricas:** el mapa deriva **42 materias detalladas** —tres pilotos y treinta y nueve explicaciones posteriores— y **2 acápites pendientes** (Reglas de Operatoria Contable y Glosario Normativo), quedando el **capítulo III completo**. No se modificaron el esquema, el renderizador, las fuentes canónicas —3.005 unidades, 234 páginas, 186 referencias y 120 definiciones sin cambios— ni los cuarenta y un contenidos editoriales anteriores.

```
python scripts/controlar_lote_12_combinacion.py
node scripts/probar_lote_12_combinacion.js   # con servidor.mjs en 127.0.0.1:7319
```

El resultado se registra en `controles/lote_12_combinacion.json` —**11/11 controles superados**— y la prueba de navegador específica en `controles/navegador_lote_12_combinacion.json` —**21/21 pruebas superadas** con 0 errores de consola y de red—. A petición del usuario no se repitieron las suites de regresión ya superadas en lotes anteriores; el cambio es aditivo (una entrada en `EDITORIAL_FILES` y un archivo editorial nuevo). El paquete offline `js/data.js` quedó actualizado. El estado representa integración editorial y controles técnicos dirigidos, no validación jurídica independiente.

Límites: se conservan las excepciones heredadas de los Anexos 7A/7B y de `probar_offline.py`; la remisión a la NICSP 40 es solo contexto, sin desarrollar esa norma externa; y Procedimientos mantiene su pendiente respecto del Manual 2026.

## Lote 16 — Capítulo IV: Reglas de Operatoria Contable y ajustes del lector oficial

Estado: `lote_16_capitulo_iv_operatoria_operativo`. El respaldo previo se conserva en `../trabajo_reconstruccion/_historico/aplicacion_local_2026-11-30_pre_lote_16_capitulo_iv_operatoria` —320 archivos y 92.306.087 bytes—; los hashes iniciales están en `controles/pre_lote_16_capitulo_iv_operatoria_hashes.json`.

Qué se integró:

- **Reglas de Operatoria Contable** (`reglas_operatoria_contable.json`): 42 unidades oficiales en páginas 213–216, seis secciones guiadas y un caso hipotético. Desarrolla el alcance del capítulo y la integración contable presupuestaria —derecho u obligación al devengar, con devengo previo a percepción o pago—, la clasificación de movimientos financieros presupuestarios, no presupuestarios y económicos, los ajustes a saldos iniciales por corrección de errores y cambios de políticas, el registro de responsabilidades o derechos eventuales y las contabilizaciones con signo negativo, el cierre y apertura del período con las cuentas puente 12192, 22192, Resultado del Ejercicio y Resultados Acumulados, la ejecución del presupuesto en moneda extranjera con ajuste de diferencias de cambio, y los traspasos entre unidades operativas con Remesas, Intermediación de Fondos y la cuenta 11903 del pago centralizado. Cita sus 23 unidades sustantivas.
- **Botón ocre de lectura oficial segmentada:** el selector de entrada a la lectura oficial segmentada —en la cabecera de cada materia y en el panel de materias pendientes— pasó a un formato mayor y de color ocre (`#cc7722`) con estado de hover, mediante las clases `ng-official-quick` y `ng-official-entry` en `css/style.css`.
- **Términos del glosario en negrita:** en la lectura oficial segmentada del Glosario Normativo, al expandir una letra cada definición muestra el término definido en negrita, marcado con `strong.ng-glossary-term` a partir del rótulo visible de la unidad canónica.
- **Trazabilidad y métricas:** 23 unidades sustantivas citadas en su propia materia, 6 secciones y un caso hipotético. El mapa deriva **43 materias detalladas** y **1 acápite pendiente**: Glosario Normativo, que queda deliberadamente con lectura oficial segmentada sin explicación detallada, por decisión del encargo. No se modificaron el esquema, las fuentes canónicas —3.005 unidades, 234 páginas, 186 referencias y 120 definiciones sin cambios— ni los cuarenta y dos contenidos editoriales anteriores.

Para repetir la generación y el control dirigido:

```bash
python scripts/generar_datos.py
python scripts/controlar_lote_16_capitulo_iv_operatoria.py
```

El resultado se registra en `controles/lote_16_capitulo_iv_operatoria.json` —**16/16 controles superados**— y la integración general vigente terminó con **19/19**. El paquete offline `js/data.js` quedó actualizado. A petición del encargo no se repitió la batería completa de navegador ya superada para el lector. El estado representa integración editorial y controles técnicos dirigidos, no validación jurídica independiente.

Límites: se conservan las excepciones heredadas de los Anexos 7A/7B y de `probar_offline.py`; el Glosario Normativo permanece sin explicación detallada por decisión del encargo; y Procedimientos mantiene su pendiente respecto del Manual 2026.

## Alcance y limitaciones

- La lectura oficial cubre todo el documento; la explicación detallada cubre los tres acápites piloto, Marco Conceptual y la totalidad de los capítulos II, III y IV: todas las materias de Estados Financieros y su información, Combinación de Entidades y Reglas de Operatoria Contable. Queda pendiente de explicación detallada solo 1 acápite: Glosario Normativo, que conserva lectura oficial segmentada por decisión del encargo.
- Procedimientos **no fue actualizado** con el Manual de Procedimientos Contables 2026. Ese Manual no fue abierto ni utilizado.
- Las definiciones auxiliares antiguas no fueron reconciliadas con los planes actualizados; su procedencia permanece separada y trazable.
- No se agregaron calculadora, reforma guiada, instructivos ni módulos nuevos.
- No se realizó publicación, despliegue productivo, validación jurídica, validación por la CGR ni revalidación independiente adicional.
- Los controles ejecutados verifican integración, trazabilidad editorial y funciones técnicas; no constituyen otra auditoría documental.
