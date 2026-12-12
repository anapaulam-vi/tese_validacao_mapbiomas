(() => {
  const { L, f1, f2, COR, COLS, P, where } = window.pnU;
  const { state, tip, msg, legend, lineChart } = window.pnC;
  const per = () => dash.params().periodo || 'Série completa';
  const fM = L.format(',.1f');

  dash.loader('alternacao', { description: 'Converte as linhas do arquivo (listas) em registros pelas colunas.', fn: ({ answer }) => {
    if (!answer || !Array.isArray(answer.rows)) throw new Error('Arquivo sem linhas');
    const c = answer.columns; return { columns: c, data: answer.rows.map((r) => Object.fromEntries(c.map((k, i) => [k, r[i]]))), meta: answer.meta };
  } });
  dash.loader('alternacao_transicoes', { description: 'Converte as linhas do arquivo (listas) em registros pelas colunas.', fn: ({ answer }) => {
    if (!answer || !Array.isArray(answer.rows)) throw new Error('Arquivo sem linhas');
    const c = answer.columns; return { columns: c, data: answer.rows.map((r) => Object.fromEntries(c.map((k, i) => [k, r[i]]))), meta: answer.meta };
  } });
  dash.loader('alternacao_anuais', { description: 'Converte as linhas do arquivo (listas) em registros pelas colunas.', fn: ({ answer }) => {
    if (!answer || !Array.isArray(answer.rows)) throw new Error('Arquivo sem linhas');
    const c = answer.columns; return { columns: c, data: answer.rows.map((r) => Object.fromEntries(c.map((k, i) => [k, r[i]]))), meta: answer.meta };
  } });

  const syncP = () => document.querySelectorAll('[data-periodo]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.periodo === per())));
  document.querySelectorAll('[data-periodo]').forEach((b) => b.addEventListener('click', () => { dash.setParams({ periodo: b.dataset.periodo }); syncP(); }));
  dash.onData(syncP);

  const linha = (serie) => {
    const g = window.pnData('alternacao'); if (g.status !== 'ok') return null;
    const p = P();
    return g.data.find((r) => r.colecao === p.colecao && r.nivel === p.nivel && r.regiao === p.regiao && r.periodo === per() && r.serie === serie) || null;
  };
  const marca = (el, r, campo, txt, pre, pos) => {
    el.replaceChildren();
    if (pre) el.append(pre);
    const s = document.createElement(el.tagName === 'P' ? 'b' : 'span');
    s.dataset.source = window.pnD('alternacao'); s.dataset.field = campo; s.textContent = txt;
    s.dataset.where = where({ colecao: r.colecao, periodo: r.periodo, nivel: r.nivel, regiao: r.regiao, serie: r.serie });
    el.append(s); if (pos) el.append(pos);
  };
  const vazio = (el) => { el.textContent = '—'; };
  dash.draw('a-mapa', (el) => { const r = linha('Mapa'); if (!r) return vazio(el); marca(el, r, 'alternacao', fM(r.alternacao) + ' Mha'); });
  dash.draw('a-mapa-p', (el) => { const r = linha('Mapa'); if (!r) return vazio(el); marca(el, r, 'parcela_alternacao', f1(r.parcela_alternacao) + '%', '', ' da mudança total (' + r.anos + ')'); });
  dash.draw('a-ref', (el) => { const r = linha('Referência'); if (!r) return vazio(el); marca(el, r, 'alternacao', fM(r.alternacao) + ' Mha'); });
  dash.draw('a-ref-p', (el) => { const r = linha('Referência'); if (!r) return vazio(el); marca(el, r, 'parcela_alternacao', f1(r.parcela_alternacao) + '%', '', ' da mudança total'); });
  dash.draw('a-razao', (el) => { const r = linha('Mapa'); if (!r || r.razao_mapa_referencia === null) return vazio(el); marca(el, r, 'razao_mapa_referencia', f1(r.razao_mapa_referencia)); });

  const CMP = [['quantidade', 'Quantidade', () => dash.colors[1]], ['alocacao', 'Alocação', () => dash.colors[2]], ['alternacao', 'Alternação', () => dash.colors[0]]];

  dash.draw('g-alt-colecoes', (el) => {
    el.replaceChildren();
    if (!state(el, ['alternacao'])) return;
    const p = P();
    const rows = window.pnData('alternacao').data.filter((r) => r.nivel === p.nivel && r.regiao === p.regiao && r.periodo === per());
    const cols = COLS.slice().reverse().filter((c) => rows.some((r) => r.colecao === c));
    if (!cols.length) { msg(el, 'Sem dados para esta seleção.'); return; }
    legend(el, CMP.map(([, l, c]) => ({ label: l, color: c() })));
    const W = el.clientWidth, grp = 30, m = { t: 4, r: 52, b: 24, l: 96 };
    const H = m.t + m.b + cols.length * grp;
    const max = d3.max(rows, (r) => +r.mudanca_total) || 1;
    const x = d3.scaleLinear().domain([0, max]).nice().range([m.l, W - m.r]);
    const y = d3.scaleBand().domain(cols).range([m.t, H - m.b]).paddingInner(0.25);
    const box = document.createElement('div'); box.style.position = 'relative'; el.append(box);
    const svg = d3.select(box).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Mudança total por coleção');
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(Math.max(3, Math.floor((W - m.l) / 70))).tickFormat(L.format(',d')).tickSize(-(H - m.t - m.b)))
      .call((g) => g.select('.domain').remove()).call((g) => g.selectAll('.tick line').attr('stroke-opacity', 0.5));
    const T = tip(box);
    cols.forEach((c) => {
      svg.append('text').attr('x', m.l - 8).attr('y', y(c) + y.bandwidth() / 2).attr('dy', '0.32em').attr('text-anchor', 'end').text(c.replace('Coleção ', 'C'))
        .style('font-weight', c === p.colecao ? 600 : null).style('fill', c === p.colecao ? 'var(--color-fg)' : null);
      ['Mapa', 'Referência'].forEach((s, i) => {
        const r = rows.find((q) => q.colecao === c && q.serie === s); if (!r) return;
        const bh = (y.bandwidth() - 2) / 2, yy = y(c) + i * (bh + 2);
        let a = 0;
        CMP.forEach(([k, , col]) => { const v = +r[k]; svg.append('rect').attr('x', x(a)).attr('y', yy).attr('width', Math.max(0, x(a + v) - x(a) - (v > 0 ? 1 : 0))).attr('height', bh).style('fill', col()).style('opacity', s === 'Mapa' ? 1 : 0.55); a += v; });
        if (i === 0 || W > 420) svg.append('text').attr('x', x(a) + 4).attr('y', yy + bh / 2).attr('dy', '0.32em').text((s === 'Mapa' ? '' : 'ref. ') + L.format(',d')(Math.round(a)));
        svg.append('rect').attr('x', m.l).attr('y', yy).attr('width', Math.max(0, W - m.l)).attr('height', bh).style('fill', 'transparent')
          .on('mousemove', (ev) => T.show(ev, c + ' — ' + s + ' (' + r.anos + ')', [['Quantidade', fM(r.quantidade) + ' Mha'], ['Alocação', fM(r.alocacao) + ' Mha'], ['Alternação', fM(r.alternacao) + ' Mha'], ['Alternação na mudança total', f1(r.parcela_alternacao) + '%']]))
          .on('mouseleave', () => T.hide());
      });
    });
  });

  dash.draw('g-alt-transicoes', (el) => {
    el.replaceChildren();
    if (!state(el, ['alternacao_transicoes'])) return;
    const p = P();
    const rows = window.pnData('alternacao_transicoes').data.filter((r) => r.colecao === p.colecao && r.nivel === p.nivel && r.regiao === p.regiao);
    // transição sem direção: A↔B soma A→B e B→A
    const key = (r) => [r.de, r.para].sort().join(' ↔ ');
    const agg = d3.rollup(rows, (v) => ({ Mapa: d3.sum(v.filter((r) => r.serie === 'Mapa'), (r) => r.alternacao), 'Referência': d3.sum(v.filter((r) => r.serie === 'Referência'), (r) => r.alternacao) }), key);
    const dat = [...agg].map(([k, v]) => ({ k, ...v })).sort((a, b) => b.Mapa - a.Mapa).slice(0, 10);
    if (!dat.length) { msg(el, 'Sem dados para esta seleção.'); return; }
    legend(el, [{ label: 'Mapa', color: dash.colors[0] }, { label: 'Referência', color: 'var(--cds-chart-muted)' }]);
    const W = el.clientWidth, grp = 34, m = { t: 4, r: 48, b: 24, l: Math.min(230, Math.max(130, W * 0.42)) };
    const H = m.t + m.b + dat.length * grp;
    const x = d3.scaleLinear().domain([0, d3.max(dat, (d) => Math.max(d.Mapa, d['Referência'])) || 1]).nice().range([m.l, W - m.r]);
    const y = d3.scaleBand().domain(dat.map((d) => d.k)).range([m.t, H - m.b]).paddingInner(0.3);
    const box = document.createElement('div'); box.style.position = 'relative'; el.append(box);
    const svg = d3.select(box).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Alternação por transição');
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(Math.max(3, Math.floor((W - m.l) / 70))).tickFormat(L.format(',d')).tickSize(-(H - m.t - m.b)))
      .call((g) => g.select('.domain').remove()).call((g) => g.selectAll('.tick line').attr('stroke-opacity', 0.5));
    const T = tip(box);
    dat.forEach((d) => {
      const t = svg.append('text').attr('x', m.l - 8).attr('y', y(d.k) + y.bandwidth() / 2).attr('dy', '0.32em').attr('text-anchor', 'end').text(d.k);
      let s = d.k; while (t.node().getComputedTextLength() > m.l - 12 && s.length > 4) { s = s.slice(0, -2); t.text(s + '…'); }
      const bh = (y.bandwidth() - 2) / 2;
      [['Mapa', dash.colors[0]], ['Referência', 'var(--cds-chart-muted)']].forEach(([s2, c], i) => {
        const yy = y(d.k) + i * (bh + 2);
        svg.append('rect').attr('x', x(0)).attr('y', yy).attr('width', Math.max(0, x(d[s2]) - x(0))).attr('height', bh).attr('rx', 2).style('fill', c);
        if (i === 0) svg.append('text').attr('x', x(d[s2]) + 4).attr('y', yy + bh / 2).attr('dy', '0.32em').text(fM(d[s2]));
      });
      svg.append('rect').attr('x', m.l).attr('y', y(d.k)).attr('width', Math.max(0, W - m.l)).attr('height', y.bandwidth()).style('fill', 'transparent')
        .on('mousemove', (ev) => T.show(ev, d.k, [['Mapa', fM(d.Mapa) + ' Mha'], ['Referência', fM(d['Referência']) + ' Mha'], ['Mapa ÷ referência', d['Referência'] > 0 ? f1(d.Mapa / d['Referência']) : '—']]))
        .on('mouseleave', () => T.hide());
    });
  });

  dash.draw('g-alt-anual', (el) => {
    el.replaceChildren();
    if (!state(el, ['alternacao_anuais'])) return;
    const p = P();
    const rows = window.pnData('alternacao_anuais').data.filter((r) => r.colecao === p.colecao && r.nivel === p.nivel && r.regiao === p.regiao).sort((a, b) => a.fim - b.fim);
    const S = [['falso_alarme', 'Falso alarme', dash.colors[0]], ['mudanca_omitida', 'Mudança omitida', dash.colors[1]], ['acerto_mudanca', 'Acerto de mudança', dash.colors[2]], ['mudanca_errada', 'Mudança errada', dash.colors[3]]];
    legend(el, S.map(([, l, c]) => ({ label: l, color: c, cls: 'ln' })));
    const box = document.createElement('div'); box.style.position = 'relative'; el.append(box);
    lineChart(box, { label: 'Componentes da mudança por par de anos', height: 240, zero: true,
      series: S.map(([k, l, c]) => ({ name: l, color: c, pts: rows.map((r) => ({ x: +r.fim, y: +r[k], r })) })),
      fmt: (q) => L.format('.2f')(q.y) + '% (' + q.r.inicio + '–' + q.r.fim + ')' });
  });

  dash.draw('g-alt-acuracia', (el) => {
    el.replaceChildren();
    if (!state(el, ['acuracia', 'alternacao'])) return;
    const p = P(); const pr = per();
    const acc = window.pnData('acuracia').data.filter((r) => r.nivel === p.nivel && r.regiao === p.regiao && r.calculo === 'Novo cálculo' && (pr === 'Série completa' || +r.ano <= 2017));
    const alt = window.pnData('alternacao').data.filter((r) => r.nivel === p.nivel && r.regiao === p.regiao && r.periodo === pr && r.serie === 'Mapa');
    const dat = COLS.map((c) => { const a = acc.filter((r) => r.colecao === c); const b = alt.find((r) => r.colecao === c);
      return a.length && b ? { c, x: d3.mean(a, (r) => +r.acuracia), y: +b.alternacao } : null; }).filter(Boolean);
    if (!dat.length) { msg(el, 'Sem dados para esta seleção.'); return; }
    const W = el.clientWidth, H = 280, m = { t: 12, r: 16, b: 34, l: 52 };
    const xe = d3.extent(dat, (d) => d.x), ye = d3.extent(dat, (d) => d.y);
    const x = d3.scaleLinear().domain([xe[0] - 0.3, xe[1] + 0.3]).nice().range([m.l, W - m.r]);
    const y = d3.scaleLinear().domain([0, ye[1] * 1.1]).nice().range([H - m.b, m.t]);
    const box = document.createElement('div'); box.style.position = 'relative'; el.append(box);
    const svg = d3.select(box).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Acurácia média e Alternação do mapa por coleção');
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(Math.max(3, Math.floor((W - m.l) / 70))).tickFormat((v) => L.format('~f')(v) + '%').tickSize(-(H - m.t - m.b))).call((g) => g.select('.domain').remove()).call((g) => g.selectAll('.tick line').attr('stroke-opacity', 0.5));
    svg.append('g').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(L.format(',d')).tickSize(-(W - m.l - m.r))).call((g) => g.select('.domain').remove()).call((g) => g.selectAll('.tick line').attr('stroke-opacity', 0.5));
    svg.append('text').attr('x', W - m.r).attr('y', H - 4).attr('text-anchor', 'end').text('acurácia média');
    svg.append('text').attr('x', m.l).attr('y', m.t - 2).text('Alternação do mapa (Mha)');
    const T = tip(box);
    dat.forEach((d) => {
      const on = d.c === p.colecao;
      svg.append('circle').attr('cx', x(d.x)).attr('cy', y(d.y)).attr('r', on ? 7 : 5).style('fill', dash.colors[0]).style('opacity', on ? 1 : 0.6).style('stroke', 'var(--color-panel)').style('stroke-width', 2)
        .on('mousemove', (ev) => T.show(ev, d.c, [['Acurácia média', f2(d.x) + '%'], ['Alternação do mapa', fM(d.y) + ' Mha']])).on('mouseleave', () => T.hide());
      svg.append('text').attr('x', x(d.x) + 8).attr('y', y(d.y)).attr('dy', '0.32em').text(d.c.replace('Coleção ', 'C')).style('pointer-events', 'none');
    });
  });
})();
