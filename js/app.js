/* ============================================================
   APP CORE — Normativa Contable Sector Público y Municipal
   ============================================================ */

const DATA = {
  normativa: null,
  normativa_search: null,
  normativa_guiada: null,
  descargas: null,
  clasificador: null,
  plan_municipal: null,
  plan_publico: null,
  lookup_municipal: null,
  lookup_publico: null,
  procedimientos_municipal: null,
  procedimientos_publico: null
};

const ROUTES = {
  'home':              { title: 'Inicio', module: 'Home', icon: 'home' },
  'normativa':         { title: 'Normativa', module: 'Normativa', icon: 'book-open' },
  'clasificador':      { title: 'Clasificador Presupuestario', module: 'Clasificador', icon: 'layers' },
  'plan-municipal':    { title: 'Plan de Cuentas Municipal', module: 'PlanMunicipal', icon: 'grid' },
  'plan-publico':      { title: 'Plan de Cuentas Público', module: 'PlanPublico', icon: 'grid' },
  'procedimientos-municipal': { title: 'Procedimientos Municipal', module: 'ProcedimientosMunicipal', icon: 'file-text' },
  'procedimientos-publico':   { title: 'Procedimientos Público', module: 'ProcedimientosPublico', icon: 'file-text' }
};

const ICONS = {
  'home': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>',
  'book-open': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/></svg>',
  'layers': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>',
  'grid': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>',
  'file-text': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>',
  'chevron-down': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>',
  'chevron-right': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"/></svg>',
  'search': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>',
  'x': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>'
};

let currentRoute = '';
let drawerOpen = false;
let popoverEl = null;
let popoverTimer = null;
let sidebarCollapsed = false;

/* ===================== INIT ===================== */
async function init() {
  const savedTheme = localStorage.getItem('theme') || 'light';
  document.documentElement.setAttribute('data-theme', savedTheme);

  document.getElementById('theme-toggle').addEventListener('click', toggleTheme);
  document.getElementById('drawer-overlay').addEventListener('click', closeDrawer);
  document.getElementById('drawer-close').addEventListener('click', closeDrawer);

  /* Selector lateral: minimizar/expandir (Escargo 6) */
  const savedSidebar = localStorage.getItem('sidebar-collapsed');
  const isMobile = window.matchMedia('(max-width: 768px)').matches;
  sidebarCollapsed = savedSidebar !== null ? savedSidebar === '1' : isMobile;
  document.getElementById('sidebar-toggle').addEventListener('click', () => {
    setSidebarCollapsed(!sidebarCollapsed);
  });
  const mobileSidebarToggle = document.getElementById('mobile-sidebar-toggle');
  if (mobileSidebarToggle) {
    mobileSidebarToggle.addEventListener('click', () => {
      setSidebarCollapsed(!sidebarCollapsed, { focusBack: true });
    });
  }
  document.getElementById('sidebar-backdrop').addEventListener('click', () => {
    if (isMobilePanelOpen()) setSidebarCollapsed(true, { focusBack: true });
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && isMobilePanelOpen()) {
      setSidebarCollapsed(true, { focusBack: true });
    }
  });
  window.matchMedia('(max-width: 768px)').addEventListener('change', applySidebarState);
  applySidebarState();

  document.addEventListener('click', (e) => {
    if (!e.target.closest('.popover') && !e.target.closest('.pill')) {
      hidePopover();
    }
  });

  renderSidebar();

  try {
    await loadData();
  } catch (e) {
    console.error('Error cargando datos:', e);
    document.getElementById('content-wrapper').innerHTML = `<div class="card"><p style="color:var(--danger)"><strong>Error al cargar los datos:</strong> ${e.message}</p><p>Verifique que los archivos JSON estén en la carpeta <code>data/</code>.</p></div>`;
  }

  document.getElementById('loading').style.display = 'none';
  document.getElementById('app-layout').style.display = 'flex';

  window.addEventListener('hashchange', router);
  router();
}

