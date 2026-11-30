window.Home = {
  render(container) {
    container.innerHTML = `
      <div class="home-hero">
        <div class="hero-badge">Resolución N°1 de 2026 · Contraloría General de la República de Chile</div>
        <h1>CuentaClara</h1>
        <p class="hero-tagline">Consultor interactivo de la <strong>normativa contable del Sector Público y Municipal de Chile</strong>:
        texto oficial trazable, explicaciones de estudio, planes de cuentas, clasificador presupuestario
        y procedimientos con asientos modelo.</p>
        <div class="hero-chips">
          <span class="hero-chip">Aplicación obligatoria desde el 1 de enero de 2027</span>
          <span class="hero-chip">Funciona sin conexión</span>
          <span class="hero-chip">Explicaciones trazadas al texto oficial</span>
        </div>
        <div class="hero-stats">
          <div class="hero-stat"><span class="hero-stat-num">6</span><span class="hero-stat-label">módulos de consulta</span></div>
          <div class="hero-stat"><span class="hero-stat-num">3.005</span><span class="hero-stat-label">unidades normativas</span></div>
          <div class="hero-stat"><span class="hero-stat-num">2.648</span><span class="hero-stat-label">cuentas en ambos planes</span></div>
          <div class="hero-stat"><span class="hero-stat-num">120</span><span class="hero-stat-label">definiciones de glosario</span></div>
        </div>
      </div>
      <div class="modules-grid" id="modules-grid"></div>
    `;
    const grid = container.querySelector('#modules-grid');
    const modules = [
      { key: 'normativa', title: 'Normativa', desc: 'Consulta guiada por materias con explicaciones detalladas, lector oficial jerárquico en todo el documento, buscador y referencias enlazadas.', icon: 'book-open' },
      { key: 'clasificador', title: 'Clasificador Presupuestario', desc: 'Ingresos y Gastos según Decreto 854. Vista en árbol jerárquico e índice plano con búsqueda.', icon: 'layers' },
      { key: 'plan-municipal', title: 'Plan de Cuentas Municipal', desc: 'Estructura completa: Títulos, Grupos, Subgrupos y 5 niveles de desagregación (hasta 13 dígitos).', icon: 'grid' },
      { key: 'plan-publico', title: 'Plan de Cuentas Público', desc: 'Estructura: Títulos, Grupos, Subgrupos y 3 niveles de desagregación (hasta 9 dígitos).', icon: 'grid' },
      { key: 'procedimientos-municipal', title: 'Procedimientos Contables Municipal', desc: 'Fichas de procedimientos con asientos modelo, notas, documentos de respaldo y variantes condicionales.', icon: 'file-text' },
      { key: 'procedimientos-publico', title: 'Procedimientos Contables Público', desc: 'Fichas de procedimientos para el Sector Público con navegación cruzada al Plan de Cuentas.', icon: 'file-text' }
    ];

    modules.forEach(m => {
      const card = document.createElement('a');
      card.className = 'module-card';
      card.href = `#/${m.key}`;
      card.dataset.moduleId = m.key;
      card.setAttribute('aria-label', `Abrir ${m.title}`);
      card.innerHTML = `
        <div class="module-icon">${ICONS[m.icon] || ICONS.home}</div>
        <div class="module-title">${m.title}</div>
        <div class="module-desc">${m.desc}</div>
      `;
      card.addEventListener('keydown', event => {
        if (event.key === ' ') {
          event.preventDefault();
          navigateTo(m.key);
        }
      });
      grid.appendChild(card);
    });
  }
};
