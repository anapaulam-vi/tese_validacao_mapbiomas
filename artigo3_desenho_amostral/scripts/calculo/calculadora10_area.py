# -*- coding: utf-8 -*-
"""Calculadora, parte 10 (11/12/2026): área por classe para o painel (proposta do Artigo 3).
Para cada coleção (3.1 a 11), ano, cálculo (atual = E0 reproduzido; novo = calculadora6), nível (1 e 2) e região (Brasil e biomas):
  - área mapeada da classe = soma dos pesos dos pontos mapeados na classe (pesos em pixels de 30 m; x 0,09 ha);
    no novo cálculo, no Brasil, é a contagem de pixels do mapa nos pós-estratos com ponto válido;
  - área estimada da classe = soma dos pesos dos pontos com referência na classe (estimador de Olofsson et al., 2014,
    na forma pós-estratificada);
  - erro-padrão da área estimada: linearização do total. No novo cálculo, resíduo em relação à média do pós-estrato
    (carta x classe do mapa), variância entre os pontos dos estratos do desenho (h1 = carta x declividade NASADEM);
    no atual, total simples nos estratos h0. No procedimento atual o peso não é ajustado à área do mapa: a estimativa
    serve só para comparação.
Mesma preparação da calculadora6/9 (BORDA=1 inclui os pontos de borda; sufixo _borda).
Saída: resultados/painel_area.csv (Mha)."""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
src = open('calculadora6.py', encoding='utf-8').read()
exec(src.split('def razao(')[0])
HA = 0.09 / 1e6   # pixel de 30 m em milhões de hectares


def ep_total(w, y, h, g=None):
    """EP de sum(w y). h = código inteiro do estrato do desenho; g = código do pós-estrato (resíduo) ou None."""
    if g is not None:
        Kg = g.max() + 1
        R = np.bincount(g, w * y, Kg) / np.bincount(g, w, Kg)
        z = w * (y - R[g])
    else:
        z = w * y
    K = h.max() + 1
    nh = np.bincount(h, minlength=K).astype(float)
    s1 = np.bincount(h, z, K); s2 = np.bincount(h, z * z, K)
    ok = nh > 1
    v = (nh[ok] / (nh[ok] - 1) * (s2[ok] - s1[ok] ** 2 / nh[ok])).sum()
    return float(np.sqrt(max(v, 0)))


def bloco(col, y, calc, w, m2, r2, h, g, bio):
    out = []
    w = np.asarray(w, float)
    hi = pd.factorize(pd.Series(list(h)))[0]
    gi = None if g is None else pd.factorize(pd.Series(list(g)))[0]
    for nivel in (2, 1):
        mm = np.asarray(m2) if nivel == 2 else pd.Series(m2).map(N1).values
        rr = np.asarray(r2) if nivel == 2 else pd.Series(r2).map(N1).values
        for nb in ['Brasil'] + list(BN.values()):
            k = np.ones(len(w), bool) if nb == 'Brasil' else (bio == [b for b, v in BN.items() if v == nb][0])
            if k.sum() == 0:
                continue
            for c in sorted(set(mm[k]) | set(rr[k])):
                ym = ((mm == c) & k).astype(float); yr = ((rr == c) & k).astype(float)
                out.append((col, y, calc, nivel, nb, int(c), (w * ym).sum() * HA, (w * yr).sum() * HA,
                            ep_total(w, yr, hi, gi) * HA, int(ym.sum()), int(yr.sum())))
    return out


def calc(col):
    m = pd.read_csv(T + 'resultados/mapa_pontos/mapa_pontos_%s.csv' % col)
    px = pd.read_csv(O + 'pixels_classe_mapa_%s.csv' % col)
    px['m2'] = px.classe.map(N2)
    S = []
    for c in [c for c in m.columns if c.startswith('classification_')]:
        y = int(c[-4:])
        if y not in ROT:
            continue
        d0 = pts.merge(ROT[y], on='TARGETID').merge(m[['TARGETID', c]].rename(columns={c: 'cls'}), on='TARGETID')
        d0['m2'] = d0.cls.map(N2)
        a = d0[~d0.m2.isin(RARAS | {27}) & ~d0.r2.isin(RARAS) & d0.m2.notna() & d0.r2.notna()].copy()
        a['r2'] = regras(a)
        wA = a.v * np.array([NH0[h] for h in a.h0]) / a.groupby('h0').v.transform('sum')
        S += bloco(col, y, 'atual', wA.values, a.m2.values, a.r2.values, a.h0.values, None, a.BioNB.values)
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
        dk = d[k]
        S += bloco(col, y, 'novo', wN.values[k], dk.m2.values, dk.r2.values, dk.h1.values,
                   list(zip(dk.CARTA_2, dk.m2)), dk.BioNB.values)
        if col == 'c11' and y == 2015:   # conferência: área mapeada no Brasil = pixels nos pós-estratos com ponto
            print('  conferência 2015: soma pesos %.1f Mha | pixels %.1f Mha' % (wN.sum() * HA, Ng.sum() * HA), flush=True)
    return S


COLS = ['c31', 'c4', 'c41', 'c5', 'c6', 'c7', 'c71', 'c8', 'c9', 'c10', 'c101', 'c11']
S = []
for col in COLS:
    S += calc(col)
    print(col, flush=True)
S = pd.DataFrame(S, columns=['colecao', 'ano', 'calculo', 'nivel', 'regiao', 'classe', 'area_mapa', 'area_estimada',
                             'ep_area', 'pontos_mapa', 'pontos_ref'])
S.to_csv(T + 'resultados/painel_area' + SUF + '.csv', index=False, encoding='utf-8-sig')
x = S[(S.colecao == 'c11') & (S.calculo == 'novo') & (S.nivel == 1) & (S.regiao == 'Brasil') & (S.ano == 2015)]
print(x.round(2).to_string(index=False))
