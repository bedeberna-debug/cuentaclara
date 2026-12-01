window.ProcedimientosMunicipal = {
  expandedProc: new Set(),
  searchQuery: '',
  filterArea: '',
  filterLetter: '',

  render(container) {
    const areas = [...new Set((DATA.procedimientos_municipal || []).map(p => p['Area_Temática'] || p['area_tematica']).filter(Boolean))].sort();
    const letters = [...new Set((DATA.procedimientos_municipal || []).map(p => {
      const cod = p['Codigo_Proc'] || p['codigo_proc'] || '';
      return cod.charAt(0);
    }).filter(Boolean))].sort();

    container.innerHTML = `
      <div class="card" style="margin-bottom:12px">
        <div class="flex items-center gap-3" style="flex-wrap:wrap">
          <div class="search-box" style="max-width:360px">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
            <input type="text" id="proc-search" placeholder="Buscar por materia o código..." value="${this.searchQuery}">
          </div>
          <select id="proc-area" style="padding:6px 10px;border:1px solid var(--border-color);border-radius:var(--radius-sm);background:var(--bg-page);color:var(--text-primary);font-size:13px">
            <option value="">Todas las áreas</option>
            ${areas.map(a => `<option value="${escapeHtml(a)}" ${this.filterArea === a ? 'selected' : ''}>${escapeHtml(a)}</option>`).join('')}
          </select>
          <select id="proc-letter" style="padding:6px 10px;border:1px solid var(--border-color);border-radius:var(--radius-sm);background:var(--bg-page);color:var(--text-primary);font-size:13px">
            <option value="">Todas las letras</option>
            ${letters.map(l => `<option value="${l}" ${this.filterLetter === l ? 'selected' : ''}>${l}</option>`).join('')}
          </select>
          <div class="flex items-center gap-2" style="flex-wrap:wrap">
            <button class="btn btn-sm btn-expand-all" id="btn-expand-all" title="Expandir todas las fichas" aria-label="Expandir todas las fichas"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button>
            <button class="btn btn-sm btn-collapse-all" id="btn-collapse-all" title="Colapsar todas las fichas" aria-label="Colapsar todas las fichas"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 15l-6-6-6 6"/></svg></button>
          </div>
          <div data-descargas="procedimientos-municipal"></div>
          <span class="text-muted" style="font-size:12px">${DATA.procedimientos_municipal ? formatNumber(DATA.procedimientos_municipal.length) : 0} procedimientos</span>
        </div>
      </div>
      <div id="procedimientos-list"></div>
    `;

    renderModuleHero(container, 'Procedimientos Contables Municipal', 'Fichas de procedimientos con asientos modelo, notas, documentos de respaldo y variantes condicionales.');
    renderDownloadMenu(container, 'procedimientos-municipal');
    const searchInput = container.querySelector('#proc-search');
    const areaSelect = container.querySelector('#proc-area');
    const letterSelect = container.querySelector('#proc-letter');

    searchInput.addEventListener('input', debounce((e) => { this.searchQuery = e.target.value; this.renderList(container); }, 200));
    areaSelect.addEventListener('change', (e) => { this.filterArea = e.target.value; this.renderList(container); });
    letterSelect.addEventListener('change', (e) => { this.filterLetter = e.target.value; this.renderList(container); });

    const expandBtn = container.querySelector('#btn-expand-all');
    const collapseBtn = container.querySelector('#btn-collapse-all');
    if (expandBtn) expandBtn.addEventListener('click', () => { this.expandAll(container); });
    if (collapseBtn) collapseBtn.addEventListener('click', () => { this.collapseAll(container); });

    this.renderList(container);
  },

  expandAll(container) {
    let items = DATA.procedimientos_municipal.slice();
    const q = this.searchQuery.trim().toLowerCase();
    if (q) {
      items = items.filter(p => {
        const all = [
          p['Codigo_Proc'] || p['codigo_proc'] || '',
          p['Area_Temática'] || p['area_tematica'] || '',
          p['Materia'] || p['materia'] || '',
          p['Nota_General'] || p['nota_general'] || ''
        ].join(' ').toLowerCase();
        return all.includes(q);
      });
    }
    if (this.filterArea) {
      items = items.filter(p => (p['Area_Temática'] || p['area_tematica'] || '') === this.filterArea);
    }
    if (this.filterLetter) {
      items = items.filter(p => {
        const cod = p['Codigo_Proc'] || p['codigo_proc'] || '';
        return cod.charAt(0) === this.filterLetter;
      });
    }
    items.forEach(proc => {
      const cod = proc['Codigo_Proc'] || proc['codigo_proc'] || '';
      this.expandedProc.add(cod);
    });
    this.renderList(container);
  },

  collapseAll(container) {
    this.expandedProc.clear();
    this.renderList(container);
  },

  renderList(container) {
    const list = container.querySelector('#procedimientos-list');
    list.innerHTML = '';
    if (!DATA.procedimientos_municipal) return;

    let items = DATA.procedimientos_municipal.slice();
    const q = this.searchQuery.trim().toLowerCase();
    if (q) {
      items = items.filter(p => {
        const all = [
          p['Codigo_Proc'] || p['codigo_proc'] || '',
          p['Area_Temática'] || p['area_tematica'] || '',
          p['Materia'] || p['materia'] || '',
          p['Nota_General'] || p['nota_general'] || ''
        ].join(' ').toLowerCase();
        return all.includes(q);
      });
    }
    if (this.filterArea) {
      items = items.filter(p => (p['Area_Temática'] || p['area_tematica'] || '') === this.filterArea);
    }
    if (this.filterLetter) {
      items = items.filter(p => {
        const cod = p['Codigo_Proc'] || p['codigo_proc'] || '';
        return cod.charAt(0) === this.filterLetter;
      });
    }

    if (items.length === 0) {
      list.innerHTML = `<div class="card"><p class="text-muted">No se encontraron procedimientos con los filtros actuales.</p></div>`;
      return;
    }

    items.forEach(proc => {
      const cod = proc['Codigo_Proc'] || proc['codigo_proc'] || '';
      const area = proc['Area_Temática'] || proc['area_tematica'] || '';
      const materia = proc['Materia'] || proc['materia'] || '';
      const afecta = proc['Afecta_Presupuesto'] || proc['afecta_presupuesto'] || '';
      const nota = proc['Nota_General'] || proc['nota_general'] || '';
      const isExpanded = this.expandedProc.has(cod);

      const card = document.createElement('div');
      card.className = 'accordion-item' + (isExpanded ? ' open' : '');
      card.style.marginBottom = '10px';

      const header = document.createElement('div');
      header.className = 'accordion-header';
      header.innerHTML = `
        <div style="flex:1;min-width:0">
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
            <span class="pill" style="font-family:var(--font-mono);font-size:12px">${cod}</span>
            <span class="accordion-header-title" style="font-size:14px">${escapeHtml(materia)}</span>
          </div>
          <div style="font-size:11px;color:var(--text-muted);margin-top:4px">${escapeHtml(area)}</div>
        </div>
        <div class="flex items-center gap-2" style="flex-shrink:0">
          ${afecta ? `<span class="pill pill-muted">${afecta}</span>` : ''}
          <svg class="accordion-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>
        </div>
      `;
      header.addEventListener('click', () => {
        if (this.expandedProc.has(cod)) {
          this.expandedProc.delete(cod);
        } else {
          this.expandedProc.add(cod);
        }
        card.classList.toggle('open');
        if (this.expandedProc.has(cod)) {
          this.renderProcDetail(card, proc);
        }
      });

      const body = document.createElement('div');
      body.className = 'accordion-body';
      body.id = `proc-body-${cod}`;
      // El cuerpo debe estar anclado a la tarjeta ANTES de renderizar el
      // detalle: renderProcDetail lo localiza con querySelector por su id.
      card.appendChild(header);
      card.appendChild(body);
      if (isExpanded) {
        this.renderProcDetail(card, proc);
      }

      list.appendChild(card);
    });
  },

  renderProcDetail(card, proc) {
    const cod = proc['Codigo_Proc'] || proc['codigo_proc'] || '';
    const body = card.querySelector(`#proc-body-${cod}`);
    if (!body || body.dataset.loaded) return;
    body.dataset.loaded = 'true';

    const nota = proc['Nota_General'] || proc['nota_general'] || '';
    const instrucciones = proc['Instrucciones_Anuales_Relacionadas'] || proc['instrucciones_anuales_relacionadas'] || '';

    let html = '';
    if (nota) {
      html += `<div style="font-size:13px;color:var(--text-secondary);margin-bottom:12px;line-height:1.6;padding:10px 12px;background:var(--bg-hover);border-radius:var(--radius-sm)"><strong>Nota general:</strong> ${escapeHtml(nota)}</div>`;
    }
    if (instrucciones) {
      html += `<div style="font-size:12px;color:var(--text-muted);margin-bottom:12px"><strong>Instrucciones relacionadas:</strong> ${escapeHtml(instrucciones)}</div>`;
    }

    const tabs = [];
    if (proc.asientos_modelo && proc.asientos_modelo.length > 0) tabs.push({ id: 'asientos', label: `Asientos Modelo (${proc.asientos_modelo.length})` });
    if (proc.notas_explicativas && proc.notas_explicativas.length > 0) tabs.push({ id: 'notas', label: `Notas (${proc.notas_explicativas.length})` });
    if (proc.documentos_respaldo && proc.documentos_respaldo.length > 0) tabs.push({ id: 'docs', label: `Documentos (${proc.documentos_respaldo.length})` });
    if (proc.variantes_condicionales && proc.variantes_condicionales.length > 0) tabs.push({ id: 'variantes', label: `Variantes (${proc.variantes_condicionales.length})` });

    if (tabs.length > 0) {
      html += `<div class="tabs-header" id="tabs-header-${cod}">`;
      tabs.forEach((t, i) => {
        html += `<button class="tab-btn ${i === 0 ? 'active' : ''}" data-tab="${t.id}" data-proc="${cod}">${t.label}</button>`;
      });
      html += `</div>`;
      html += `<div id="tabs-content-${cod}"></div>`;
    }

    const inner = document.createElement('div');
    inner.className = 'accordion-body-inner';
    inner.innerHTML = html;
    body.appendChild(inner);

    const tabHeader = body.querySelector(`#tabs-header-${cod}`);
    if (tabHeader) {
      tabHeader.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
          tabHeader.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          this.renderTabContent(body, proc, btn.dataset.tab);
        });
      });
      this.renderTabContent(body, proc, tabs[0].id);
    }
  },

  renderTabContent(body, proc, tabId) {
    const cod = proc['Codigo_Proc'] || proc['codigo_proc'] || '';
    const content = body.querySelector(`#tabs-content-${cod}`);
    if (!content) return;

    if (tabId === 'asientos') {
      let html = `<div style="overflow-x:auto"><table class="data-table" style="min-width:700px">
        <thead><tr>
          <th style="width:50px">N°</th>
          <th style="width:90px">Fase</th>
          <th style="width:100px">Movimiento</th>
          <th>Operación</th>
          <th style="width:160px">Debe</th>
          <th style="width:160px">Haber</th>
          <th style="width:60px">Obl.</th>
        </tr></thead><tbody>`;
      (proc.asientos_modelo || []).forEach(a => {
        const seq = a['Secuencia'] || a['secuencia'] || '';
        const fase = a['Fase'] || a['fase'] || '';
        const tipo = a['Tipo_Movimiento'] || a['tipo_movimiento'] || '';
        const desc = a['Descripcion_Operacion'] || a['descripcion_operacion'] || '';
        const debe = a['Cuenta_Debe'] || a['cuenta_debe'] || '';
        const haber = a['Cuenta_Haber'] || a['cuenta_haber'] || '';
        const oblig = a['Es_Obligatorio'] || a['es_obligatorio'] || '';
        const cond = a['Condicion'] || a['condicion'] || '';

        html += `<tr>`;
        html += `<td class="font-mono" style="font-weight:700;color:var(--accent-primary)">${seq}</td>`;
        html += `<td><span class="pill pill-muted">${escapeHtml(fase)}</span></td>`;
        html += `<td><span class="pill pill-muted">${escapeHtml(tipo)}</span></td>`;
        html += `<td>${escapeHtml(desc)}${cond ? `<div style="font-size:11px;color:var(--text-muted);margin-top:2px">Cond: ${escapeHtml(cond)}</div>` : ''}</td>`;
        html += `<td><div class="flex gap-2" style="flex-wrap:wrap">${this.renderAccountPills(debe, 'municipal')}</div></td>`;
        html += `<td><div class="flex gap-2" style="flex-wrap:wrap">${this.renderAccountPills(haber, 'municipal')}</div></td>`;
        html += `<td>${oblig === 'SI' ? '<span style="color:var(--success);font-weight:700">Sí</span>' : '<span style="color:var(--text-muted)">No</span>'}</td>`;
        html += `</tr>`;
      });
      html += `</tbody></table></div>`;
      content.innerHTML = html;
      this.attachPillHandlers(content, 'municipal');
    }

    else if (tabId === 'notas') {
      let html = `<div style="display:flex;flex-direction:column;gap:8px">`;
      (proc.notas_explicativas || []).forEach(n => {
        const num = n['Numero_Nota'] || n['numero_nota'] || '';
        const tipo = n['Tipo_Nota'] || n['tipo_nota'] || '';
        const texto = n['Texto_Nota'] || n['texto_nota'] || '';
        const aplica = n['Aplica_A'] || n['aplica_a'] || '';
        const tipoColor = tipo === 'RESTRICTIVO' ? 'var(--danger)' : 'var(--info)';
        html += `<div class="card" style="padding:12px 14px">
          <div style="display:flex;align-items:center;gap:8px;margin-bottom:4px">
            <span class="pill" style="background:${tipoColor};color:#fff;border-color:${tipoColor}">${tipo}</span>
            <span style="font-size:12px;color:var(--text-muted)">Nota ${num}${aplica ? ` · Aplica: ${aplica}` : ''}</span>
          </div>
          <div style="font-size:13px;line-height:1.6">${escapeHtml(texto)}</div>
        </div>`;
      });
      html += `</div>`;
      content.innerHTML = html;
    }

    else if (tabId === 'docs') {
      let html = `<div style="overflow-x:auto"><table class="data-table">
        <thead><tr><th>Documento</th><th>Obligatoriedad</th><th>Momento</th></tr></thead><tbody>`;
      (proc.documentos_respaldo || []).forEach(d => {
        const doc = d['Documento'] || d['documento'] || '';
        const obl = d['Obligatoriedad'] || d['obligatoriedad'] || '';
        const momento = d['Momento'] || d['momento'] || '';
        html += `<tr><td>${escapeHtml(doc)}</td><td><span class="pill pill-muted">${obl}</span></td><td><span class="pill pill-muted">${momento}</span></td></tr>`;
      });
      html += `</tbody></table></div>`;
      content.innerHTML = html;
    }

    else if (tabId === 'variantes') {
      let html = `<div style="overflow-x:auto"><table class="data-table">
        <thead><tr><th>Variable</th><th>Condición</th><th>Asientos</th><th>Diferencia</th></tr></thead><tbody>`;
      (proc.variantes_condicionales || []).forEach(v => {
        const variable = v['Variable'] || v['variable'] || '';
        const cond = v['Condicion'] || v['condicion'] || '';
        const asiento = v['Asiento_Aplica'] || v['asiento_aplica'] || '';
        const dif = v['Diferencia_vs_Alternativa'] || v['diferencia_vs_alternativa'] || '';
        html += `<tr><td>${escapeHtml(variable)}</td><td><span class="pill pill-muted">${escapeHtml(cond)}</span></td><td class="font-mono">${escapeHtml(asiento)}</td><td>${escapeHtml(dif)}</td></tr>`;
      });
      html += `</tbody></table></div>`;
      content.innerHTML = html;
    }
  },

  renderAccountPills(accountCodes, sector) {
    return renderCuentaPillsHTML(accountCodes, sector);
  },

  attachPillHandlers(container, sector) {
    attachCuentaPillHandlers(container, sector);
  }
};
