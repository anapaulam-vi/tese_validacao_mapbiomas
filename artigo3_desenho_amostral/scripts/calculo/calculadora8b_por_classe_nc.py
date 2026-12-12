# -*- coding: utf-8 -*-
"""rev264c/rev266 (10/12/2026): acrescenta NC = novo cálculo exatamente como em calculadora6 (peso A1 NASADEM, sem votos,
pós-estratificado pela supercarta e classe do mapa, vegetação urbana -> área urbanizada).
Calculadora, parte 8 (04/12/2026): efeito por classe, para as hipóteses da Introdução do Artigo 3.
Coleção 11, 1985–2024, Nível 2 (classes da estimativa oficial após as regras de harmonização):
  E0 procedimento atual (peso x votos, estrato original); E1 = E0 sem votos; P0 = E0 pós-estratificado pela classe do mapa.
  Acurácia do usuário por classe do mapa e do produtor por classe de referência, média das estimativas anuais;
  proporção de pontos com três votos na classe final, por classe de referência.
Saída: resultados/calculadora_por_classe_c11.csv"""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
src = open('calculadora5.py', encoding='utf-8').read()
src = src.replace("src = open('calculadora3.py', encoding='utf-8').read()", "src = open('calculadora3.py', encoding='utf-8').read().replace(\"ROT[y] = h[['TARGETID', 'r2'\", \"ROT[y] = h[['TARGETID', 'ref', 'r2'\")")
exec(src.split('def calc(col, biomas=False):')[0])
col = 'c11'
W4 = pd.read_csv(T + 'resultados/pesos_pos_estratificados_nasadem.csv', encoding='utf-8-sig', usecols=['TARGETID', 'w'])
pts = pts.merge(W4, on='TARGETID', how='left'); assert pts.w.notna().all()
m = pd.read_csv(T + 'resultados/mapa_pontos/mapa_pontos_%s.csv' % col)
px = pd.read_csv(O + 'pixels_classe_mapa_%s.csv' % col)
px['m2'] = px.classe.map(N2)
L = []
for c in [c for c in m.columns if c.startswith('classification_')]:
    y = int(c[-4:])
    if y not in ROT:
        continue
    d = pts.merge(ROT[y], on='TARGETID').merge(m[['TARGETID', c]].rename(columns={c: 'cls'}), on='TARGETID')
    d['m2'] = d.cls.map(N2)
    d.loc[d.ref == 'VEGETAÇÃO URBANA', 'r2'] = 24
    d = d[~d.m2.isin(RARAS | {27}) & ~d.r2.isin(RARAS) & d.m2.notna() & d.r2.notna()].copy()
    d['r2'] = regras(d)
    d['a2'] = (d.m2 == d.r2).astype(float)
    Ng = px[(px.ano == y) & px.m2.notna() & ~px.m2.isin(RARAS | {27})].groupby(['codigo', 'm2']).pixels_900m2.sum()
    W = {}
    for nome, vc in (('E0', 'v'), ('E1', None)):
        u = (d.v if vc else 1.0) * d.d
        W[nome] = u * np.array([NH0[h] for h in d.h0]) / u.groupby(d.h0).transform('sum')
    u = d.v * d.d
    mi = pd.MultiIndex.from_arrays([d.CARTA_2, d.m2])
    W['P0'] = u * Ng.reindex(mi).fillna(0.0).values / u.groupby([d.CARTA_2, d.m2]).transform('sum')
    W['NC'] = d.w * Ng.reindex(mi).fillna(0.0).values / d.w.groupby([d.CARTA_2, d.m2]).transform('sum')
    for cl in sorted(set(d.m2) | set(d.r2)):
        km = (d.m2 == cl); kr = (d.r2 == cl)
        r = dict(ano=y, classe=int(cl), n_mapa=int(km.sum()), n_ref=int(kr.sum()),
                 tres_votos=float((d.v[kr] == 3).mean()) if kr.any() else np.nan)
        for nome, w in W.items():
            r['usu_' + nome] = float((w * d.a2)[km].sum() / w[km].sum()) if w[km].sum() > 0 else np.nan
            r['pro_' + nome] = float((w * d.a2)[kr].sum() / w[kr].sum()) if w[kr].sum() > 0 else np.nan
            r['area_' + nome] = float(w[km].sum() / w.sum())
        L.append(r)
    print(y, flush=True)
R = pd.DataFrame(L)
G = R.groupby('classe').mean(numeric_only=True).drop(columns='ano')
for p in ('usu', 'pro'):
    G[p + '_dvotos'] = 100 * (G[p + '_E1'] - G[p + '_E0'])
    G[p + '_dpos'] = 100 * (G[p + '_P0'] - G[p + '_E0'])
G.round(4).to_csv(T + 'resultados/calculadora_por_classe_c11_nc.csv', encoding='utf-8-sig')
G['usu_dnc'] = 100*(G.usu_NC-G.usu_E0); G['pro_dnc'] = 100*(G.pro_NC-G.pro_E0)
print(G[['n_mapa','tres_votos','usu_E0','usu_NC','usu_dnc','pro_E0','pro_NC','pro_dnc','area_NC']].round(3).to_string())
print(G[['n_mapa', 'n_ref', 'tres_votos', 'usu_E0', 'usu_dvotos', 'pro_E0', 'pro_dvotos', 'usu_dpos', 'pro_dpos', 'area_E0', 'area_P0']].round(3).to_string())