/* ===================== DATA LOADING ===================== */
async function loadData() {
  // Try embedded globals first (from data.js, works with file://)
  const globals = {
    normativa: window.DATA_normativa,
    normativa_search: window.DATA_normativa_search,
    normativa_guiada: window.DATA_normativa_guiada,
    descargas: window.DATA_descargas,
    clasificador: window.DATA_clasificador,
    plan_municipal: window.DATA_plan_municipal,
    plan_publico: window.DATA_plan_publico,
    lookup_municipal: window.DATA_lookup_municipal,
    lookup_publico: window.DATA_lookup_publico,
    procedimientos_municipal: window.DATA_procedimientos_municipal,
    procedimientos_publico: window.DATA_procedimientos_publico
  };

  const hasGlobals = globals.normativa && globals.clasificador;

  if (hasGlobals) {
    Object.assign(DATA, globals);
    DATA.plan_municipal_tree = window.DATA_plan_municipal_tree;
    DATA.plan_publico_tree = window.DATA_plan_publico_tree;
    DATA.clasificador_tree = window.DATA_clasificador_tree;
    return;
  }

  // Fallback: fetch JSON (requires a local server in most browsers)
  const files = [
    ['normativa', 'data/normativa.json'],
    ['normativa_search', 'data/normativa_search_index.json'],
    ['normativa_guiada', 'data/normativa_guiada.json'],
    ['descargas', 'data/descargas.json'],
    ['clasificador', 'data/clasificador.json'],
    ['plan_municipal', 'data/plan_municipal.json'],
    ['plan_publico', 'data/plan_publico.json'],
    ['lookup_municipal', 'data/lookup_municipal.json'],
    ['lookup_publico', 'data/lookup_publico.json'],
    ['procedimientos_municipal', 'data/procedimientos_municipal.json'],
    ['procedimientos_publico', 'data/procedimientos_publico.json']
  ];
  for (const [key, path] of files) {
    const res = await fetch(path);
    if (!res.ok) throw new Error(`No se pudo cargar ${path}`);
    DATA[key] = await res.json();
  }
  DATA.plan_municipal_tree = buildTree(DATA.plan_municipal, 'municipal');
  DATA.plan_publico_tree = buildTree(DATA.plan_publico, 'publico');
  DATA.clasificador_tree = buildClasificadorTree(DATA.clasificador);
}

/* ===================== ROUTER ===================== */
function router() {
  const hash = window.location.hash.replace('#/', '').replace('#', '') || 'home';
  const queryIndex = hash.indexOf('?');
  const path = queryIndex >= 0 ? hash.slice(0, queryIndex) : hash;
  const queryString = queryIndex >= 0 ? hash.slice(queryIndex + 1) : '';
  const [route, ...rest] = path.split('/');
  const params = rest.join('/');

  const cfg = ROUTES[route] || ROUTES['home'];
  currentRoute = route;
  document.body.setAttribute('data-module', route);

  renderSidebar();
  renderBreadcrumb(cfg.title, params);

  const wrapper = document.getElementById('content-wrapper');
  wrapper.innerHTML = '';
  wrapper.scrollTop = 0;

  const moduleName = cfg.module;
  if (window[moduleName] && window[moduleName].render) {
    window[moduleName].render(wrapper, params, queryString);
  } else {
    wrapper.innerHTML = `<div class="card"><p>Módulo <strong>${moduleName}</strong> en construcción.</p></div>`;
  }

  document.title = `${cfg.title} — CuentaClara`;
  document.getElementById('main-content').scrollTop = 0;
  window.scrollTo(0, 0);
}

function navigateTo(route) {
  window.location.hash = `#/${route}`;
}

/* ===================== SIDEBAR ===================== */
function isMobileViewport() {
  return window.matchMedia('(max-width: 768px)').matches;
}

function isMobilePanelOpen() {
  return isMobileViewport() && !sidebarCollapsed;
}

