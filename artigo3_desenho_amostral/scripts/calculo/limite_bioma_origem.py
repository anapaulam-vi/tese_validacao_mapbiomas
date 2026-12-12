# -*- coding: utf-8 -*-
"""rev264b (10/12/2026): descompasso entre o mapa das coleções antigas (feito pela equipe do bioma de então) e o rótulo
revisado com os limites e as definições novas. Acerto (procedimento atual, Nível 2, 1985–2017) nos pontos que mudaram de bioma
(1:500.000 -> 2025) e nos demais, separados pela origem do rótulo: interpretação inicial (col1) ou revisão completa
(col3v2/col5v2, já com os limites e chaves novos), em cada coleção."""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
src = open('calculadora3.py', encoding='utf-8').read()
exec(src.split('def calc(col):')[0])
b5 = pd.read_csv(T + 'dados_originais/mapbiomas_85k_col5_points_w_edge_and_edited_v3.csv', low_memory=False, usecols=['TARGETID', 'BIOMA_500K'])
pts = pts.merge(b5, on='TARGETID', how='left')
cod = lambda s: B250.get(str(s).upper().strip())
pts['mudou'] = pts.BIOMA_500K.map(cod) != pts.BioNB
ORI = {}
for y in range(1985, 2018):
    o = pd.read_csv(T + 'modelagem/dados_originais/colecoes_c11_votos/tabela_%d.csv' % y, usecols=['TARGETID', 'colecao'])
    ORI[y] = o.assign(origem=np.where(o.colecao.str.startswith('col1'), 'inicial', 'revisado'))[['TARGETID', 'origem']]
out = []
for col in ['c31', 'c4', 'c41', 'c5', 'c6', 'c7', 'c71', 'c8', 'c9', 'c10', 'c101', 'c11']:
    m = pd.read_csv(T + 'resultados/mapa_pontos/mapa_pontos_%s.csv' % col)
    for y in range(1985, 2018):
        c = 'classification_%d' % y
        if c not in m or y not in ROT:
            continue
        d = pts.merge(ROT[y], on='TARGETID').merge(m[['TARGETID', c]].rename(columns={c: 'cls'}), on='TARGETID').merge(ORI[y], on='TARGETID')
        d['m2'] = d.cls.map(N2)
        d = d[~d.m2.isin(RARAS | {27}) & ~d.r2.isin(RARAS) & d.m2.notna() & d.r2.notna()].copy()
        d['r2'] = regras(d)
        w = d.v * np.array([NH0[h] for h in d.h0]) / d.groupby('h0').v.transform('sum')
        for (mu, og), g in d.groupby(['mudou', 'origem']):
            k = g.index
            out.append(dict(colecao=col, ano=y, mudou=mu, origem=og, pontos=len(g),
                            acerto=float((w[k] * (g.m2 == g.r2)).sum() / w[k].sum())))
    print(col, flush=True)
R = pd.DataFrame(out)
R.to_csv(T + 'resultados/limite_bioma_origem_anos.csv', index=False, encoding='utf-8-sig')
G = R.groupby(['colecao', 'mudou', 'origem']).agg(acerto=('acerto', 'mean'), pontos=('pontos', 'mean')).reset_index()
G['acerto'] *= 100
G.round(2).to_csv(T + 'resultados/limite_bioma_origem_resumo.csv', index=False, encoding='utf-8-sig')
P = G.pivot_table(index='colecao', columns=['mudou', 'origem'], values='acerto').reindex(['c31', 'c4', 'c41', 'c5', 'c6', 'c7', 'c71', 'c8', 'c9', 'c10', 'c101', 'c11'])
print(P.round(1).to_string())
print(G.pivot_table(index='colecao', columns=['mudou', 'origem'], values='pontos').round(0).iloc[[0]].to_string())
