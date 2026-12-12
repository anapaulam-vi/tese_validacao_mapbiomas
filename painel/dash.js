// Camada mínima que substitui o ambiente de painéis do Claude, para o painel rodar como página estática
// (GitHub Pages ou servidor local). Implementa só o que o painel usa: loader, calc, data, draw, params,
// setParams, onData e colors. Os dados ficam em dados/<id>.json ({columns, rows, meta}).
(() => {
  const loaders = {}, calcs = {}, draws = {}, cbs = [], store = {};
  let params = {};
  try { params = JSON.parse(decodeURIComponent(location.hash.slice(1)) || '{}'); } catch (e) { params = {}; }
  const colors = ['#2a6fdb', '#d9822b', '#2e9e6b', '#b5478f', '#7a5cc7', '#c94c4c'];
  let fila = false;
  const agenda = () => { if (fila) return; fila = true; requestAnimationFrame(() => { fila = false; render(); }); };
  function render() {
    for (const [nome, fn] of Object.entries(draws)) {
      document.querySelectorAll('[data-draw="' + nome + '"]').forEach((el) => { try { fn(el); } catch (e) { console.error(nome, e); } });
    }
    cbs.forEach((f) => { try { f(); } catch (e) { console.error(e); } });
  }
  function carrega(id) {
    if (store[id]) return store[id];
    store[id] = { status: 'loading', data: null };
    fetch('dados/' + id + '.json').then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then((answer) => {
        const l = loaders[id];
        const out = l ? l.fn({ answer }) : { data: answer.rows || answer };
        store[id] = { status: 'ok', data: out.data, columns: out.columns, meta: out.meta };
      })
      .catch((e) => { console.error('dados/' + id + '.json', e); store[id] = { status: 'error', data: null }; })
      .finally(agenda);
    return store[id];
  }
  function data(id) {
    if (calcs[id]) {
      const c = calcs[id], ins = c.inputs.map(data);
      if (ins.some((g) => g.status === 'error')) return { status: 'error', data: null };
      if (ins.some((g) => g.status !== 'ok')) return { status: 'loading', data: null };
      if (!c.cache || c.cache.ins.some((g, i) => g !== ins[i])) c.cache = { ins, out: { status: 'ok', data: c.fn(...ins.map((g) => g.data)) } };
      return c.cache.out;
    }
    return carrega(id);
  }
  window.dash = {
    colors,
    loader: (id, o) => { loaders[id] = o; },
    calc: (id, o) => { calcs[id] = o; },
    data,
    draw: (nome, fn) => { draws[nome] = fn; agenda(); },
    onData: (f) => { cbs.push(f); },
    params: () => ({ ...params }),
    setParams: (o) => {
      for (const [k, v] of Object.entries(o)) { if (v === null || v === undefined) delete params[k]; else params[k] = v; }
      history.replaceState(null, '', '#' + encodeURIComponent(JSON.stringify(params)));
      agenda();
    }
  };
  window.addEventListener('resize', agenda);
  document.addEventListener('DOMContentLoaded', agenda);
})();