function setSidebarCollapsed(collapsed, options = {}) {
  sidebarCollapsed = collapsed;
  try { localStorage.setItem('sidebar-collapsed', collapsed ? '1' : '0'); } catch (e) { /* almacenamiento no disponible */ }
  applySidebarState(options);
}

function applySidebarState(options = {}) {
  const sidebar = document.getElementById('sidebar');
  const toggle = document.getElementById('sidebar-toggle');
  const backdrop = document.getElementById('sidebar-backdrop');
  if (!sidebar || !toggle) return;
  const mobile = isMobileViewport();
  const panelOpen = mobile && !sidebarCollapsed;
  sidebar.classList.toggle('collapsed', sidebarCollapsed);
  sidebar.classList.toggle('panel-open', panelOpen);
  if (backdrop) backdrop.classList.toggle('visible', panelOpen);
  toggle.setAttribute('aria-expanded', String(!sidebarCollapsed));
  const mobileToggle = document.getElementById('mobile-sidebar-toggle');
  if (mobileToggle) mobileToggle.setAttribute('aria-expanded', String(!sidebarCollapsed));
  const label = sidebarCollapsed ? 'Expandir selector de módulos' : 'Minimizar selector de módulos';
  toggle.setAttribute('aria-label', label);
  toggle.title = label;
  if (panelOpen) {
    const first = sidebar.querySelector('.nav-item');
    if (first) first.focus();
  } else if (options.focusBack) {
    toggle.focus();
  }
}

function renderSidebar() {
  const nav = document.getElementById('sidebar-nav');
  nav.innerHTML = '';
  Object.entries(ROUTES).forEach(([key, cfg]) => {
    const isActive = currentRoute === key;
    const el = document.createElement('a');
    el.className = 'nav-item' + (isActive ? ' active' : '');
    el.href = `#/${key}`;
    el.dataset.moduleId = key;
    el.setAttribute('aria-label', cfg.title);
    el.title = cfg.title;
    if (isActive) el.setAttribute('aria-current', 'page');
    el.innerHTML = `<span class="nav-icon">${ICONS[cfg.icon] || ICONS.home}</span><span class="nav-text">${cfg.title}</span><span class="nav-swatch" aria-hidden="true"></span>`;
    el.addEventListener('click', (e) => {
      e.preventDefault();
      navigateTo(key);
      if (isMobilePanelOpen()) setSidebarCollapsed(true);
    });
    nav.appendChild(el);
  });
}

/* ===================== BREADCRUMB ===================== */
function renderBreadcrumb(pageTitle, params) {
  const bc = document.getElementById('breadcrumb');
  bc.innerHTML = '';
  const homeLink = document.createElement('a');
  homeLink.textContent = 'Inicio';
  homeLink.dataset.route = 'home';
  homeLink.addEventListener('click', (e) => { e.preventDefault(); navigateTo('home'); });
  bc.appendChild(homeLink);

  if (currentRoute !== 'home') {
    const sep = document.createElement('span');
    sep.className = 'breadcrumb-sep';
    sep.textContent = '›';
    bc.appendChild(sep);

    const current = document.createElement('span');
    current.textContent = pageTitle;
    bc.appendChild(current);
  }

  if (params) {
    const sep = document.createElement('span');
    sep.className = 'breadcrumb-sep';
    sep.textContent = '›';
    bc.appendChild(sep);
    const p = document.createElement('span');
    p.textContent = decodeURIComponent(params);
    bc.appendChild(p);
  }
}

/* ===================== THEME ===================== */
function toggleTheme() {
  const current = document.documentElement.getAttribute('data-theme');
  const next = current === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', next);
  localStorage.setItem('theme', next);
}

/* ===================== DRAWER ===================== */
function openDrawer(title, htmlContent) {
  document.getElementById('drawer-title').textContent = title;
  document.getElementById('drawer-body').innerHTML = htmlContent;
  document.getElementById('drawer').classList.add('open');
  document.getElementById('drawer-overlay').classList.add('visible');
  drawerOpen = true;
}

