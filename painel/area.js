(() => {
  const { L, ORDEM, P, where } = window.pnU;
  const { state, tip, msg, legend, lineChart } = window.pnC;
  const fM = L.format(',.2f'), sg = L.format('+,.2f'), sp = L.format('+.1f');
  const conv = ({ answer }) => {
    if (!answer || !Array.isArray(answer.rows)) throw new Error('Arquivo sem linhas');
    const c = answer.columns;
    return { columns: c, data: answer.rows.map((r) => Object.fromEntries(c.map((k, i) => [k, r[i]]))), meta: answer.meta };
  };
  ['area', 'area_borda'].forEach((id) => dash.loader(id, { description: 'Converte as linhas do arquivo (listas) em registros pelas colunas.', fn: conv }));
  // a fonte de área também segue o filtro de pontos de borda
  const src = () => (dash.params().borda === 'com' ? 'area_borda' : 'area');
  const dat = () => dash.data(src());
  const ok = (el) => {
    const g = dat();
    if (g.status === 'error') { msg(el, 'Não foi possível carregar os dados deste gráfico.'); return false; }
    if (g.status !== 'ok') { el.textContent = '—'; return false; }
    return true;
  };
  const calcA = () => dash.params().calculo_area || 'Novo cálculo';
  const base = () => { const p = P(); return dat().data.filter((r) => r.colecao === p.colecao && r.nivel === p.nivel && r.regiao === p.regiao && r.calculo === calcA()); };
  const anos = (rows) => [...new Set(rows.map((r) => +r.ano))].sort((a, b) => a - b);
  const anoSel = (rows) => { const a = anos(rows); const v = +dash.params().ano_area; return a.includes(v) ? v : a.includes(2015) ? 2015 : a[a.length - 1]; };
  const classes = (rows) => [...new Set(rows.map((r) => r.classe))].sort((a, b) => (ORDEM.indexOf(a) + 999 * (ORDEM.indexOf(a) < 0)) - (ORDEM.indexOf(b) + 999 * (ORDEM.indexOf(b) < 0)));
  const classeSel = (rows) => {
    const c = classes(rows); const v = dash.params().classe_area;
    if (c.includes(v)) return v;
    return ['Pastagem', 'Agropecuária'].find((k) => c.includes(k)) || c[0];
  };

  dash.draw('ar-calculo', (sel) => {
    sel.value = calcA();
    sel.onchange = () => dash.setParams({ calculo_area: sel.value });
  });
  dash.draw('ar-classe', (sel) => {
    if (dat().status !== 'ok') return;
    const rows = base(); const c = classes(rows);
    sel.replaceChildren(...c.map((k) => new Option(k)));
    sel.value = classeSel(rows) || '';
    sel.onchange = () => dash.setParams({ classe_area: sel.value });
  });
  dash.draw('ar-ano', (sel) => {
    if (dat().status !== 'ok') return;
    const rows = base(); const a = anos(rows);
    sel.replaceChildren(...a.map((k) => new Option(String(k))));
    sel.value = String(anoSel(rows) || '');
    sel.onchange = () => dash.setParams({ ano_area: +sel.value });
  });

  const linha = () => {
    if (dat().status !== 'ok') return null;
    const rows = base(); const y = anoSel(rows), c = classeSel(rows);
    return rows.find((r) => +r.ano === y && r.classe === c) || null;
  };
  const marca = (el, r, campo, txt, pre, pos) => {
    el.replaceChildren();
    if (pre) el.append(pre);
    const s = document.createElement('span');
    s.dataset.source = src(); s.dataset.field = campo; s.textContent = txt;
    s.dataset.where = where({ colecao: r.colecao, ano: r.ano, calculo: r.calculo, nivel: r.nivel, regiao: r.regiao, classe: r.classe });
    el.append(s); if (pos) el.append(pos);
  };
  const vazio = (el) => { el.textContent = '—'; };
  dash.draw('ar-t-mapa', (el) => { const r = linha(); if (!r) return vazio(el); marca(el, r, 'area_mapa', fM(r.area_mapa) + ' Mha'); });
  dash.draw('ar-t-mapa-s', (el) => { const r = linha(); if (!r) return vazio(el); el.textContent = r.classe + ', ' + r.ano + ' (' + L.format(',d')(r.pontos_mapa) + ' pontos)'; });
  dash.draw('ar-t-est', (el) => { const r = linha(); if (!r) return vazio(el); marca(el, r, 'area_estimada', fM(r.area_estimada) + ' Mha'); });
  dash.draw('ar-t-est-s', (el) => { const r = linha(); if (!r) return vazio(el); marca(el, r, 'margem_area', '± ' + fM(r.margem_area) + ' Mha', '', ' (95%)'); });
  dash.draw('ar-t-dif', (el) => { const r = linha(); if (!r) return vazio(el); marca(el, r, 'diferenca', sg(r.diferenca) + ' Mha'); });
  dash.draw('ar-t-dif-s', (el) => {
    const r = linha(); if (!r) return vazio(el);
    const fora = Math.abs(r.diferenca) > r.margem_area;
    marca(el, r, 'diferenca_pct', r.diferenca_pct === null ? '—' : sp(r.diferenca_pct) + '%', '', fora ? ' da área estimada; fora da margem' : ' da área estimada; dentro da margem');
  });

  dash.draw('g-ar-serie', (el) => {
    el.replaceChildren();
    if (!ok(el)) return;
    const rows = base(); const c = classeSel(rows);
    const r = rows.filter((q) => q.classe === c).sort((a, b) => a.ano - b.ano);
    if (!r.length) { msg(el, 'Sem dados para esta seleção.'); return; }
    legend(el, [{ label: 'Área mapeada', color: 'var(--cds-chart-muted)', cls: 'ln' }, { label: 'Área estimada (faixa: 95%)', color: dash.colors[0], cls: 'ln' }]);
    const box = document.createElement('div'); box.style.position = 'relative'; el.append(box);
    lineChart(box, { label: 'Área mapeada e estimada de ' + c + ' por ano', height: 260, zero: true,
      series: [
        { name: 'Área mapeada', color: 'var(--cds-chart-muted)', dash: true, pts: r.map((q) => ({ x: +q.ano, y: +q.area_mapa, q })) },
        { name: 'Área estimada', color: dash.colors[0], band: true, pts: r.map((q) => ({ x: +q.ano, y: +q.area_estimada, lo: Math.max(0, q.area_estimada - q.margem_area), hi: +q.area_estimada + +q.margem_area, q })) }
      ],
      fmt: (p) => fM(p.y) + ' Mha' + (p.lo !== undefined ? ' ± ' + fM(p.q.margem_area) : '') });
  });

  dash.draw('g-ar-classes', (el) => {
    el.replaceChildren();
    if (!ok(el)) return;
    const rows = base(); const y = anoSel(rows); const sel = classeSel(rows);
    const d = rows.filter((q) => +q.ano === y && (q.area_mapa > 0.005 || q.area_estimada > 0.005)).sort((a, b) => b.diferenca - a.diferenca);
    if (!d.length) { msg(el, 'Sem dados para esta seleção.'); return; }
    legend(el, [{ label: 'Mapa maior que a estimativa', color: dash.colors[0] }, { label: 'Mapa menor que a estimativa', color: dash.colors[1] }, { label: 'Margem de 95% da área estimada', color: 'var(--cds-chart-reference)', cls: 'ln' }]);
    const W = el.clientWidth, grp = 24, m = { t: 4, r: 56, b: 24, l: Math.min(220, Math.max(120, W * 0.38)) };
    const H = m.t + m.b + d.length * grp;
    const ext = d3.max(d, (q) => Math.max(Math.abs(q.diferenca), q.margem_area)) || 1;
    const x = d3.scaleLinear().domain([-ext, ext]).nice().range([m.l + 48, W - m.r]);
    const yb = d3.scaleBand().domain(d.map((q) => q.classe)).range([m.t, H - m.b]).paddingInner(0.3);
    const box = document.createElement('div'); box.style.position = 'relative'; el.append(box);
    const svg = d3.select(box).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Área mapeada menos área estimada, por classe, em ' + y);
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(Math.max(3, Math.floor((W - m.l) / 70))).tickFormat(L.format('+~f')).tickSize(-(H - m.t - m.b)))
      .call((g) => g.select('.domain').remove()).call((g) => g.selectAll('.tick line').attr('stroke-opacity', 0.5));
    svg.append('line').attr('x1', x(0)).attr('x2', x(0)).attr('y1', m.t).attr('y2', H - m.b).style('stroke', 'var(--cds-chart-baseline)');
    const T = tip(box);
    d.forEach((q) => {
      const yy = yb(q.classe), bh = yb.bandwidth();
      const t = svg.append('text').attr('x', m.l - 8).attr('y', yy + bh / 2).attr('dy', '0.32em').attr('text-anchor', 'end').text(q.classe)
        .style('font-weight', q.classe === sel ? 600 : null);
      let s = q.classe; while (t.node().getComputedTextLength() > m.l - 22 && s.length > 4) { s = s.slice(0, -2); t.text(s + '…'); }
      const x0 = x(Math.min(0, q.diferenca)), x1 = x(Math.max(0, q.diferenca));
      svg.append('rect').attr('x', x0).attr('y', yy).attr('width', Math.max(1, x1 - x0)).attr('height', bh).attr('rx', 2).style('fill', q.diferenca >= 0 ? dash.colors[0] : dash.colors[1]);
      svg.append('line').attr('x1', x(-q.margem_area)).attr('x2', x(q.margem_area)).attr('y1', yy + bh / 2).attr('y2', yy + bh / 2).style('stroke', 'var(--cds-chart-reference)').style('stroke-width', 1.5);
      [-1, 1].forEach((k) => svg.append('line').attr('x1', x(k * q.margem_area)).attr('x2', x(k * q.margem_area)).attr('y1', yy + 2).attr('y2', yy + bh - 2).style('stroke', 'var(--cds-chart-reference)').style('stroke-width', 1.5));
      const tx = q.diferenca >= 0 ? x(Math.max(q.diferenca, q.margem_area)) + 4 : x(Math.min(q.diferenca, -q.margem_area)) - 4;
      svg.append('text').attr('x', tx).attr('y', yy + bh / 2).attr('dy', '0.32em').attr('text-anchor', q.diferenca >= 0 ? 'start' : 'end').text(sg(q.diferenca));
      svg.append('rect').attr('x', m.l).attr('y', yy).attr('width', Math.max(0, W - m.l)).attr('height', bh).style('fill', 'transparent').style('cursor', 'pointer')
        .on('mousemove', (ev) => T.show(ev, q.classe + ' — ' + y, [['Área mapeada', fM(q.area_mapa) + ' Mha'], ['Área estimada', fM(q.area_estimada) + ' ± ' + fM(q.margem_area) + ' Mha'], ['Mapa − estimada', sg(q.diferenca) + ' Mha' + (q.diferenca_pct === null ? '' : ' (' + sp(q.diferenca_pct) + '%)')]]))
        .on('mouseleave', () => T.hide())
        .on('click', () => dash.setParams({ classe_area: q.classe }));
    });
  });
})();
