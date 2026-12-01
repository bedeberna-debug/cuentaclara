window.PlanMunicipal = {
  viewMode: 'tree',
  treeExpanded: new Set(),
  selectedNode: null,
  searchCode: '',
  searchText: '',
  filterTitulo: '',

  render(container, _params, queryString) {
    const urlParams = new URLSearchParams(queryString || '');
    const targetCuenta = urlParams.get('cuenta');

    container.innerHTML = `
      <div class="card" style="margin-bottom:12px">
        <div class="flex items-center justify-between" style="flex-wrap:wrap;gap:10px">
          <div class="flex items-center gap-2">
            <button class="btn btn-sm ${this.viewMode === 'tree' ? 'btn-primary' : 'btn-secondary'}" id="btn-tree">Árbol</button>
            <button class="btn btn-sm ${this.viewMode === 'flat' ? 'btn-primary' : 'btn-secondary'}" id="btn-flat">Índice</button>
            ${this.viewMode === 'tree' ? `
            <button class="btn btn-sm btn-expand-all" id="btn-expand-all" title="Expandir todo" aria-label="Expandir todo"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button>
            <button class="btn btn-sm btn-collapse-all" id="btn-collapse-all" title="Colapsar todo" aria-label="Colapsar todo"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 15l-6-6-6 6"/></svg></button>
            <button class="btn btn-sm ${getTreeColorPref() ? 'btn-primary' : 'btn-secondary'}" id="btn-color-nivel" aria-pressed="${getTreeColorPref()}" title="Activar o retirar el color de fondo por nivel">Color nivel</button>
            ` : ''}
          </div>
          <div class="flex items-center gap-2" style="flex-wrap:wrap">
            <div data-descargas="plan-municipal"></div>
            <span class="text-muted" style="font-size:12px">${DATA.plan_municipal ? formatNumber(DATA.plan_municipal.length) : 0} cuentas · Máx. 5 niveles (13 dígitos)</span>
          </div>
        </div>
      </div>
      <div id="plan-flat-search" style="display:${this.viewMode === 'flat' ? 'block' : 'none'}">
        <div class="card" style="margin-bottom:12px">
          <div class="flex gap-3" style="flex-wrap:wrap">
            <div class="search-box" style="max-width:220px">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
              <input type="text" id="search-code" placeholder="Código cuenta..." value="${this.searchCode}">
            </div>
            <div class="search-box" style="max-width:320px">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
              <input type="text" id="search-text" placeholder="Denominación..." value="${this.searchText}">
            </div>
            <select id="filter-titulo" style="padding:6px 10px;border:1px solid var(--border-color);border-radius:var(--radius-sm);background:var(--bg-page);color:var(--text-primary);font-size:13px">
              <option value="">Todos los títulos</option>
              <option value="1" ${this.filterTitulo === '1' ? 'selected' : ''}>1 — Activo</option>
              <option value="2" ${this.filterTitulo === '2' ? 'selected' : ''}>2 — Pasivo</option>
              <option value="3" ${this.filterTitulo === '3' ? 'selected' : ''}>3 — Patrimonio</option>
              <option value="4" ${this.filterTitulo === '4' ? 'selected' : ''}>4 — Ingresos Patrimoniales</option>
              <option value="5" ${this.filterTitulo === '5' ? 'selected' : ''}>5 — Gastos Patrimoniales</option>
              <option value="9" ${this.filterTitulo === '9' ? 'selected' : ''}>9 — Cuentas de Responsabilidad</option>
            </select>
          </div>
        </div>
      </div>
      <div id="plan-content"></div>
    `;

    renderModuleHero(container, 'Plan de Cuentas Municipal', 'Estructura completa: Títulos, Grupos, Subgrupos y 5 niveles de desagregación (hasta 13 dígitos).');
    renderDownloadMenu(container, 'plan-municipal');
    container.querySelector('#btn-tree').addEventListener('click', () => { this.viewMode = 'tree'; this.render(container); });
    container.querySelector('#btn-flat').addEventListener('click', () => { this.viewMode = 'flat'; this.render(container); });

    const expandBtn = container.querySelector('#btn-expand-all');
    const collapseBtn = container.querySelector('#btn-collapse-all');
    if (expandBtn) expandBtn.addEventListener('click', () => { this.expandAll(container); });
    if (collapseBtn) collapseBtn.addEventListener('click', () => { this.collapseAll(container); });

    const colorBtn = container.querySelector('#btn-color-nivel');
    if (colorBtn) colorBtn.addEventListener('click', () => {
      const nuevo = !getTreeColorPref();
      setTreeColorPref(nuevo);
      colorBtn.className = `btn btn-sm ${nuevo ? 'btn-primary' : 'btn-secondary'}`;
      colorBtn.setAttribute('aria-pressed', String(nuevo));
      const wrap = container.querySelector('#plan-content .card');
      if (wrap) wrap.classList.toggle('sin-color-nivel', !nuevo);
    });

    const codeInput = container.querySelector('#search-code');
    const textInput = container.querySelector('#search-text');
    const tituloSelect = container.querySelector('#filter-titulo');
    if (codeInput) codeInput.addEventListener('input', debounce((e) => { this.searchCode = e.target.value; this.renderFlat(container); }, 200));
    if (textInput) textInput.addEventListener('input', debounce((e) => { this.searchText = e.target.value; this.renderFlat(container); }, 200));
    if (tituloSelect) tituloSelect.addEventListener('change', (e) => { this.filterTitulo = e.target.value; this.renderFlat(container); });

    if (this.viewMode === 'tree') {
      this.renderTree(container);
    } else {
      this.renderFlat(container);
    }

    if (targetCuenta && this._handledUrlCuenta !== targetCuenta) {
      this._handledUrlCuenta = targetCuenta;
      const res = resolverCuenta(targetCuenta, 'municipal');
      const destino = cuentaResuelta(res) ? res.info : null;
      if (destino && destino.ruta) {
        this.viewMode = 'tree';
        this.treeExpanded.clear();
        const parts = destino.ruta.split('.');
        let path = '';
        for (let i = 0; i < parts.length; i++) {
          path = path ? `${path}.${parts[i]}` : parts[i];
          this.treeExpanded.add(path);
        }
        this.selectedNode = destino.ruta;
        this.renderTree(container);
        setTimeout(() => {
          const el = document.querySelector('.tree-row.selected');
          if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }, 200);
      } else {
        const notice = document.createElement('div');
        notice.className = 'card';
        notice.style.borderLeft = '4px solid var(--warning)';
        notice.innerHTML = `<p><strong>Cuenta citada no resuelta:</strong> ${escapeHtml(targetCuenta)}. ${escapeHtml(razonCitaSinEnlace(res))}.</p>`;
        const anchor = container.querySelector('#plan-content');
        container.insertBefore(notice, anchor || null);
      }
    }
  },

  expandAll(container) {
    const collectIds = (nodes) => {
      nodes.forEach(node => {
        if (node.children && node.children.length > 0) {
          this.treeExpanded.add(node.id);
          collectIds(node.children);
        }
      });
    };
    collectIds(DATA.plan_municipal_tree);
    this.renderTree(container);
  },

  collapseAll(container) {
    this.treeExpanded.clear();
    this.renderTree(container);
  },

  renderTree(container) {
    const content = container.querySelector('#plan-content');
    content.innerHTML = '';
    if (!DATA.plan_municipal_tree) return;

    const treeWrap = document.createElement('div');
    treeWrap.className = 'card';
    treeWrap.classList.toggle('sin-color-nivel', !getTreeColorPref());
    treeWrap.style.padding = '12px';

    renderTree(treeWrap, DATA.plan_municipal_tree, {
      expanded: this.treeExpanded,
      selectedId: this.selectedNode,
      onSelect: (node) => {
        this.selectedNode = node.id;
        this.renderTree(container);
        this.showNodeDrawer(node);
      },
      onToggle: (id, isOpen) => {
        if (isOpen) this.treeExpanded.add(id);
        else this.treeExpanded.delete(id);
        this.renderTree(container);
      }
    });

    content.appendChild(treeWrap);
  },

  showNodeDrawer(node) {
    const digitCount = node.code ? String(node.code).replace(/\./g, '').length : 0;
    const title = `${node.code} — ${node.label || ''}`;
    const ruta = node.data ? (node.data['RUTA_JERARQUICA'] || node.data['ruta_jerarquica'] || node.id) : node.id;
    const tipoLabels = { 'TITULO': 'Título', 'GRUPO': 'Grupo', 'SUBGRUPO': 'Subgrupo', 'N1': 'Nivel 1', 'N2': 'Nivel 2', 'N3': 'Nivel 3', 'N4': 'Nivel 4', 'N5': 'Nivel 5' };
    const tipo = tipoLabels[node.type] || node.type;
    const badgeDigit = digitCount > 0 ? `<span class="pill pill-muted">${digitCount} dígitos</span>` : '';
    const definicion = (window.DEFINICIONES_MUNICIPAL && window.DEFINICIONES_MUNICIPAL[node.code]) || '';
    const definicionHtml = definicion ? `<div style="margin-top:14px;padding:12px;background:var(--bg-hover);border-radius:var(--radius-sm);border-left:3px solid var(--accent-primary)"><div style="font-size:11px;color:var(--text-muted);margin-bottom:4px;text-transform:uppercase;letter-spacing:0.5px">Definición</div><div style="font-size:13px;color:var(--text-secondary);line-height:1.6">${escapeHtml(definicion)}</div></div>` : '';

    const html = `
      <div style="margin-bottom:10px">${badgeDigit} <span class="pill pill-muted">${tipo}</span></div>
      <div style="font-size:13px;color:var(--text-muted);margin-bottom:4px">Ruta jerárquica</div>
      <div class="font-mono" style="font-size:14px;color:var(--accent-primary);font-weight:600">${ruta}</div>
      <div style="margin-top:12px;font-size:13px;color:var(--text-secondary);line-height:1.6">${escapeHtml(node.label || '')}</div>
      ${definicionHtml}
    `;
    openDrawer(title, html);
  },

  renderFlat(container) {
    const content = container.querySelector('#plan-content');
    content.innerHTML = '';
    if (!DATA.plan_municipal) return;

    let rows = DATA.plan_municipal.slice();
    const codeQ = this.searchCode.trim().toLowerCase();
    const textQ = this.searchText.trim().toLowerCase();

    if (codeQ) {
      rows = rows.filter(r => {
        const ruta = (r['RUTA_JERARQUICA'] || r['ruta_jerarquica'] || '').toLowerCase();
        return ruta.includes(codeQ);
      });
    }
    if (textQ) {
      rows = rows.filter(r => {
        const searchDenom = String(r['DENOMINACION_BUSQUEDA'] || r['denominacion_busqueda'] || '').toLowerCase();
        return searchDenom.includes(textQ);
      });
    }
    if (this.filterTitulo) {
      rows = rows.filter(r => String(r['TITULO_COD'] || r['titulo_cod'] || '').trim() === this.filterTitulo);
    }

    const wrap = document.createElement('div');
    wrap.className = 'card';
    wrap.style.padding = '0';
    wrap.style.overflowX = 'auto';

    const table = document.createElement('table');
    table.className = 'data-table';
    table.innerHTML = `
      <thead><tr>
        <th style="width:160px">Ruta</th>
        <th>Denominación</th>
        <th style="width:100px">Nivel</th>
        <th style="width:80px">Acción</th>
      </tr></thead>
      <tbody></tbody>
    `;
    const tbody = table.querySelector('tbody');

    rows.forEach(row => {
      const ruta = row['RUTA_JERARQUICA'] || row['ruta_jerarquica'] || '';
      let denom = '';
      const levelKeys = ['N5_DENOMINACION', 'N4_DENOMINACION', 'N3_DENOMINACION', 'N2_DENOMINACION', 'N1_DENOMINACION', 'SUBGRUPO_DENOMINACION', 'GRUPO_DENOMINACION', 'TITULO_DENOMINACION'];
      for (const k of levelKeys) {
        if (row[k]) { denom = row[k]; break; }
      }
      const digitCount = ruta.replace(/\./g, '').length;
      const nivelLabel = digitCount <= 1 ? 'Título' : digitCount <= 3 ? 'Grupo' : digitCount <= 5 ? 'Subgrupo' : `Nivel ${digitCount - 5}`;
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td class="font-mono" style="color:var(--accent-primary);font-weight:600">${ruta}</td>
        <td>${highlightText(denom, this.searchText)}</td>
        <td><span class="pill pill-muted">${nivelLabel}</span></td>
        <td><button class="btn btn-xs btn-secondary">Ver árbol</button></td>
      `;
      tr.querySelector('button').addEventListener('click', () => {
        this.viewMode = 'tree';
        this.treeExpanded.clear();
        const parts = ruta.split('.');
        let path = '';
        for (let i = 0; i < parts.length; i++) {
          path = path ? `${path}.${parts[i]}` : parts[i];
          this.treeExpanded.add(path);
        }
        this.selectedNode = ruta;
        this.render(container);
      });
      tbody.appendChild(tr);
    });

    wrap.appendChild(table);
    content.appendChild(wrap);

    const count = document.createElement('div');
    count.style.fontSize = '12px';
    count.style.color = 'var(--text-muted)';
    count.style.marginBottom = '10px';
    count.textContent = `Mostrando ${formatNumber(rows.length)} de ${formatNumber(DATA.plan_municipal.length)} cuentas`;
    content.insertBefore(count, wrap);
  }
};