function closeDrawer() {
  document.getElementById('drawer').classList.remove('open');
  document.getElementById('drawer-overlay').classList.remove('visible');
  drawerOpen = false;
}

/* ===================== POPOVER ===================== */
function showPopover(targetEl, title, denom, linkLabel, linkHref) {
  const pop = document.getElementById('popover');
  document.getElementById('popover-title').textContent = title;
  document.getElementById('popover-denom').textContent = denom || 'Sin denominación';
  const linkEl = document.getElementById('popover-link');
  if (linkHref) {
    linkEl.style.display = 'inline-flex';
    linkEl.textContent = linkLabel;
    linkEl.onclick = (e) => {
      e.preventDefault();
      hidePopover();
      navigateTo(linkHref);
    };
  } else {
    linkEl.style.display = 'none';
  }
  pop.classList.add('visible');
  const rect = targetEl.getBoundingClientRect();
  let top = rect.bottom + 8;
  let left = rect.left;
  if (left + 320 > window.innerWidth) left = window.innerWidth - 340;
  if (top + 160 > window.innerHeight) top = rect.top - 160;
  pop.style.top = top + 'px';
  pop.style.left = left + 'px';
  clearTimeout(popoverTimer);
  popoverTimer = setTimeout(() => hidePopover(), 8000);
}

function hidePopover() {
  document.getElementById('popover').classList.remove('visible');
  clearTimeout(popoverTimer);
}

/* ===================== TARJETA DE PRESENTACIÓN DEL MÓDULO ===================== */
function renderModuleHero(container, titulo, leyenda) {
  const hero = document.createElement('div');
  hero.className = 'card module-hero';
  const title = document.createElement('h1');
  title.className = 'module-hero-title';
  title.textContent = titulo;
  const lead = document.createElement('p');
  lead.className = 'module-hero-lead';
  lead.textContent = leyenda;
  hero.appendChild(title);
  hero.appendChild(lead);
  container.insertBefore(hero, container.firstChild);
}

/* ===================== DOWNLOAD ACTIONS (ANEXO 4A) ===================== */
function renderDownloadMenu(container, module) {
  const host = container.querySelector(`[data-descargas="${module}"]`);
  if (!host) return;
  const items = ((DATA.descargas && DATA.descargas.descargas) || []).filter(item => item.modulo === module);
  if (!items.length) return;

  const details = document.createElement('details');
  details.className = 'downloads-menu';
  const summary = document.createElement('summary');
  summary.className = 'btn btn-sm btn-secondary downloads-summary';
  summary.textContent = 'Descargas';
  summary.setAttribute('aria-label', `Abrir descargas de ${module}`);
  details.appendChild(summary);

  const panel = document.createElement('div');
  panel.className = 'downloads-panel';
  panel.setAttribute('role', 'group');
  panel.setAttribute('aria-label', `Archivos descargables de ${module}`);
  const provenanceLabels = {
    oficial: 'Documento oficial',
    copia_canonica: 'Copia canónica · datos estructurados',
    exportacion_consulta: 'Exportación de consulta · no oficial'
  };
  items.forEach(item => {
    const link = document.createElement('a');
    link.className = 'download-link';
    link.href = encodeURI(item.ruta);
    link.download = item.ruta.split('/').pop();
    link.dataset.downloadPath = item.ruta;
    const label = document.createElement('span');
    label.className = 'download-label';
    label.textContent = item.etiqueta;
    const meta = document.createElement('span');
    meta.className = 'download-meta';
    meta.textContent = `${item.formato} · ${provenanceLabels[item.procedencia] || item.procedencia} · ${item.conjunto}`;
    link.append(label, meta);
    item.advertencias.forEach(warning => {
      const note = document.createElement('span');
      note.className = 'download-warning';
      note.textContent = warning;
      link.appendChild(note);
    });
    panel.appendChild(link);
  });
  details.appendChild(panel);
  host.appendChild(details);

  if (module.startsWith('procedimientos-')) {
    const note = document.createElement('div');
    note.className = 'download-module-note';
    note.textContent = 'El contenido interactivo de Procedimientos todavía no ha sido actualizado con el Manual 2026.';
    if (!DATA.descargas.manual_2026_disponible) {
      note.textContent += ' El archivo del Manual no está disponible en este espacio; no se ofrece un PDF sustituto.';
    }
    host.appendChild(note);
  }
}

