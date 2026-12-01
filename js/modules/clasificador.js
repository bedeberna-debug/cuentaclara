window.Clasificador = {
  viewMode: 'tree',
  treeExpanded: new Set(),
  selectedNode: null,
  searchCode: '',
  searchText: '',

  render(container) {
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
            <div data-descargas="clasificador"></div>
            <span class="text-muted" style="font-size:12px">${DATA.clasificador ? formatNumber(DATA.clasificador.length) : 0} registros</span>
          </div>
        </div>
      </div>
      <div id="clasificador-flat-search" style="display:${this.viewMode === 'flat' ? 'block' : 'none'}">
        <div class="card" style="margin-bottom:12px">
          <div class="flex gap-3" style="flex-wrap:wrap">
            <div class="search-box" style="max-width:220px">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
              <input type="text" id="search-code" placeholder="Buscar código..." value="${this.searchCode}">
            </div>
            <div class="search-box" style="max-width:320px">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
              <input type="text" id="search-text" placeholder="Buscar concepto..." value="${this.searchText}">
            </div>
          </div>
        </div>
      </div>
      <div id="clasificador-content"></div>
    `;

    renderModuleHero(container, 'Clasificador Presupuestario', 'Ingresos y Gastos según Decreto 854. Vista en árbol jerárquico e índice plano con búsqueda.');
    renderDownloadMenu(container, 'clasificador');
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
      const wrap = container.querySelector('#clasificador-content .card');
      if (wrap) wrap.classList.toggle('sin-color-nivel', !nuevo);
    });

    const codeInput = container.querySelector('#search-code');
    const textInput = container.querySelector('#search-text');
    if (codeInput) codeInput.addEventListener('input', debounce((e) => { this.searchCode = e.target.value; this.renderFlat(container); }, 200));
    if (textInput) textInput.addEventListener('input', debounce((e) => { this.searchText = e.target.value; this.renderFlat(container); }, 200));

    if (this.viewMode === 'tree') {
      this.renderTree(container);
    } else {
      this.renderFlat(container);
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
    collectIds(DATA.clasificador_tree);
    this.renderTree(container);
  },

  collapseAll(container) {
    // Contrae ambas ramas sin reagregarlas: ING y GAS quedan independientes.
    this.treeExpanded.clear();
    this.renderTree(container);
  },

  renderTree(container) {
    const content = container.querySelector('#clasificador-content');
    content.innerHTML = '';
    if (!DATA.clasificador_tree) return;

    // Normalización en memoria (el archivo de datos no se toca): las raíces
    // ING/GAS no traen id; se les asigna la clave que ya usan sus hijos
    // ('Ingresos.01', 'Gastos.21'...) y la vista plana ('Ver en árbol').
    DATA.clasificador_tree.forEach(n => {
      if (n.id === undefined || n.id === null) {
        n.id = n.code === 'GAS' ? 'Gastos' : 'Ingresos';
      }
    });

    const treeWrap = document.createElement('div');
    treeWrap.className = 'card';
    treeWrap.classList.toggle('sin-color-nivel', !getTreeColorPref());
    treeWrap.style.padding = '12px';

    renderTree(treeWrap, DATA.clasificador_tree, {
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
    const title = `${node.code} — ${node.label || node.fullDenom || ''}`;
    const tipoLabel = node.tipo === 'SUBTITULO' ? 'Subtítulo' : node.tipo === 'ITEM' ? 'Ítem' : 'Asignación';
    const detalleHtml = node.detalle ? `<div style="margin-top:10px;font-size:13px;color:var(--text-secondary);line-height:1.6">${escapeHtml(node.detalle)}</div>` : '';
    const html = `
      <div style="margin-bottom:10px"><span class="pill pill-muted">${tipoLabel}</span></div>
      <div style="font-size:13px;color:var(--text-muted);margin-bottom:4px">Ruta jerárquica</div>
      <div class="font-mono" style="font-size:14px;color:var(--accent-primary);font-weight:600">${node.ruta || node.id}</div>
      ${detalleHtml}
    `;
    openDrawer(title, html);
  },

  renderFlat(container) {
    const content = container.querySelector('#clasificador-content');
    content.innerHTML = '';
    if (!DATA.clasificador) return;

    let rows = DATA.clasificador.slice();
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
        const denom = (r['DENOMINACIÓN'] || r['DENOMINACION'] || r['denominacion'] || '').toLowerCase();
        return denom.includes(textQ);
      });
    }

    const wrap = document.createElement('div');
    wrap.className = 'card';
    wrap.style.padding = '0';
    wrap.style.overflowX = 'auto';

    const table = document.createElement('table');
    table.className = 'data-table';
    table.innerHTML = `
      <thead><tr>
        <th style="width:120px">Ruta</th>
        <th>Denominación</th>
        <th style="width:100px">Tipo</th>
        <th style="width:80px">Acción</th>
      </tr></thead>
      <tbody></tbody>
    `;
    const tbody = table.querySelector('tbody');

    rows.forEach(row => {
      const ruta = row['RUTA_JERARQUICA'] || row['ruta_jerarquica'] || '';
      const denom = row['DENOMINACIÓN'] || row['DENOMINACION'] || row['denominacion'] || '';
      const tipo = row['VALIDACION'] || row['validacion'] || '';
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td class="font-mono" style="color:var(--accent-primary);font-weight:600">${ruta}</td>
        <td>${highlightText(denom, this.searchText)}</td>
        <td><span class="pill pill-muted">${tipo}</span></td>
        <td><button class="btn btn-xs btn-secondary">Ver en árbol</button></td>
      `;
      tr.querySelector('button').addEventListener('click', () => {
        this.viewMode = 'tree';
        this.treeExpanded.clear();
        const sub = row['SUB.'] || row['sub'] || '';
        const section = parseInt(sub, 10) <= 15 ? 'Ingresos' : 'Gastos';
        const parts = ruta.split('.');
        let path = section;
        this.treeExpanded.add(path);
        for (let i = 0; i < parts.length; i++) {
          path = path + '.' + parts[i];
          this.treeExpanded.add(path);
        }
        this.selectedNode = section + '.' + ruta;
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
    count.textContent = `Mostrando ${formatNumber(rows.length)} de ${formatNumber(DATA.clasificador.length)} registros`;
    content.insertBefore(count, wrap);
  }
};
