(() => {
  const { L, f1, f2, P, where } = window.pnU;
  const { tip, msg, legend, lineChart } = window.pnC;
  const conv = ({ answer }) => {
    if (!answer || !Array.isArray(answer.rows)) throw new Error('Arquivo sem linhas');
    const c = answer.columns;
    return { columns: c, data: answer.rows.map((r) => Object.fromEntries(c.map((k, i) => [k, r[i]]))), meta: answer.meta };
  };
  ['variancia', 'variancia_interpretes'].forEach((id) => dash.loader(id, { description: 'Converte as linhas do arquivo (listas) em registros pelas colunas.', fn: conv }));
  const bor = () => (dash.params().borda === 'com' ? 'com' : 'sem');
  const ok = (el, ids) => {
    for (const id of ids) {
      const g = dash.data(id);
      if (g.status === 'error') { msg(el, 'Não foi possível carregar os dados deste gráfico.'); return false; }
      if (g.status !== 'ok') { el.textContent = '—'; return false; }
    }
    return true;
  };
  const serie = () => dash.data('variancia').data.filter((r) => r.nivel === P().nivel && r.borda === bor()).sort((a, b) => a.ano - b.ano);
  const anoSel = () => { const v = +dash.params().ano_var; return v >= 1985 && v <= 2024 ? v : 2015; };
  const linha = () => (dash.data('variancia').status === 'ok' ? serie().find((r) => +r.ano === anoSel()) || null : null);

  dash.draw('v-ano', (sel) => {
    const anos = []; for (let a = 2024; a >= 1985; a--) anos.push(a);
    if (!sel.options.length) sel.replaceChildren(...anos.map((a) => new Option(String(a))));
    sel.value = String(anoSel());
    sel.onchange = () => dash.setParams({ ano_var: +sel.value });
  });

  const marca = (el, r, campo, txt, pos) => {
    el.replaceChildren();
    const s = document.createElement('span');
    s.dataset.source = 'variancia'; s.dataset.field = campo; s.textContent = txt;
    s.dataset.where = where({ nivel: r.nivel, borda: r.borda, ano: r.ano });
    el.append(s); if (pos) el.append(pos);
  };
  const vazio = (el) => { el.textContent = '—'; };
  dash.draw('v-t-pi', (el) => { const r = linha(); if (!r) return vazio(el); marca(el, r, 'parcela_interpretes', f1(r.parcela_interpretes) + '%'); });
  dash.draw('v-t-pi-s', (el) => { const r = linha(); if (!r) return vazio(el); el.textContent = 'da variância vem dos intérpretes em ' + r.ano; });
  dash.draw('v-t-ep', (el) => { const r = linha(); if (!r) return vazio(el); marca(el, r, 'ep_interpretes', f2(r.ep_interpretes)); });
  dash.draw('v-t-ep-s', (el) => { const r = linha(); if (!r) return vazio(el); marca(el, r, 'ep_amostragem', f2(r.ep_amostragem), ' na amostragem (erro-padrão, p.p.)'); });
  dash.draw('v-t-mg', (el) => { const r = linha(); if (!r) return vazio(el); marca(el, r, 'margem', '± ' + f2(r.margem)); });
  dash.draw('v-t-mg-s', (el) => { const r = linha(); if (!r) return vazio(el); marca(el, r, 'proporcao_acerto', f2(r.proporcao_acerto) + '%', ' de acerto das interpretações individuais'); });
  dash.draw('v-t-ne', (el) => { const r = linha(); if (!r) return vazio(el); marca(el, r, 'n_efetivo', f1(r.n_efetivo)); });
  dash.draw('v-t-ne-s', (el) => { const r = linha(); if (!r) return vazio(el); el.textContent = 'de ' + r.n_interpretes + ' intérpretes; ' + r.n_80pct + ' explicam 80% da componente'; });

  dash.draw('g-v-ep', (el) => {
    el.replaceChildren();
    if (!ok(el, ['variancia'])) return;
    const r = serie();
    const S = [['ep_interpretes', 'Intérpretes', dash.colors[0]], ['ep_amostragem', 'Amostragem', dash.colors[1]]];
    legend(el, S.map(([, l, c]) => ({ label: l, color: c, cls: 'ln' })));
    const box = document.createElement('div'); box.style.position = 'relative'; el.append(box);
    lineChart(box, { label: 'Erro-padrão das componentes de amostragem e dos intérpretes por ano', height: 240, zero: true,
      series: S.map(([k, l, c]) => ({ name: l, color: c, pts: r.map((q) => ({ x: +q.ano, y: +q[k], q })) })),
      fmt: (p) => f2(p.y) + ' p.p.' });
  });

  dash.draw('g-v-acerto', (el) => {
    el.replaceChildren();
    if (!ok(el, ['variancia'])) return;
    const r = serie();
    legend(el, [{ label: 'Proporção de acerto (faixa: IC 95%, amostragem e intérpretes)', color: dash.colors[0], cls: 'ln' }]);
    const box = document.createElement('div'); box.style.position = 'relative'; el.append(box);
    lineChart(box, { label: 'Proporção de acerto das interpretações individuais por ano', height: 240,
      series: [{ name: 'Acerto', color: dash.colors[0], band: true, pts: r.map((q) => ({ x: +q.ano, y: +q.proporcao_acerto, lo: +q.ic_inf, hi: +q.ic_sup, q })) }],
      fmt: (p) => f2(p.y) + '% (' + f2(p.lo) + '–' + f2(p.hi) + ')' });
  });

  dash.draw('g-v-top1', (el) => {
    el.replaceChildren();
    if (!ok(el, ['variancia'])) return;
    const r = serie();
    legend(el, [{ label: 'Intérprete de maior participação', color: dash.colors[0], cls: 'ln' }]);
    const box = document.createElement('div'); box.style.position = 'relative'; el.append(box);
    lineChart(box, { label: 'Participação do intérprete de maior participação na componente dos intérpretes, por ano', height: 220, zero: true, ymax: 100,
      series: [{ name: 'Maior participação', color: dash.colors[0], pts: r.map((q) => ({ x: +q.ano, y: +q.top1, q })) }],
      fmt: (p) => f1(p.y) + '% da componente' });
  });

  dash.draw('g-v-conc', (el) => {
    el.replaceChildren();
    if (!ok(el, ['variancia'])) return;
    const r = serie();
    const S = [['n_interpretes', 'Intérpretes no ano', 'var(--cds-chart-muted)'], ['n_efetivo', 'Número efetivo (1/HHI)', dash.colors[0]], ['n_80pct', 'Intérpretes com 80% da componente', dash.colors[1]]];
    legend(el, S.map(([, l, c]) => ({ label: l, color: c, cls: 'ln' })));
    const box = document.createElement('div'); box.style.position = 'relative'; el.append(box);
    lineChart(box, { label: 'Concentração da componente dos intérpretes por ano', height: 240, zero: true,
      series: S.map(([k, l, c]) => ({ name: l, color: c, dash: k === 'n_interpretes', pts: r.map((q) => ({ x: +q.ano, y: +q[k], q })) })),
      fmt: (p) => (Number.isInteger(+p.y) ? String(p.y) : f1(p.y)) });
  });

  dash.draw('g-v-interpretes', (el) => {
    el.replaceChildren();
    if (!ok(el, ['variancia_interpretes'])) return;
    const ano = anoSel();
    const d = dash.data('variancia_interpretes').data.filter((r) => r.nivel === P().nivel && r.borda === bor() && +r.ano === ano);
    if (!d.length) { msg(el, 'Sem dados para esta seleção.'); return; }
    legend(el, [{ label: 'Acerto acima dos demais', color: dash.colors[0] }, { label: 'Acerto abaixo dos demais', color: dash.colors[1] }]);
    const W = el.clientWidth, H = 260, m = { t: 10, r: 14, b: 34, l: 46 };
    const x = d3.scaleLinear().domain([0, (d3.max(d, (q) => +q.interpretacoes_pct) || 1) * 1.08]).nice().range([m.l, W - m.r]);
    const ye = d3.max(d, (q) => Math.abs(q.dif_colegas_pp)) || 1;
    const y = d3.scaleLinear().domain([-ye * 1.1, ye * 1.1]).nice().range([H - m.b, m.t]);
    const rr = d3.scaleSqrt().domain([0, d3.max(d, (q) => +q.participacao_pct) || 1]).range([3, 16]);
    const box = document.createElement('div'); box.style.position = 'relative'; el.append(box);
    const svg = d3.select(box).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Volume e acerto de cada intérprete em ' + ano);
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(5).tickFormat((v) => L.format('~f')(v) + '%').tickSize(-(H - m.t - m.b))).call((g) => g.select('.domain').remove()).call((g) => g.selectAll('.tick line').attr('stroke-opacity', 0.5));
    svg.append('g').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(L.format('+~f')).tickSize(-(W - m.l - m.r))).call((g) => g.select('.domain').remove()).call((g) => g.selectAll('.tick line').attr('stroke-opacity', 0.5));
    svg.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y(0)).attr('y2', y(0)).style('stroke', 'var(--cds-chart-baseline)');
    svg.append('text').attr('x', W - m.r).attr('y', H - 4).attr('text-anchor', 'end').text('interpretações do ano');
    svg.append('text').attr('x', m.l).attr('y', m.t - 2).text('acerto − demais (p.p.)');
    const T = tip(box);
    d.slice().sort((a, b) => b.participacao_pct - a.participacao_pct).forEach((q) => {
      svg.append('circle').attr('cx', x(q.interpretacoes_pct)).attr('cy', y(q.dif_colegas_pp)).attr('r', rr(q.participacao_pct))
        .style('fill', q.dif_colegas_pp >= 0 ? dash.colors[0] : dash.colors[1]).style('opacity', 0.75).style('stroke', 'var(--color-panel)').style('stroke-width', 1.5)
        .on('mousemove', (ev) => T.show(ev, 'Intérprete (anônimo), ' + ano, [['Interpretações do ano', f1(q.interpretacoes_pct) + '%'], ['Acerto', f1(q.acuracia_pct) + '%'], ['Acerto − demais', L.format('+.1f')(q.dif_colegas_pp) + ' p.p.'], ['Participação na componente', f1(q.participacao_pct) + '%']]))
        .on('mouseleave', () => T.hide());
    });
  });
})();