/* ===================== TREE BUILDERS ===================== */
function buildTree(rows, type) {
  const levels = type === 'municipal'
    ? ['TITULO', 'GRUPO', 'SUBGRUPO', 'N1', 'N2', 'N3', 'N4', 'N5']
    : ['TITULO', 'GRUPO', 'SUBGRUPO', 'N1', 'N2', 'N3'];
  const root = { children: [], data: null };
  const pathMap = new Map();
  pathMap.set('', root);

  rows.forEach(row => {
    let currentPath = '';
    for (let i = 0; i < levels.length; i++) {
      const codKey = levels[i] + '_COD';
      const denomKey = levels[i] + '_DENOMINACION';
      const cod = row[codKey];
      // Algunos documentos omiten niveles intermedios (p. ej., 930 bajo 9).
      if (!cod || String(cod).trim() === '') continue;
      const denom = row[denomKey] || '';
      const nextPath = currentPath ? `${currentPath}.${cod}` : String(cod);
      const parent = pathMap.get(currentPath) || root;

      if (!pathMap.has(nextPath)) {
        const node = {
          id: nextPath,
          code: String(cod),
          label: denom,
          level: i,
          type: levels[i],
          children: [],
          data: row,
          parentPath: currentPath
        };
        parent.children.push(node);
        pathMap.set(nextPath, node);
      }
      currentPath = nextPath;
    }
  });
  return root.children;
}

function buildClasificadorTree(rows) {
  const root = { Ingresos: { children: [], code: 'ING' }, Gastos: { children: [], code: 'GAS' } };
  const pathMap = new Map();

  rows.forEach(row => {
    const sub = row['SUB.'] || row['sub'];
    const item = row['ITEM'] || row['item'];
    const asig = row['ASIG.'] || row['asig'];
    const denom = row['DENOMINACIÓN'] || row['DENOMINACION'] || row['denominacion'] || '';
    const detalle = row['DETALLE'] || row['detalle'] || '';
    const ruta = row['RUTA_JERARQUICA'] || row['ruta_jerarquica'] || '';
    const validacion = row['VALIDACION'] || row['validacion'] || '';

    if (!sub) return;
    const numSub = parseInt(sub, 10);
    const section = numSub <= 15 ? 'Ingresos' : 'Gastos';
    const tipo = !item ? 'SUBTITULO' : (!asig ? 'ITEM' : 'ASIGNACION');
    const pathParts = ruta.split('.');
    let currentPath = section;
    let parent = root[section];

    for (let i = 0; i < pathParts.length; i++) {
      const part = pathParts[i];
      const nextPath = currentPath + '.' + part;
      let node = pathMap.get(nextPath);
      if (!node) {
        node = {
          id: nextPath,
          code: part,
          label: (i === pathParts.length - 1) ? denom : part,
          fullDenom: denom,
          detalle: detalle,
          ruta: ruta,
          tipo: tipo,
          children: [],
          level: i
        };
        parent.children.push(node);
        pathMap.set(nextPath, node);
      }
      parent = node;
      currentPath = nextPath;
    }
  });
  return [root.Ingresos, root.Gastos];
}

