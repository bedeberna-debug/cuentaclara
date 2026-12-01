window.Normativa = {
  prepared: false,
  unitsById: new Map(),
  topicById: new Map(),
  refsByOrigin: new Map(),
  refsByDestination: new Map(),

  prepare() {
    if (this.prepared) return;
    this.unitsById = new Map((DATA.normativa.unidades || []).map(unit => [unit.id, unit]));
    this.guided = DATA.normativa_guiada || { mapa: { temas: [], grupos: [] }, materias: {}, busqueda_editorial: [] };
    this.topics = this.guided.mapa.temas || [];
    this.topicById = new Map(this.topics.map(topic => [topic.tema_id, topic]));
    this.refsByOrigin = new Map();
    this.refsByDestination = new Map();
    (DATA.normativa.referencias_internas || []).forEach(ref => {
      if (!this.refsByOrigin.has(ref.unidad_origen_id)) this.refsByOrigin.set(ref.unidad_origen_id, []);
      this.refsByOrigin.get(ref.unidad_origen_id).push(ref);
      if (ref.unidad_destino_id) {
        if (!this.refsByDestination.has(ref.unidad_destino_id)) this.refsByDestination.set(ref.unidad_destino_id, []);
        this.refsByDestination.get(ref.unidad_destino_id).push(ref);
      }
    });
    this.prepared = true;
  },

  el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  },

  link(text, href, className = '') {
    const anchor = this.el('a', className, text);
    anchor.href = href;
    return anchor;
  },

  topicRoute(topicId) {
    return `#/normativa/materia/${encodeURIComponent(topicId)}`;
  },

  sectionRoute(topicId, sectionId) {
    return `#/normativa/materia/${encodeURIComponent(topicId)}/seccion/${encodeURIComponent(sectionId)}`;
  },

  unitRoute(topicId, unitId) {
    return `#/normativa/materia/${encodeURIComponent(topicId)}/oficial/${encodeURIComponent(unitId)}`;
  },

  normalize(value) {
    return String(value || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/\s+/g, ' ').trim();
  },

  pagesLabel(pages) {
    if (!pages || !pages.length) return 'Sin página PDF asociada';
    return pages.length === 1 ? `Página PDF ${pages[0]}` : `Páginas PDF ${pages.join(', ')}`;
  },

  unitLabel(unit) {
    if (!unit) return 'Unidad no disponible';
    const label = String(unit.rotulo_visible || unit.id).replace(/\s+/g, ' ').trim();
    return label.length > 72 ? `${label.slice(0, 69)}…` : label;
  },

  statusBadge(topic) {
    const detailed = ['piloto_detallado', 'explicacion_detallada'].includes(topic.estado_explicacion);
    const label = detailed ? 'Explicación detallada' : 'Explicación pendiente';
    return this.el('span', `ng-status ${detailed ? 'ng-status-detailed' : 'ng-status-pending'}`, label);
  },

  contentKindBadge(kind) {
    const labels = { oficial: 'Texto oficial', explicacion: 'Explicación pedagógica', ejemplo: 'Ejemplo pedagógico', glosario: 'Glosario normativo' };
    return this.el('span', `ng-kind ng-kind-${kind}`, labels[kind] || kind);
  },

  iconSvg(name) {
    const paths = {
      ficha: '<path d="M6 2h9l5 5v15a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V3a1 1 0 0 1 1-1z"/><path d="M14 2v6h6"/><path d="M9 12.5h7M9 16.5h5"/>',
      expand: '<path d="M6 8l6 6 6-6"/><path d="M6 14l6 6 6-6"/>',
      letters: '<path d="M4 6h9M4 12h9M4 18h9"/><path d="M17 9l4 4-4 4"/>',
      close: '<path d="M6 6l12 12M18 6L6 18"/>'
    };
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('focusable', 'false');
    svg.classList.add('ng-icon', `ng-icon-${name}`);
    svg.innerHTML = paths[name] || '';
    return svg;
  },

  setBreadcrumb(items = []) {
    const breadcrumb = document.getElementById('breadcrumb');
    breadcrumb.innerHTML = '';
    const home = this.link('Inicio', '#/home');
    breadcrumb.appendChild(home);
    const entries = [{ label: 'Normativa', href: '#/normativa' }, ...items];
    entries.forEach((item, index) => {
      breadcrumb.appendChild(this.el('span', 'breadcrumb-sep', '›'));
      const isLast = index === entries.length - 1;
      breadcrumb.appendChild(isLast || !item.href ? this.el('span', '', item.label) : this.link(item.label, item.href));
    });
  },

  topActions() {
    const actions = this.el('div', 'ng-top-actions');
    const search = this.link('Buscar en Normativa', '#/normativa/buscar', 'btn btn-sm btn-secondary');
    actions.appendChild(search);
    const downloads = this.el('div');
    downloads.dataset.descargas = 'normativa';
    actions.appendChild(downloads);
    return actions;
  },

  topicHeader(topic, subtitle, quickNode = null) {
    const header = this.el('header', 'ng-topic-header');
    const back = this.link('← Portada de Normativa', '#/normativa', 'ng-back-link');
    header.appendChild(back);
    const row = this.el('div', 'ng-heading-row');
    const heading = this.el('div', 'ng-heading-copy');
    const eyebrow = this.el('div', 'ng-eyebrow', topic.capitulo);
    const title = this.el('h1', '', topic.titulo_oficial);
    title.id = 'normativa-title';
    title.tabIndex = -1;
    heading.append(eyebrow, title);
    if (subtitle) heading.appendChild(this.el('p', 'ng-lead', subtitle));
    const meta = this.el('div', 'ng-meta-row');
    if (topic.tema_id !== 'glosario-normativo') meta.appendChild(this.statusBadge(topic));
    meta.appendChild(this.el('span', 'ng-meta', `${formatNumber(topic.unidades_oficiales.length)} unidades · ${this.pagesLabel(topic.paginas_pdf)}`));
    heading.appendChild(meta);
    const side = this.el('div', 'ng-heading-side');
    if (quickNode) side.appendChild(quickNode);
    side.appendChild(this.topActions());
    row.append(heading, side);
    header.appendChild(row);
    return header;
  },

  render(container, params = '', queryString = '') {
    this.prepare();
    container.innerHTML = '';
    if (!this.topics.length) {
      container.appendChild(this.el('div', 'card', 'No se pudo cargar el mapa de Normativa guiada.'));
      return;
    }
    const parts = params ? params.split('/').filter(Boolean) : [];
    if (parts[0] === 'buscar') {
      this.renderSearch(container, new URLSearchParams(queryString || ''));
      return;
    }
    if (parts[0] === 'materia' && parts[1]) {
      const topicId = decodeURIComponent(parts[1]);
      const topic = this.topicById.get(topicId);
      if (!topic) {
        this.renderNotFound(container, 'La materia solicitada no existe.');
        return;
      }
      if (topic.tipo_materia === 'documento') {
        if (parts[2] === 'oficial' && parts[3]) {
          // Lectura oficial de páginas preliminares: texto oficial sin presentación de materia.
          this.renderOfficial(container, topic, decodeURIComponent(parts.slice(3).join('/')), { preliminar: true });
        } else if (typeof navigateTo === 'function') {
          // Raíz estructural de orientación: se vuelve al mapa sin presentar una materia ficticia.
          navigateTo('normativa');
        } else {
          this.renderHome(container);
        }
        return;
      }
      if (topic.tipo_materia === 'capitulo') {
        // Capítulo estructural: se muestra su índice de materias, nunca como materia de una unidad.
        this.renderGroupIndex(container, topic, parts[2] || null, parts[3] ? decodeURIComponent(parts.slice(3).join('/')) : null);
        return;
      }
      if (parts[2] === 'oficial' && parts[3]) {
        this.renderOfficial(container, topic, decodeURIComponent(parts.slice(3).join('/')));
      } else if (parts[2] === 'seccion' && parts[3]) {
        this.renderTopic(container, topic, decodeURIComponent(parts[3]));
      } else {
        this.renderTopic(container, topic, null);
      }
      return;
    }
    this.renderHome(container);
  },

  renderNotFound(container, message) {
    this.setBreadcrumb();
    const card = this.el('div', 'card ng-empty');
    card.appendChild(this.el('h1', '', 'Destino no disponible'));
    card.appendChild(this.el('p', '', message));
    card.appendChild(this.link('Volver a Normativa', '#/normativa', 'btn btn-primary'));
    container.appendChild(card);
  },

  buildSearchForm(values = {}) {
    const form = this.el('form', 'ng-search-form');
    form.setAttribute('role', 'search');
    form.setAttribute('aria-label', 'Buscar en Normativa');
    const queryField = this.el('div', 'ng-search-query');
    const queryLabel = this.el('label', '', 'Buscar en texto oficial, explicaciones, ejemplos y glosario');
    queryLabel.htmlFor = 'ng-query';
    const input = this.el('input');
    input.id = 'ng-query';
    input.name = 'q';
    input.type = 'search';
    input.value = values.q || '';
    input.placeholder = 'Ej.: nueva información, reexpresión, valor residual…';
    input.autocomplete = 'off';
    input.required = true;
    input.minLength = 2;
    queryField.append(queryLabel, input);

    const topicField = this.el('div', 'ng-filter-field');
    const topicLabel = this.el('label', '', 'Materia');
    topicLabel.htmlFor = 'ng-topic-filter';
    const topicSelect = this.el('select');
    topicSelect.id = 'ng-topic-filter';
    topicSelect.name = 'materia';
    topicSelect.appendChild(new Option('Todas las materias', ''));
    this.topics.forEach(topic => topicSelect.appendChild(new Option(topic.titulo_oficial, topic.tema_id, false, values.materia === topic.tema_id)));
    topicField.append(topicLabel, topicSelect);

    const typeField = this.el('div', 'ng-filter-field');
    const typeLabel = this.el('label', '', 'Tipo de contenido');
    typeLabel.htmlFor = 'ng-type-filter';
    const typeSelect = this.el('select');
    typeSelect.id = 'ng-type-filter';
    typeSelect.name = 'tipo';
    [['', 'Todos los tipos'], ['oficial', 'Texto oficial'], ['explicacion', 'Explicación'], ['ejemplo', 'Ejemplo'], ['glosario', 'Glosario']].forEach(([value, label]) => {
      typeSelect.appendChild(new Option(label, value, false, values.tipo === value));
    });
    typeField.append(typeLabel, typeSelect);
    const submit = this.el('button', 'btn btn-primary ng-search-submit', 'Buscar');
    submit.type = 'submit';
    form.append(queryField, topicField, typeField, submit);
    form.addEventListener('submit', event => {
      event.preventDefault();
      const params = new URLSearchParams();
      const q = input.value.trim();
      if (q.length < 2) {
        input.setCustomValidity('Ingrese al menos dos caracteres.');
        input.reportValidity();
        return;
      }
      input.setCustomValidity('');
      params.set('q', q);
      if (topicSelect.value) params.set('materia', topicSelect.value);
      if (typeSelect.value) params.set('tipo', typeSelect.value);
      navigateTo(`normativa/buscar?${params.toString()}`);
    });
    input.addEventListener('input', () => input.setCustomValidity(''));
    return form;
  },

  renderHome(container) {
    this.setBreadcrumb();
    const hero = this.el('section', 'ng-hero');
    const heroCopy = this.el('div', 'ng-hero-copy');
    heroCopy.appendChild(this.el('div', 'ng-eyebrow', 'Resolución N° 1, de 2026 · Contraloría General de la República'));
    const title = this.el('h1', '', 'Normativa guiada y explicativa');
    title.id = 'normativa-title';
    heroCopy.appendChild(title);
    heroCopy.appendChild(this.el('p', 'ng-hero-lead', 'Sistema de Contabilidad General de la Nación, Edición 2026. Comprenda una sección, revise su base oficial exacta y continúe por sus referencias sin perder el contexto.'));
    const validity = this.el('p', 'ng-validity');
    validity.appendChild(this.el('strong', '', 'Aplicación obligatoria desde el 1 de enero de 2027.'));
    heroCopy.appendChild(validity);
    const actions = this.el('div', 'ng-hero-actions');
    const pdf = this.link('Abrir PDF oficial', 'data_sources/NICSP%202026.pdf', 'btn btn-primary');
    pdf.target = '_blank';
    pdf.rel = 'noopener';
    actions.appendChild(pdf);
    const downloads = this.el('div');
    downloads.dataset.descargas = 'normativa';
    actions.appendChild(downloads);
    heroCopy.appendChild(actions);
    hero.appendChild(heroCopy);
    const coverage = this.el('dl', 'ng-coverage');
    const counts = this.guided.mapa.cobertura || {};
    const detailedCount = counts.materias_detalladas ?? this.topics.filter(topic => ['piloto_detallado', 'explicacion_detallada'].includes(topic.estado_explicacion) && topic.tipo_materia === 'acapite').length;
    [[formatNumber(counts.unidades || 0), 'unidades oficiales disponibles'], [formatNumber(detailedCount), 'materias con explicación detallada'], [formatNumber(counts.acapites_explicacion_pendiente || 0), 'acápites con explicación pendiente']].forEach(([number, label]) => {
      const item = this.el('div', 'ng-coverage-item');
      item.appendChild(this.el('dt', '', label));
      item.appendChild(this.el('dd', '', number));
      coverage.appendChild(item);
    });
    hero.appendChild(coverage);
    container.appendChild(hero);

    const searchSection = this.el('section', 'card ng-home-search');
    searchSection.appendChild(this.el('h2', '', 'Encontrar una materia, regla o explicación'));
    searchSection.appendChild(this.buildSearchForm());
    container.appendChild(searchSection);

    const legendWrap = this.el('details', 'ng-legend-wrap');
    if (!window.matchMedia('(max-width: 768px)').matches) legendWrap.open = true;
    legendWrap.appendChild(this.el('summary', 'ng-legend-summary', 'Leyenda de contenidos'));
    const legend = this.el('div', 'ng-legend');
    [['oficial', 'Texto oficial', 'Transcripción literal de la base canónica, con unidad y página.'], ['explicacion', 'Explicación pedagógica', 'Contenido elaborado para esta aplicación y vinculado a sus fuentes.'], ['ejemplo', 'Ejemplo pedagógico', 'Situación hipotética que ilustra una regla; no es un caso real ni una instrucción de la CGR.']].forEach(([kind, heading, text]) => {
      const item = this.el('article', `ng-legend-item ng-legend-${kind}`);
      item.appendChild(this.contentKindBadge(kind));
      item.appendChild(this.el('h2', '', heading));
      item.appendChild(this.el('p', '', text));
      legend.appendChild(item);
    });
    legendWrap.appendChild(legend);
    container.appendChild(legendWrap);
    const precedence = this.el('p', 'ng-precedence', 'Este módulo es una herramienta de estudio y consulta, no una certificación jurídica. Ante cualquier diferencia, prevalece el documento oficial.');
    container.appendChild(precedence);

    const mapHeader = this.el('div', 'ng-section-heading');
    mapHeader.appendChild(this.el('h2', '', 'Mapa de materias'));
    mapHeader.appendChild(this.el('p', '', 'La clasificación oficial se mantiene. La lectura oficial jerárquica cubre todo el documento y las materias con explicación detallada se identifican en sus tarjetas.'));
    container.appendChild(mapHeader);
    const groups = this.el('div', 'ng-groups');
    (this.guided.mapa.grupos || []).forEach(group => {
      const principal = this.topicById.get(group.tema_principal_id);
      // Orientación y documento es un contenedor del documento preliminar: no se presenta como materia del mapa.
      if (principal && principal.tipo_materia === 'documento') return;
      const section = this.el('details', 'ng-group');
      section.id = `grupo-${group.grupo_id}`;
      if (!window.matchMedia('(max-width: 768px)').matches) section.open = true;
      const heading = this.el('summary', 'ng-group-heading');
      const copy = this.el('div');
      copy.appendChild(this.el('h3', '', group.titulo));
      copy.appendChild(this.el('p', '', group.descripcion));
      heading.appendChild(copy);
      section.appendChild(heading);
      const list = this.el('div', 'ng-topic-list');
      group.temas.filter(topicId => topicId !== group.tema_principal_id).forEach(topicId => {
        const topic = this.topicById.get(topicId);
        const anchor = this.link('', this.topicRoute(topicId), 'ng-topic-link');
        const copy = this.el('span', 'ng-topic-link-copy');
        copy.appendChild(this.el('strong', '', topic.titulo_oficial));
        copy.appendChild(this.el('small', '', `${formatNumber(topic.unidades_oficiales.length)} unidades · ${this.pagesLabel(topic.paginas_pdf)}`));
        anchor.append(copy, this.statusBadge(topic));
        list.appendChild(anchor);
      });
      if (list.children.length) section.appendChild(list);
      groups.appendChild(section);
    });
    container.appendChild(groups);
    renderDownloadMenu(container, 'normativa');
  },

  renderTopic(container, topic, sectionId) {
    const content = this.guided.materias[topic.tema_id];
    const activeSection = content && content.secciones.length
      ? (sectionId || content.secciones[0].seccion_id)
      : null;
    if (content && !content.secciones.some(section => section.seccion_id === activeSection)) {
      this.renderNotFound(container, 'La sección solicitada no existe en esta materia.');
      return;
    }
    this.setBreadcrumb([{ label: topic.titulo_oficial, href: this.topicRoute(topic.tema_id) }]);
    const firstUnit = topic.unidades_oficiales[0];
    const quickOfficial = this.link('Lectura oficial segmentada', this.unitRoute(topic.tema_id, firstUnit), 'btn btn-secondary ng-official-quick');
    const isGlossary = topic.tema_id === 'glosario-normativo';
    const subtitle = isGlossary
      ? 'Índice de definiciones oficiales con conexión directa a la lectura oficial segmentada de cada término.'
      : topic.resumen_orientacion;
    container.appendChild(this.topicHeader(topic, subtitle, quickOfficial));
    const layout = this.el('div', 'ng-topic-layout');
    const aside = this.el('aside', 'ng-local-index');
    aside.setAttribute('aria-label', 'Índice local de la materia');
    aside.appendChild(this.el('h2', '', 'En esta materia'));
    const main = this.el('div', 'ng-topic-main');
    if (content) {
      const nav = this.el('nav', 'ng-section-nav');
      nav.setAttribute('aria-label', 'Secciones explicativas');
      const activateSection = (sectionId, push = true) => {
        const section = content.secciones.find(item => item.seccion_id === sectionId);
        if (!section) return;
        main.innerHTML = '';
        main.appendChild(this.renderSection(topic, section));
        nav.querySelectorAll('a').forEach(anchor => {
          const isActive = anchor.dataset.sectionId === sectionId;
          anchor.classList.toggle('active', isActive);
          if (isActive) anchor.setAttribute('aria-current', 'location');
          else anchor.removeAttribute('aria-current');
        });
        if (push) history.pushState(null, '', this.sectionRoute(topic.tema_id, sectionId));
      };
      content.secciones.forEach((section) => {
        const anchor = this.link(section.titulo, this.sectionRoute(topic.tema_id, section.seccion_id), section.seccion_id === activeSection ? 'active' : '');
        if (section.seccion_id === activeSection) anchor.setAttribute('aria-current', 'location');
        anchor.dataset.sectionId = section.seccion_id;
        anchor.addEventListener('click', (event) => {
          event.preventDefault();
          activateSection(section.seccion_id);
        });
        nav.appendChild(anchor);
      });
      aside.appendChild(nav);
    } else {
      const noteText = topic.tema_id === 'glosario-normativo'
        ? 'Índice directo de definiciones oficiales. Abra una entrada para consultar su texto literal, página y referencias.'
        : 'No hay secciones explicativas en esta materia. Puede consultar cada unidad oficial.';
      aside.appendChild(this.el('p', 'ng-index-note', noteText));
    }
    layout.appendChild(aside);
    if (content) {
      const section = content.secciones.find(item => item.seccion_id === activeSection);
      if (!section) {
        this.renderNotFound(container, 'La sección solicitada no existe en esta materia.');
        return;
      }
      main.appendChild(this.renderSection(topic, section));
    } else {
      main.appendChild(this.renderPendingTopic(topic));
    }
    layout.appendChild(main);
    container.appendChild(layout);
    container.appendChild(this.topicPreviousNext(topic));
    renderDownloadMenu(container, 'normativa');
  },

  renderPendingTopic(topic) {
    const wrap = this.el('div');
    if (topic.tema_id === 'glosario-normativo') {
      // El glosario es un listado de definiciones oficiales: no requiere pestana explicativa.
      wrap.appendChild(this.glossaryIndex(topic));
      return wrap;
    }
    if (topic.tema_id === 'orientacion-documento') {
      const intro = this.el('section', 'card ng-orientation');
      intro.appendChild(this.contentKindBadge('oficial'));
      intro.appendChild(this.el('h2', '', 'Documento y modo de uso'));
      intro.appendChild(this.el('p', '', 'La aplicación contiene el Sistema de Contabilidad General de la Nación, Resolución N° 1, de 2026, CGR. Su aplicación obligatoria comienza el 1 de enero de 2027. La fuente oficial se presenta literalmente; las explicaciones y ejemplos siempre se rotulan por separado.'));
      const temporalidad = DATA.normativa.temporalidad;
      if (temporalidad && temporalidad.unidad_origen_id) {
        intro.appendChild(this.link('Revisar la unidad oficial de vigencia', this.unitRoute('orientacion-documento', temporalidad.unidad_origen_id), 'ng-text-link'));
      }
      wrap.appendChild(intro);
    }
    const pending = this.el('section', 'ng-pending-panel');
    pending.appendChild(this.statusBadge(topic));
    pending.appendChild(this.el('h2', '', 'Lectura oficial disponible; explicación pendiente'));
    pending.appendChild(this.el('p', '', topic.resumen_orientacion));
    pending.appendChild(this.link('Abrir la primera unidad oficial', this.unitRoute(topic.tema_id, topic.unidades_oficiales[0]), 'btn btn-primary ng-official-entry'));
    wrap.appendChild(pending);

    const children = this.topics.filter(item => item.capitulo_raiz_id === topic.tema_id);
    if (children.length) {
      const childSection = this.el('section', 'ng-child-topics');
      childSection.appendChild(this.el('h2', '', 'Materias de este capítulo'));
      const list = this.el('div', 'ng-topic-list');
      children.forEach(child => {
        const anchor = this.link('', this.topicRoute(child.tema_id), 'ng-topic-link');
        const copy = this.el('span', 'ng-topic-link-copy');
        copy.appendChild(this.el('strong', '', child.titulo_oficial));
        copy.appendChild(this.el('small', '', `${formatNumber(child.unidades_oficiales.length)} unidades · ${this.pagesLabel(child.paginas_pdf)}`));
        anchor.append(copy, this.statusBadge(child));
        list.appendChild(anchor);
      });
      childSection.appendChild(list);
      wrap.appendChild(childSection);
    }
    return wrap;
  },

  renderGroupIndex(container, topic, subkind = null, subId = null) {
    // Índice de un capítulo estructural: encabezado de navegación, no una materia con contenido propio.
    this.setBreadcrumb([{ label: topic.titulo_oficial }]);
    const header = this.el('header', 'ng-topic-header');
    header.appendChild(this.link('← Portada de Normativa', '#/normativa', 'ng-back-link'));
    const row = this.el('div', 'ng-heading-row');
    const copy = this.el('div', 'ng-heading-copy');
    copy.appendChild(this.el('div', 'ng-eyebrow', 'Capítulo estructural · agrupación de materias'));
    const title = this.el('h1', '', topic.titulo_oficial);
    title.id = 'normativa-title';
    copy.appendChild(title);
    copy.appendChild(this.el('p', 'ng-lead', 'Este capítulo organiza materias oficiales; no es una materia con contenido propio. Seleccione una materia hija para ver su explicación o su lectura oficial segmentada.'));
    if (subkind === 'oficial' && subId) {
      const unit = this.unitsById.get(subId);
      copy.appendChild(this.el('p', 'ng-index-note', `La ruta solicitada corresponde al encabezado estructural${unit ? ` (${this.unitLabel(unit)})` : ''}; se muestra el índice de materias del capítulo.`));
    } else if (subkind === 'seccion') {
      copy.appendChild(this.el('p', 'ng-index-note', 'La ruta solicitada corresponde a una sección estructural; se muestra el índice de materias del capítulo.'));
    }
    row.append(copy, this.topActions());
    header.appendChild(row);
    container.appendChild(header);

    const children = this.topics.filter(item => item.capitulo_raiz_id === topic.tema_id && item.tipo_materia === 'acapite');
    const section = this.el('section', 'card ng-group-index');
    section.appendChild(this.el('h2', '', `Materias de ${topic.capitulo || topic.titulo_oficial}`));
    section.appendChild(this.el('p', 'ng-index-note', `${formatNumber(children.length)} materias oficiales. Cada una conserva su explicación, su lectura oficial segmentada y sus referencias.`));
    const list = this.el('div', 'ng-topic-list');
    children.forEach(child => {
      const anchor = this.link('', this.topicRoute(child.tema_id), 'ng-topic-link');
      const card = this.el('span', 'ng-topic-link-copy');
      card.appendChild(this.el('strong', '', child.titulo_oficial));
      card.appendChild(this.el('small', '', `${formatNumber(child.unidades_oficiales.length)} unidades · ${this.pagesLabel(child.paginas_pdf)}`));
      anchor.append(card, this.statusBadge(child));
      list.appendChild(anchor);
    });
    section.appendChild(list);
    container.appendChild(section);
    container.appendChild(this.topicPreviousNext(topic));
    renderDownloadMenu(container, 'normativa');
  },

  glossaryIndex(topic) {
    const section = this.el('section', 'ng-glossary-index');
    section.appendChild(this.el('h2', '', 'Índice de definiciones'));
    section.appendChild(this.el('p', '', '120 definiciones oficiales. Abra una entrada para consultar su texto literal, página y referencias.'));
    const list = this.el('div', 'ng-glossary-list');
    topic.unidades_oficiales.map(id => this.unitsById.get(id)).filter(unit => unit && unit.tipo === 'definicion_glosario').forEach(unit => {
      const anchor = this.link('', this.unitRoute(topic.tema_id, unit.id), 'ng-glossary-link');
      anchor.appendChild(this.el('strong', '', this.unitLabel(unit)));
      anchor.appendChild(this.el('small', '', this.pagesLabel(unit.paginas_pdf)));
      list.appendChild(anchor);
    });
    section.appendChild(list);
    return section;
  },

  renderSection(topic, section) {
    const article = this.el('article', 'ng-section');
    article.id = section.seccion_id;
    const header = this.el('header', 'ng-section-header');
    header.appendChild(this.contentKindBadge('explicacion'));
    header.appendChild(this.el('h2', '', section.titulo));
    header.appendChild(this.el('p', 'ng-question', section.objetivo));
    article.appendChild(header);
    const blocks = this.el('div', 'ng-blocks');
    section.bloques.forEach(block => blocks.appendChild(this.renderBlock(topic, block)));
    article.appendChild(blocks);
    article.appendChild(this.officialSources(topic, section.unidades_fuente, 'Base oficial de la sección'));
    if (section.relaciones && section.relaciones.length) {
      const relations = this.el('section', 'ng-relations');
      relations.appendChild(this.el('h3', '', 'Relación con otras materias'));
      section.relaciones.forEach(relation => {
        const targetTopic = this.topicById.get(relation.tema_id);
        const anchor = this.link(relation.texto, this.unitRoute(relation.tema_id, relation.unidad_id), 'ng-text-link');
        if (targetTopic) anchor.title = targetTopic.titulo_oficial;
        relations.appendChild(anchor);
      });
      article.appendChild(relations);
    }
    return article;
  },

  renderBlock(topic, block) {
    if (block.tipo === 'parrafo') return this.el('p', 'ng-paragraph', block.texto);
    if (block.tipo === 'lista' || block.tipo === 'pasos') {
      const wrap = this.el('section', 'ng-structured-block');
      if (block.titulo) wrap.appendChild(this.el('h3', '', block.titulo));
      const list = this.el(block.tipo === 'pasos' ? 'ol' : 'ul');
      (block.items || []).forEach(item => list.appendChild(this.el('li', '', item)));
      wrap.appendChild(list);
      return wrap;
    }
    if (block.tipo === 'tabla') {
      const wrap = this.el('div', 'ng-table-wrap');
      wrap.tabIndex = 0;
      wrap.setAttribute('role', 'region');
      wrap.setAttribute('aria-label', block.titulo || 'Tabla de explicación pedagógica');
      const table = this.el('table', 'ng-table');
      const thead = this.el('thead');
      const headRow = this.el('tr');
      (block.columnas || []).forEach(column => {
        const th = this.el('th', '', column);
        th.scope = 'col';
        headRow.appendChild(th);
      });
      thead.appendChild(headRow);
      table.appendChild(thead);
      const tbody = this.el('tbody');
      (block.filas || []).forEach(row => {
        const tr = this.el('tr');
        row.forEach((cell, index) => {
          const node = this.el(index === 0 ? 'th' : 'td', '', cell);
          if (index === 0) node.scope = 'row';
          tr.appendChild(node);
        });
        tbody.appendChild(tr);
      });
      table.appendChild(tbody);
      wrap.appendChild(table);
      return wrap;
    }
    if (block.tipo === 'alerta') {
      const alert = this.el('aside', 'ng-alert');
      alert.appendChild(this.el('span', 'ng-alert-label', 'Punto de atención · explicación pedagógica'));
      alert.appendChild(this.el('h3', '', block.titulo));
      alert.appendChild(this.el('p', '', block.texto));
      return alert;
    }
    if (block.tipo === 'ejemplo') {
      const example = this.el('section', 'ng-example');
      example.appendChild(this.contentKindBadge('ejemplo'));
      example.appendChild(this.el('h3', '', block.titulo));
      const hypothetical = this.el('strong', 'ng-hypothetical', 'Caso hipotético e ilustrativo');
      example.appendChild(hypothetical);
      const headings = [['Supuestos', block.supuestos], ['Desarrollo', block.desarrollo]];
      headings.forEach(([heading, items]) => {
        example.appendChild(this.el('h4', '', heading));
        const list = this.el('ul');
        (items || []).forEach(item => list.appendChild(this.el('li', '', item)));
        example.appendChild(list);
      });
      example.appendChild(this.el('p', 'ng-example-result', block.resultado));
      example.appendChild(this.officialSources(topic, block.unidades_fuente, 'Regla oficial que ilustra'));
      return example;
    }
    return this.el('p', '', '');
  },

  officialSources(topic, unitIds, heading) {
    const box = this.el('section', 'ng-official-sources');
    const details = this.el('details', 'ng-sources-details');
    const summary = this.el('summary', 'ng-sources-summary');
    summary.appendChild(this.contentKindBadge('oficial'));
    summary.appendChild(this.el('h3', '', heading));
    summary.appendChild(this.el('span', 'ng-sources-count', `${unitIds.length} ${unitIds.length === 1 ? 'conexión' : 'conexiones'}`));
    summary.setAttribute('aria-label', `${heading}: desplegar conexiones al texto oficial`);
    details.appendChild(summary);
    const list = this.el('div', 'ng-source-links');
    unitIds.forEach(unitId => {
      const unit = this.unitsById.get(unitId);
      if (!unit) return;
      const sourceTopic = this.guided.mapa.unidad_a_tema[unitId] || topic.tema_id;
      const anchor = this.link(`${this.unitLabel(unit)} · ${this.pagesLabel(unit.paginas_pdf)}`, this.unitRoute(sourceTopic, unitId), 'ng-source-link');
      anchor.title = unitId;
      anchor.dataset.unitId = unitId;
      list.appendChild(anchor);
    });
    details.appendChild(list);
    box.appendChild(details);
    return box;
  },

  topicPreviousNext(topic) {
    const nav = this.el('nav', 'ng-prev-next');
    nav.setAttribute('aria-label', 'Materias anterior y siguiente');
    if (topic.anterior_id) {
      const previous = this.topicById.get(topic.anterior_id);
      nav.appendChild(this.link(`← ${previous.titulo_oficial}`, this.topicRoute(previous.tema_id), 'ng-previous'));
    } else nav.appendChild(this.el('span'));
    if (topic.siguiente_id) {
      const next = this.topicById.get(topic.siguiente_id);
      nav.appendChild(this.link(`${next.titulo_oficial} →`, this.topicRoute(next.tema_id), 'ng-next'));
    }
    return nav;
  },

  hierarchy(unit) {
    const names = [];
    let parentId = unit.padre_id;
    const visited = new Set();
    while (parentId && !visited.has(parentId)) {
      visited.add(parentId);
      const parent = this.unitsById.get(parentId);
      if (!parent) break;
      names.unshift(this.unitLabel(parent));
      parentId = parent.padre_id;
    }
    return names.join(' › ') || 'Documento preliminar';
  },

  officialUnitName(unit, includeArticle = false) {
    const label = this.unitLabel(unit);
    if (!includeArticle) return label;
    const prefixes = { numeral: 'del numeral', letra: 'de la letra', seccion: 'de la sección', acapite: 'del acápite', capitulo: 'del capítulo', romano: 'del inciso romano' };
    return `${prefixes[unit.tipo] || 'de la unidad'} ${label}`;
  },

  renderOfficial(container, topic, unitId, options = {}) {
    const targetUnit = this.unitsById.get(unitId);
    if (!targetUnit || !topic.unidades_oficiales.includes(unitId)) {
      this.renderNotFound(container, 'La unidad oficial no existe o no pertenece a esta materia.');
      return;
    }
    this.setBreadcrumb([
      { label: topic.titulo_oficial, href: this.topicRoute(topic.tema_id) },
      { label: 'Texto oficial', href: this.unitRoute(topic.tema_id, unitId) },
      { label: this.unitLabel(targetUnit) }
    ]);
    if (options.preliminar) {
      const header = this.el('header', 'ng-topic-header');
      header.appendChild(this.link('← Portada de Normativa', '#/normativa', 'ng-back-link'));
      const row = this.el('div', 'ng-heading-row');
      const copy = this.el('div', 'ng-heading-copy');
      copy.appendChild(this.el('div', 'ng-eyebrow', 'Documento preliminar · lectura oficial'));
      const title = this.el('h1', '', topic.titulo_oficial);
      title.id = 'normativa-title';
      copy.appendChild(title);
      copy.appendChild(this.el('p', 'ng-lead', 'Texto oficial literal de las páginas preliminares del documento: presentación, resolución, vigencia e índice general.'));
      row.append(copy, this.topActions());
      header.appendChild(row);
      container.appendChild(header);
    } else {
      container.appendChild(this.topicHeader(topic, 'Lectura oficial jerárquica: expanda una sección para leer sus numerales y despliegue sus letras cuando corresponda.'));
    }
    const layout = this.el('div', 'ng-official-layout');
    const aside = this.el('aside', 'ng-local-index');
    aside.setAttribute('aria-label', 'Navegación de la lectura oficial');
    aside.appendChild(this.link(options.preliminar ? '← Volver al mapa de materias' : '← Volver a la materia', options.preliminar ? '#/normativa' : this.topicRoute(topic.tema_id), 'ng-index-official'));
    const position = topic.unidades_oficiales.indexOf(unitId);
    aside.appendChild(this.el('p', 'ng-unit-position', `Destino ${position + 1} de ${topic.unidades_oficiales.length} unidades de esta materia`));
    aside.appendChild(this.el('p', 'ng-index-note', 'Las secciones se cargan al abrirlas. La ficha auxiliar conserva metadatos, referencias y acceso al PDF.'));
    layout.appendChild(aside);

    const workspace = this.el('div', 'ng-reader-workspace');
    const reader = this.el('div', 'ng-official-reader');
    reader.setAttribute('aria-label', `Texto oficial jerárquico de ${topic.titulo_oficial}`);
    const readerHeader = this.el('div', 'ng-reader-header');
    const readerHeading = this.el('div');
    readerHeading.appendChild(this.contentKindBadge('oficial'));
    readerHeading.appendChild(this.el('h2', '', 'Texto oficial transcrito'));
    readerHeading.appendChild(this.el('p', '', `${formatNumber(topic.unidades_oficiales.length)} unidades · ${this.pagesLabel(topic.paginas_pdf)}`));
    const collapseAll = this.el('button', 'btn btn-sm btn-secondary', 'Contraer todo');
    collapseAll.type = 'button';
    collapseAll.dataset.action = 'collapse-all';
    readerHeader.append(readerHeading, collapseAll);
    reader.appendChild(readerHeader);
    const legend = this.el('div', 'ng-reader-legend');
    legend.setAttribute('aria-label', 'Leyenda de controles del lector');
    legend.appendChild(this.el('span', 'ng-legend-title', 'Controles'));
    [['ficha', 'Ficha y fuente de la unidad'], ['expand', 'Expandir la sección completa'], ['letters', 'Expandir letras o contenido']].forEach(([icon, text]) => {
      const item = this.el('span', 'ng-reader-legend-item');
      item.appendChild(this.iconSvg(icon));
      item.appendChild(this.el('span', '', text));
      legend.appendChild(item);
    });
    reader.appendChild(legend);
    workspace.appendChild(reader);
    const panelHost = this.el('div', 'ng-unit-panel-host');
    workspace.appendChild(panelHost);
    layout.appendChild(workspace);
    container.appendChild(layout);
    container.appendChild(this.topicPreviousNext(topic));

    const topicUnits = topic.unidades_oficiales.map(id => this.unitsById.get(id)).filter(Boolean);
    const topicSet = new Set(topic.unidades_oficiales);
    const children = new Map(topic.unidades_oficiales.map(id => [id, []]));
    topicUnits.forEach(unit => {
      if (unit.padre_id && topicSet.has(unit.padre_id)) children.get(unit.padre_id).push(unit);
    });
    children.forEach(values => values.sort((a, b) => a.orden_lectura - b.orden_lectura));
    const roots = topicUnits.filter(unit => !unit.padre_id || !topicSet.has(unit.padre_id));
    const contextRoot = roots.length === 1 && ['acapite', 'capitulo'].includes(roots[0].tipo) && children.get(roots[0].id).length ? roots[0] : null;
    const topUnits = contextRoot ? children.get(contextRoot.id) : roots;
    const records = new Map();
    const openStates = new Map();
    let activePanel = null;
    let activeRecord = null;
    const modeQuery = window.matchMedia('(max-width: 1100px)');
    const placePanel = () => {
      if (!activePanel || !activeRecord) return;
      if (modeQuery.matches) activeRecord.node.insertAdjacentElement('afterend', activePanel);
      else panelHost.appendChild(activePanel);
    };
    const onModeChange = () => placePanel();
    modeQuery.addEventListener('change', onModeChange);
    if (this._readerCleanup) this._readerCleanup();
    this._readerCleanup = () => {
      modeQuery.removeEventListener('change', onModeChange);
      if (this._readerCleanup) this._readerCleanup = null;
    };

    const domId = unit => `ng-official-unit-${topic.unidades_oficiales.indexOf(unit.id) + 1}`;
    const descendantsLabel = unit => {
      const direct = children.get(unit.id) || [];
      if (!direct.length || direct.some(child => child.tipo !== 'numeral')) return '';
      return `Numerales ${this.unitLabel(direct[0])}–${this.unitLabel(direct[direct.length - 1])}`;
    };
    const childToggleLabel = (unit, open) => {
      const letters = (children.get(unit.id) || []).every(child => child.tipo === 'letra');
      const noun = letters ? 'letras' : 'contenido';
      return `${open ? 'Contraer' : 'Expandir'} ${noun}`;
    };

    const updateRecord = record => {
      const open = Boolean(openStates.get(record.unit.id));
      if (record.content) record.content.hidden = !open;
      if (record.toggle) {
        record.toggle.setAttribute('aria-expanded', String(open));
        record.toggle.setAttribute('aria-label', `${open ? 'Contraer' : 'Expandir'} sección ${this.unitLabel(record.unit)}`);
      }
      if (record.childToggle) {
        record.childToggle.setAttribute('aria-expanded', String(open));
        const label = childToggleLabel(record.unit, open);
        const textSpan = record.childToggle.querySelector('.ng-action-text');
        if (textSpan) textSpan.textContent = label;
        record.childToggle.setAttribute('aria-label', `${label} ${this.officialUnitName(record.unit, true)}`);
        record.childToggle.title = label;
      }
      record.node.classList.toggle('ng-reader-open', open);
    };

    const mountChildren = record => {
      if (!record.content || record.mounted) return;
      record.mounted = true;
      (children.get(record.unit.id) || []).forEach(child => {
        const childRecord = this.buildOfficialRecord(child, false, domId, children, records, openStates, updateRecord, mountChildrenRef, openPanelRef);
        record.content.appendChild(childRecord.node);
      });
    };
    const mountChildrenRef = mountChildren;

    const setOpen = (record, open, complete = false) => {
      if (!record.content) return;
      if (open) mountChildren(record);
      openStates.set(record.unit.id, open);
      updateRecord(record);
      if (complete || !open) {
        (children.get(record.unit.id) || []).forEach(child => {
          const childRecord = records.get(child.id);
          if (childRecord) setOpen(childRecord, open, complete);
        });
      }
    };

    const openPanel = (record, opener) => {
      if (activePanel) activePanel.remove();
      activeRecord = record;
      const panel = this.el('aside', 'ng-unit-panel');
      panel.dataset.unitPanel = record.unit.id;
      panel.setAttribute('aria-label', `Ficha y fuente ${this.officialUnitName(record.unit, true)}`);
      const panelHeader = this.el('div', 'ng-unit-panel-header');
      panelHeader.appendChild(this.el('h2', '', 'Ficha y fuente'));
      const close = this.el('button', 'ng-panel-close');
      close.type = 'button';
      close.setAttribute('aria-label', 'Cerrar ficha');
      close.title = 'Cerrar ficha';
      close.appendChild(this.iconSvg('close'));
      panelHeader.appendChild(close);
      panel.appendChild(panelHeader);
      panel.appendChild(this.contentKindBadge(record.unit.tipo === 'definicion_glosario' ? 'glosario' : 'oficial'));
      panel.appendChild(this.el('h3', '', this.unitLabel(record.unit)));
      const metadata = this.el('dl', 'ng-unit-metadata');
      [['Identificador', record.unit.id], ['Ubicación jerárquica', this.hierarchy(record.unit)], ['Páginas PDF', (record.unit.paginas_pdf || []).join(', ')], ['Tipo de unidad', record.unit.tipo]].forEach(([term, value]) => {
        const row = this.el('div');
        row.appendChild(this.el('dt', '', term));
        const description = this.el('dd', '', value);
        if (term === 'Identificador') description.className = 'ng-unit-id';
        row.appendChild(description);
        metadata.appendChild(row);
      });
      panel.appendChild(metadata);
      const pdfActions = this.el('div', 'ng-pdf-actions');
      (record.unit.paginas_pdf || []).forEach(page => {
        const anchor = this.link(`Abrir PDF oficial en página ${page}`, `data_sources/NICSP%202026.pdf#page=${page}`, 'btn btn-sm btn-secondary');
        anchor.target = '_blank';
        anchor.rel = 'noopener';
        anchor.dataset.pdfPage = String(page);
        pdfActions.appendChild(anchor);
      });
      panel.appendChild(pdfActions);
      panel.appendChild(this.link('Enlace profundo a esta unidad', this.unitRoute(topic.tema_id, record.unit.id), 'ng-text-link ng-unit-deep-link'));
      panel.appendChild(this.referencesBlock(topic, record.unit));
      close.addEventListener('click', () => {
        panel.remove();
        if (activePanel === panel) {
          activePanel = null;
          activeRecord = null;
        }
        opener.focus({ preventScroll: true });
      });
      activePanel = panel;
      placePanel();
      close.focus({ preventScroll: true });
    };
    const openPanelRef = openPanel;

    const makeRecord = (unit, top, contextOnly = false) => this.buildOfficialRecord(unit, top, domId, children, records, openStates, updateRecord, mountChildrenRef, openPanelRef, contextOnly);
    if (contextRoot) {
      const contextRecord = makeRecord(contextRoot, false, true);
      contextRecord.node.classList.add('ng-reader-context');
      reader.appendChild(contextRecord.node);
    }
    topUnits.forEach(unit => reader.appendChild(makeRecord(unit, true).node));

    collapseAll.addEventListener('click', () => {
      records.forEach(record => {
        if (openStates.get(record.unit.id)) setOpen(record, false);
      });
      collapseAll.focus();
    });

    const revealTarget = () => {
      const chain = [];
      let current = targetUnit;
      const visited = new Set();
      while (current && !visited.has(current.id)) {
        visited.add(current.id);
        chain.unshift(current.id);
        current = current.padre_id && topicSet.has(current.padre_id) ? this.unitsById.get(current.padre_id) : null;
      }
      chain.forEach(id => {
        const record = records.get(id);
        if (record && record.content) setOpen(record, true);
      });
      const targetRecord = records.get(targetUnit.id);
      if (!targetRecord) return;
      requestAnimationFrame(() => {
        targetRecord.node.classList.add('ng-deep-target');
        targetRecord.node.tabIndex = -1;
        // Desplazar SOLO el contenedor interno (.content-scroll); scrollIntoView
        // tambien desplaza la ventana y en moviles oculta la barra superior.
        const scroller = targetRecord.node.closest('.content-scroll') || document.getElementById('main-content');
        if (scroller) {
          const nodeRect = targetRecord.node.getBoundingClientRect();
          const scrollerRect = scroller.getBoundingClientRect();
          scroller.scrollTop += (nodeRect.top - scrollerRect.top) - (scroller.clientHeight / 2) + (nodeRect.height / 2);
        }
        targetRecord.node.focus({ preventScroll: true });
        window.setTimeout(() => targetRecord.node.classList.remove('ng-deep-target'), 2400);
      });
    };
    revealTarget();
    renderDownloadMenu(container, 'normativa');
  },

  buildOfficialRecord(unit, top, domId, children, records, openStates, updateRecord, mountChildren, openPanel, contextOnly = false) {
    const childUnits = children.get(unit.id) || [];
    const node = this.el('article', top ? 'ng-reader-section' : 'ng-reader-unit');
    node.id = domId(unit);
    node.dataset.unitId = unit.id;
    node.dataset.unitType = unit.tipo;
    const record = { unit, node, top, mounted: false, content: null, toggle: null, childToggle: null };
    records.set(unit.id, record);
    openStates.set(unit.id, false);

    if (top) {
      const header = this.el('header', 'ng-reader-section-header');
      const heading = this.el('h2', 'ng-reader-section-title');
      if (childUnits.length) {
        const toggle = this.el('button', 'ng-reader-section-toggle');
        toggle.type = 'button';
        toggle.dataset.action = 'toggle-section';
        toggle.appendChild(this.el('span', 'ng-toggle-box'));
        toggle.appendChild(this.el('span', 'ng-toggle-text', unit.texto_extraido));
        toggle.setAttribute('aria-expanded', 'false');
        toggle.setAttribute('aria-label', `Expandir sección ${this.unitLabel(unit)}`);
        heading.appendChild(toggle);
        record.toggle = toggle;
      } else heading.textContent = unit.texto_extraido;
      header.appendChild(heading);
      const actions = this.el('div', 'ng-reader-actions ng-reader-rail');
      if (childUnits.length) {
        const full = this.el('button', 'ng-reader-action ng-action-expand');
        full.type = 'button';
        full.dataset.action = 'expand-complete';
        full.setAttribute('aria-label', `Expandir sección completa ${this.officialUnitName(unit, true)}`);
        full.title = 'Expandir sección completa';
        full.appendChild(this.iconSvg('expand'));
        full.addEventListener('click', () => {
          const open = true;
          const mountDeep = recordToOpen => {
            mountChildren(recordToOpen);
            openStates.set(recordToOpen.unit.id, open);
            updateRecord(recordToOpen);
            (children.get(recordToOpen.unit.id) || []).forEach(child => mountDeep(records.get(child.id)));
          };
          mountDeep(record);
        });
        actions.appendChild(full);
      }
      const ficha = this.el('button', 'ng-reader-action ng-action-ficha');
      ficha.type = 'button';
      ficha.dataset.action = 'open-ficha';
      ficha.setAttribute('aria-label', `Ficha y fuente ${this.officialUnitName(unit, true)}`);
      ficha.title = 'Ficha y fuente';
      ficha.appendChild(this.iconSvg('ficha'));
      ficha.addEventListener('click', () => openPanel(record, ficha));
      actions.appendChild(ficha);
      header.appendChild(actions);
      node.appendChild(header);
      const meta = this.el('div', 'ng-reader-meta');
      const range = (children.get(unit.id) || []).length && (children.get(unit.id) || []).every(child => child.tipo === 'numeral')
        ? `Numerales ${this.unitLabel(childUnits[0])}–${this.unitLabel(childUnits[childUnits.length - 1])} · ` : '';
      meta.appendChild(this.el('span', '', `${range}${this.pagesLabel(unit.paginas_pdf)}`));
      node.appendChild(meta);
    } else {
      const row = this.el('div', 'ng-reader-unit-row');
      const text = this.el('div', 'ng-official-text');
      if (unit.tipo === 'definicion_glosario' && unit.rotulo_visible && (unit.texto_extraido || '').startsWith(unit.rotulo_visible)) {
        text.appendChild(this.el('strong', 'ng-glossary-term', unit.rotulo_visible));
        text.appendChild(document.createTextNode(unit.texto_extraido.slice(unit.rotulo_visible.length)));
      } else {
        text.textContent = unit.texto_extraido;
      }
      text.setAttribute('aria-label', `Texto oficial literal ${this.officialUnitName(unit, true)}`);
      row.appendChild(text);
      const actions = this.el('div', 'ng-reader-actions ng-reader-rail');
      if (childUnits.length && !contextOnly) {
        const lettersOnly = childUnits.every(child => child.tipo === 'letra');
        const initialChildLabel = lettersOnly ? 'Expandir letras' : 'Expandir contenido';
        const childToggle = this.el('button', `ng-reader-action ${lettersOnly ? 'ng-action-letters' : 'ng-action-content'}`);
        childToggle.type = 'button';
        childToggle.dataset.action = 'toggle-children';
        childToggle.setAttribute('aria-expanded', 'false');
        childToggle.setAttribute('aria-label', `${initialChildLabel} ${this.officialUnitName(unit, true)}`);
        childToggle.title = initialChildLabel;
        childToggle.appendChild(this.iconSvg('letters'));
        childToggle.appendChild(this.el('span', 'ng-action-text', initialChildLabel));
        childToggle.addEventListener('click', () => {
          mountChildren(record);
          const open = !openStates.get(unit.id);
          openStates.set(unit.id, open);
          if (!open) {
            const closeDeep = current => {
              openStates.set(current.unit.id, false);
              updateRecord(current);
              (children.get(current.unit.id) || []).forEach(child => {
                const childRecord = records.get(child.id);
                if (childRecord) closeDeep(childRecord);
              });
            };
            closeDeep(record);
          } else updateRecord(record);
        });
        actions.appendChild(childToggle);
        record.childToggle = childToggle;
      }
      const ficha = this.el('button', 'ng-reader-action ng-action-ficha');
      ficha.type = 'button';
      ficha.dataset.action = 'open-ficha';
      ficha.setAttribute('aria-label', `Ficha y fuente ${this.officialUnitName(unit, true)}`);
      ficha.title = 'Ficha y fuente';
      ficha.appendChild(this.iconSvg('ficha'));
      ficha.addEventListener('click', () => openPanel(record, ficha));
      actions.appendChild(ficha);
      row.appendChild(actions);
      node.appendChild(row);
    }

    if (childUnits.length && !contextOnly) {
      const content = this.el('div', top ? 'ng-reader-section-content' : 'ng-reader-children');
      content.id = `${domId(unit)}-content`;
      content.hidden = true;
      node.appendChild(content);
      record.content = content;
      if (record.toggle) record.toggle.setAttribute('aria-controls', content.id);
      if (record.childToggle) record.childToggle.setAttribute('aria-controls', content.id);
      if (record.toggle) record.toggle.addEventListener('click', () => {
        mountChildren(record);
        const open = !openStates.get(unit.id);
        openStates.set(unit.id, open);
        updateRecord(record);
        if (!open) {
          const closeDeep = current => {
            openStates.set(current.unit.id, false);
            updateRecord(current);
            (children.get(current.unit.id) || []).forEach(child => {
              const childRecord = records.get(child.id);
              if (childRecord) closeDeep(childRecord);
            });
          };
          closeDeep(record);
        }
      });
    }
    return record;
  },

  referencesBlock(topic, unit) {
    const wrap = this.el('section', 'ng-references');
    wrap.appendChild(this.el('h3', '', 'Referencias asociadas'));
    const outgoing = this.refsByOrigin.get(unit.id) || [];
    const incoming = this.refsByDestination.get(unit.id) || [];
    if (!outgoing.length && !incoming.length) {
      wrap.appendChild(this.el('p', 'text-muted', 'Esta unidad no tiene referencias registradas en la base canónica.'));
      return wrap;
    }
    const addGroup = (heading, refs, outgoingDirection) => {
      if (!refs.length) return;
      wrap.appendChild(this.el('h4', '', heading));
      const list = this.el('ul', 'ng-reference-list');
      refs.forEach(ref => {
        const item = this.el('li', 'ng-reference-item');
        const internal = ref.ambito === 'interno' && ref.estado_resolucion === 'resuelta' && ref.unidad_destino_id;
        const targetId = outgoingDirection ? ref.unidad_destino_id : ref.unidad_origen_id;
        const targetUnit = this.unitsById.get(targetId);
        const targetTopic = this.guided.mapa.unidad_a_tema[targetId];
        const label = `${ref.id} · ${ref.texto_mencion || ref.tipo_mencion} · ${this.pagesLabel([ref.pagina_pdf])}`;
        if (internal && targetUnit && targetTopic) {
          const anchor = this.link(label, this.unitRoute(targetTopic, targetId), 'ng-reference-link');
          anchor.dataset.referenceId = ref.id;
          item.appendChild(anchor);
          item.appendChild(this.el('small', '', `Destino: ${this.unitLabel(targetUnit)} · ${this.topicById.get(targetTopic).titulo_oficial}`));
        } else {
          item.appendChild(this.el('span', 'ng-reference-external', `${label} · Referencia externa identificada; sin enlace interno`));
        }
        list.appendChild(item);
      });
      wrap.appendChild(list);
    };
    addGroup('Desde esta unidad', outgoing, true);
    addGroup('Hacia esta unidad', incoming, false);
    return wrap;
  },

  renderSearch(container, urlParams) {
    const values = {
      q: urlParams.get('q') || '',
      materia: urlParams.get('materia') || '',
      tipo: urlParams.get('tipo') || ''
    };
    this.setBreadcrumb([{ label: 'Búsqueda' }]);
    const header = this.el('header', 'ng-topic-header');
    header.appendChild(this.link('← Portada de Normativa', '#/normativa', 'ng-back-link'));
    const row = this.el('div', 'ng-heading-row');
    const copy = this.el('div', 'ng-heading-copy');
    copy.appendChild(this.el('div', 'ng-eyebrow', 'Búsqueda transversal'));
    const title = this.el('h1', '', 'Resultados de Normativa');
    title.id = 'normativa-title';
    copy.appendChild(title);
    copy.appendChild(this.el('p', 'ng-lead', 'Cada resultado abre la sección o unidad exacta, no solamente el inicio del capítulo.'));
    row.append(copy, this.topActions());
    header.appendChild(row);
    container.appendChild(header);
    const searchCard = this.el('section', 'card ng-search-results-form');
    searchCard.appendChild(this.buildSearchForm(values));
    container.appendChild(searchCard);
    renderDownloadMenu(container, 'normativa');
    const resultsRegion = this.el('section', 'ng-search-results');
    resultsRegion.setAttribute('aria-live', 'polite');
    container.appendChild(resultsRegion);
    const query = this.normalize(values.q);
    if (query.length < 2) {
      resultsRegion.appendChild(this.el('p', 'ng-empty', 'Ingrese al menos dos caracteres para buscar.'));
      return;
    }
    const hits = [];
    (DATA.normativa_search || []).forEach(item => {
      const kind = item.tipo === 'definicion_glosario' ? 'glosario' : 'oficial';
      const topicId = this.guided.mapa.unidad_a_tema[item.unidad_id];
      if (!topicId || (values.materia && values.materia !== topicId) || (values.tipo && values.tipo !== kind)) return;
      const haystack = this.normalize(`${item.texto_busqueda || item.texto || ''} ${item.rotulo || ''} ${item.seccion || ''} ${item.capitulo || ''}`);
      if (!haystack.includes(query)) return;
      hits.push({
        id: item.unidad_id,
        kind,
        topicId,
        title: item.rotulo || item.seccion || item.capitulo,
        text: item.texto || item.texto_busqueda || '',
        pages: item.paginas_pdf,
        href: this.unitRoute(topicId, item.unidad_id),
        unitId: item.unidad_id
      });
    });
    (this.guided.busqueda_editorial || []).forEach(item => {
      if (values.materia && values.materia !== item.tema_id) return;
      if (values.tipo && values.tipo !== item.tipo) return;
      if (!this.normalize(`${item.texto_busqueda} ${item.titulo}`).includes(query)) return;
      hits.push({
        id: item.id,
        kind: item.tipo,
        topicId: item.tema_id,
        title: item.titulo,
        text: item.texto,
        pages: item.paginas_pdf,
        href: this.sectionRoute(item.tema_id, item.seccion_id),
        sectionId: item.seccion_id
      });
    });
    hits.sort((a, b) => {
      const aTitle = this.normalize(a.title).startsWith(query) ? 0 : 1;
      const bTitle = this.normalize(b.title).startsWith(query) ? 0 : 1;
      return aTitle - bTitle || a.title.localeCompare(b.title, 'es');
    });
    const summary = this.el('div', 'ng-results-summary');
    summary.appendChild(this.el('h2', '', `${formatNumber(hits.length)} resultados`));
    summary.appendChild(this.el('p', '', `Consulta: “${values.q}”${hits.length > 100 ? ' · Se muestran los primeros 100; refine la materia o el tipo para acotar.' : ''}`));
    resultsRegion.appendChild(summary);
    if (!hits.length) {
      resultsRegion.appendChild(this.el('p', 'ng-empty', 'No se encontraron resultados con estos filtros. Pruebe otra expresión o amplíe la materia y el tipo.'));
      return;
    }
    const list = this.el('div', 'ng-result-list');
    hits.slice(0, 100).forEach(hit => {
      const topic = this.topicById.get(hit.topicId);
      const anchor = this.link('', hit.href, 'ng-result');
      if (hit.unitId) anchor.dataset.unitId = hit.unitId;
      if (hit.sectionId) anchor.dataset.sectionId = hit.sectionId;
      const meta = this.el('div', 'ng-result-meta');
      meta.appendChild(this.contentKindBadge(hit.kind));
      meta.appendChild(this.el('span', '', topic ? topic.titulo_oficial : hit.topicId));
      if (hit.pages && hit.pages.length) meta.appendChild(this.el('span', '', this.pagesLabel(hit.pages)));
      anchor.appendChild(meta);
      anchor.appendChild(this.el('h3', '', hit.title));
      const snippet = String(hit.text).replace(/\s+/g, ' ').trim();
      anchor.appendChild(this.el('p', '', snippet.length > 300 ? `${snippet.slice(0, 297)}…` : snippet));
      list.appendChild(anchor);
    });
    resultsRegion.appendChild(list);
  }
};
