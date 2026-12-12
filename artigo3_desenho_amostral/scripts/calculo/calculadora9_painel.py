# -*- coding: utf-8 -*-
"""Calculadora, parte 9 (11/12/2026): dados do painel de acurácia (proposta do Artigo 3).
Para cada coleção (3.1 a 11), ano, cálculo (atual = E0 reproduzido; novo = calculadora6) e nível (1 e 2), Brasil e biomas:
  - matriz de confusão ponderada (proporção da área; linhas = classe do mapa, colunas = classe de referência) e nº de pontos;
  - erro-padrão anual da amostragem (linearização do estimador de razão nos estratos: h0 original no atual, h1 NASADEM no novo;
    pesos pós-estratificados tratados como fixos) da acurácia global e das acurácias do usuário e do produtor por classe.
Mesma preparação da calculadora6 (prelúdio executado daqui).
Saídas: resultados/painel_matrizes.csv, resultados/painel_ep.csv; com BORDA=1 (pontos de borda incluídos, como em calculadora6), sufixo _borda."""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
src = open('calculadora6.py', encoding='utf-8').read()
exec(src.split('def razao(')[0])


def ep_razao(w, y, x, hi, nh):
    """EP de R = sum(w y)/sum(w x); hi = código inteiro do estrato, nh = nº de pontos do estrato; um ponto por unidade."""
    sx = (w * x).sum()
    if sx <= 0:
        return np.nan
    R = (w * y).sum() / sx
    z = w * (y - R * x)
    K = len(nh)
    s1 = np.bincount(hi, z, K); s2 = np.bincount(hi, z * z, K)
    ok = nh > 1
    v = (nh[ok] / (nh[ok] - 1) * (s2[ok] - s1[ok] ** 2 / nh[ok])).sum()
    return float(np.sqrt(max(v, 0)) / sx)


def bloco(col, y, calc, w, m2, r2, h, bio):
    M, E = [], []
    w = np.asarray(w, float); h = pd.Series(list(h)).values
    for nivel in (2, 1):
        mm = m2 if nivel == 2 else pd.Series(m2).map(N1).values
        rr = r2 if nivel == 2 else pd.Series(r2).map(N1).values
        for nb in ['Brasil'] + list(BN.values()):
            k = np.ones(len(w), bool) if nb == 'Brasil' else (bio == [b for b, v in BN.items() if v == nb][0])
            if k.sum() == 0:
                continue
            wk, mk, rk = w[k], mm[k], rr[k]
            hk = pd.factorize(h[k])[0]; nh = np.bincount(hk).astype(float)
            tot = wk.sum()
            g = pd.DataFrame({'m': mk, 'r': rk, 'w': wk}).groupby(['m', 'r']).w.agg(['sum', 'size']).reset_index()
            for xm, xr, xs, xn in zip(g.m, g.r, g['sum'], g['size']):
                M.append((col, y, calc, nivel, nb, int(xm), int(xr), xs / tot, int(xn)))
            a = (mk == rk).astype(float)
            E.append((col, y, calc, nivel, nb, 'oa', 0, float((wk * a).sum() / tot), ep_razao(wk, a, np.ones(len(wk)), hk, nh)))
            for c in sorted(set(mk) | set(rk)):
                km = (mk == c).astype(float); kr = (rk == c).astype(float)
                if km.sum():
                    E.append((col, y, calc, nivel, nb, 'ua', int(c), float((wk * a * km).sum() / (wk * km).sum()),
                              ep_razao(wk, a * km, km, hk, nh)))
                if kr.sum():
                    E.append((col, y, calc, nivel, nb, 'pa', int(c), float((wk * a * kr).sum() / (wk * kr).sum()),
                              ep_razao(wk, a * kr, kr, hk, nh)))
    return M, E


def calc(col):
    m = pd.read_csv(T + 'resultados/mapa_pontos/mapa_pontos_%s.csv' % col)
    px = pd.read_csv(O + 'pixels_classe_mapa_%s.csv' % col)
    px['m2'] = px.classe.map(N2)
    M, E = [], []
    for c in [c for c in m.columns if c.startswith('classification_')]:
        y = int(c[-4:])
        if y not in ROT:
            continue
        d0 = pts.merge(ROT[y], on='TARGETID').merge(m[['TARGETID', c]].rename(columns={c: 'cls'}), on='TARGETID')
        d0['m2'] = d0.cls.map(N2)
        a = d0[~d0.m2.isin(RARAS | {27}) & ~d0.r2.isin(RARAS) & d0.m2.notna() & d0.r2.notna()].copy()
        a['r2'] = regras(a)
        wA = a.v * np.array([NH0[h] for h in a.h0]) / a.groupby('h0').v.transform('sum')
        x = bloco(col, y, 'atual', wA.values, a.m2.values, a.r2.values, a.h0.values, a.BioNB.values)
        M += x[0]; E += x[1]
        d = d0.copy()
        if col in ANTES_C7:
            d.loc[d.ref == 'RESTINGA HERBÁCEA', 'r2'] = 13
        d.loc[d.ref == 'VEGETAÇÃO URBANA', 'r2'] = 24
        d = d[~d.m2.isin(RARAS | {27}) & ~d.r2.isin(RARAS) & d.m2.notna() & d.r2.notna()].copy()
        d['r2'] = regras(d)
        Ng = px[(px.ano == y) & px.m2.notna() & ~px.m2.isin(RARAS | {27})].groupby(['codigo', 'm2']).pixels_900m2.sum()
        mi = pd.MultiIndex.from_arrays([d.CARTA_2, d.m2])
        wN = d.w * Ng.reindex(mi).fillna(0.0).values / d.w.groupby([d.CARTA_2, d.m2]).transform('sum')
        k = (wN > 0).values
        x = bloco(col, y, 'novo', wN.values[k], d.m2.values[k], d.r2.values[k], d.h1.values[k], d.BioNB.values[k])
        M += x[0]; E += x[1]
    return M, E


COLS = ['c31', 'c4', 'c41', 'c5', 'c6', 'c7', 'c71', 'c8', 'c9', 'c10', 'c101', 'c11']
MM, EE = [], []
for col in COLS:
    a, b = calc(col); MM += a; EE += b
    print(col, flush=True)
MM = pd.DataFrame(MM, columns=['colecao', 'ano', 'calculo', 'nivel', 'regiao', 'mapa', 'ref', 'p', 'n'])
EE = pd.DataFrame(EE, columns=['colecao', 'ano', 'calculo', 'nivel', 'regiao', 'estat', 'classe', 'valor', 'ep'])
MM.to_csv(T + 'resultados/painel_matrizes' + SUF + '.csv', index=False, encoding='utf-8-sig')
EE.to_csv(T + 'resultados/painel_ep' + SUF + '.csv', index=False, encoding='utf-8-sig')
# conferência com a calculadora6
L = pd.read_csv(T + 'resultados/novo_calculo_anos' + SUF + '.csv', encoding='utf-8-sig')
o = EE[(EE.estat == 'oa') & (EE.regiao == 'Brasil')].pivot_table(index=['colecao', 'ano'], columns=['calculo', 'nivel'], values='valor')
o.columns = ['%s_l%d' % c for c in o.columns]
X = L.set_index(['colecao', 'ano'])[['atual_l1', 'atual_l2', 'novo_l1', 'novo_l2']].join(o, rsuffix='_p')
for c in ('atual_l1', 'atual_l2', 'novo_l1', 'novo_l2'):
    print(c, 'dif máx', float((X[c] - X[c + '_p']).abs().max()))