/* ===================== RENDER TREE (generic) ===================== */
function renderTree(container, nodes, options = {}) {
  const {
    onSelect = null,
    onToggle = null,
    expanded = new Set(),
    selectedId = null,
    level = 0
  } = options;

  nodes.forEach(node => {
    const hasChildren = node.children && node.children.length > 0;
    // Clave estable de expansión: si el nodo no trae id, se usa su código.
    // Evita que nodos distintos sin id (p. ej. raíces ING/GAS) compartan la
    // misma clave undefined y se expandan o contraigan juntos.
    const nodeId = node.id !== undefined && node.id !== null ? node.id : '__noid__' + node.code;
    const isExpanded = expanded.has(nodeId);
    const isSelected = selectedId === node.id;

    const nodeEl = document.createElement('div');
    nodeEl.className = 'tree-node';

    const row = document.createElement('div');
    row.className = 'tree-row' + (isSelected ? ' selected' : '');
    row.style.paddingLeft = (8 + level * 14) + 'px';
    row.dataset.level = String(level);
    if (node.type || node.tipo) row.dataset.nodeType = node.type || node.tipo;

    let toggle;
    if (hasChildren) {
      toggle = document.createElement('button');
      toggle.type = 'button';
      toggle.className = 'tree-toggle' + (isExpanded ? ' expanded' : '');
      toggle.setAttribute('aria-expanded', String(isExpanded));
      const accion = isExpanded ? 'Contraer' : 'Expandir';
      const nombre = node.code + (node.label ? ` — ${node.label}` : node.fullDenom ? ` — ${node.fullDenom}` : '');
      toggle.setAttribute('aria-label', `${accion} ${nombre}`);
      toggle.addEventListener('click', (e) => {
        e.stopPropagation();
        if (onToggle) onToggle(nodeId, !isExpanded);
      });
    } else {
      toggle = document.createElement('span');
      toggle.className = 'tree-toggle tree-toggle-spacer';
      toggle.setAttribute('aria-hidden', 'true');
    }
    toggle.innerHTML = ICONS['chevron-right'];
    row.appendChild(toggle);

    const codeSpan = document.createElement('span');
    codeSpan.className = 'tree-code';
    codeSpan.textContent = node.code;
    row.appendChild(codeSpan);

    const label = document.createElement('span');
    label.className = 'tree-label';
    label.textContent = node.label || node.fullDenom || '';
    label.title = node.label || node.fullDenom || '';
    row.appendChild(label);

    row.addEventListener('click', () => {
      if (onSelect) onSelect(node);
    });

    nodeEl.appendChild(row);

    if (hasChildren && isExpanded) {
      const childrenContainer = document.createElement('div');
      childrenContainer.className = 'tree-children open';
      renderTree(childrenContainer, node.children, {
        onSelect, onToggle, expanded, selectedId, level: level + 1
      });
      nodeEl.appendChild(childrenContainer);
    } else if (hasChildren) {
      const childrenContainer = document.createElement('div');
      childrenContainer.className = 'tree-children';
      childrenContainer.dataset.lazy = 'true';
      childrenContainer.dataset.parentId = nodeId;
      nodeEl.appendChild(childrenContainer);
    }

    container.appendChild(nodeEl);
  });
}

/* ===================== RESOLUCIÓN DE CUENTAS CITADAS (Encargo 6) ===================== */
/* Función compartida por ambos sectores; sin truncamiento progresivo de dígitos. */
const ResolucionCuentas = window.Cuentas ? window.Cuentas.crearResolucionDeCuentas((sector) => ({
  lookup: sector === 'municipal' ? DATA.lookup_municipal : DATA.lookup_publico,
  planRows: sector === 'municipal' ? DATA.plan_municipal : DATA.plan_publico,
  niveles: sector === 'municipal'
    ? ['TITULO', 'GRUPO', 'SUBGRUPO', 'N1', 'N2', 'N3', 'N4', 'N5']
    : ['TITULO', 'GRUPO', 'SUBGRUPO', 'N1', 'N2', 'N3']
})) : null;

function resolverCuenta(citada, sector) {
  if (!ResolucionCuentas) return { estado: 'sin_datos', citada: String(citada) };
  return ResolucionCuentas.resolver(citada, sector);
}

/* ===================== PREFERENCIA: COLOR DE FONDO POR NIVEL ===================== */
function getTreeColorPref() {
  try { return localStorage.getItem('tree-color-nivel') !== '0'; } catch (e) { return true; }
}

function setTreeColorPref(activo) {
  try { localStorage.setItem('tree-color-nivel', activo ? '1' : '0'); } catch (e) { /* sin almacenamiento */ }
}

function cuentaResuelta(res) {
  return !!res && (res.estado === 'exacta' || res.estado === 'normalizada');
}

function razonCitaSinEnlace(res) {
  switch (res && res.estado) {
    case 'inactiva_en_plan_2027':
      return 'Cuenta inactiva en el plan vigente 2027 (figura solo en el resultado total)';
    case 'ambigua':
      return `Código ambiguo: coincide con ${(res.destinos || []).length} cuentas del plan; no se enlaza`;
    case 'no_encontrada':
      return res.razon === 'codigo_no_numerico_sin_validacion'
        ? 'Código con caracteres no numéricos sin validación específica; no se enlaza'
        : 'Código no encontrado en el plan de cuentas vigente';
    default:
      return 'Cuenta sin resolución';
  }
}

/* ===================== ACCOUNT PILL RENDERER (compartido) ===================== */
function renderCuentaPillsHTML(accountCodes, sector) {
  const codes = String(accountCodes).split(/[,;]/).map(c => c.trim()).filter(Boolean);
  return codes.map(code => {
    const res = resolverCuenta(code, sector);
    const ok = cuentaResuelta(res);
    const cls = ok ? 'pill' : 'pill pill-muted';
    const title = ok
      ? `${res.canonica} — ${(res.info && res.info.denominacion) || ''}`
      : `${code} — ${razonCitaSinEnlace(res)}`;
    return `<span class="${cls}" data-pill-code="${escapeHtml(code)}" data-pill-sector="${sector}" title="${escapeHtml(title)}">${escapeHtml(code)}</span>`;
  }).join('');
}

function attachCuentaPillHandlers(container, sector) {
  container.querySelectorAll('[data-pill-code]').forEach(pill => {
    const code = pill.dataset.pillCode;
    const sec = pill.dataset.pillSector || sector;
    const res = resolverCuenta(code, sec);
    if (!cuentaResuelta(res)) {
      // Apariencia no interactiva con explicación específica; sin navegación.
      pill.setAttribute('role', 'note');
      pill.setAttribute('aria-label', `${code}: ${razonCitaSinEnlace(res)}`);
      return;
    }
    pill.style.cursor = 'pointer';
    pill.addEventListener('click', (e) => {
      e.stopPropagation();
      const equiv = res.canonica !== code
        ? ` — equivale a la cuenta ${res.canonica} del plan 2027`
        : '';
      showPopover(
        pill,
        code,
        `${(res.info && res.info.denominacion) || 'Sin denominación'}${equiv}`,
        `Ir a la cuenta ${res.canonica}`,
        `plan-${sec}?cuenta=${encodeURIComponent(res.canonica)}`
      );
    });
  });
}

/* Compatibilidad: nombre usado por módulos previos */
function renderAccountPills(container, accountCodes, sector) {
  container.innerHTML = renderCuentaPillsHTML(accountCodes, sector);
  attachCuentaPillHandlers(container, sector);
}

/* ===================== UTILS ===================== */
function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function highlightText(text, query) {
  if (!query || !text) return escapeHtml(text);
  const q = escapeHtml(query).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const regex = new RegExp(`(${q})`, 'gi');
  return escapeHtml(text).replace(regex, '<mark style="background:var(--highlight-search);padding:1px 2px;border-radius:2px;">$1</mark>');
}

function debounce(fn, ms) {
  let t;
  return (...args) => {
    clearTimeout(t);
    t = setTimeout(() => fn(...args), ms);
  };
}

function slugify(str) {
  return String(str).toLowerCase()
    .normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '');
}

function formatNumber(n) {
  return new Intl.NumberFormat('es-CL').format(n);
}

/* ===================== START ===================== */
document.addEventListener('DOMContentLoaded', init);
