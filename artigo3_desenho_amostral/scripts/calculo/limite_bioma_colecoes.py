# -*- coding: utf-8 -*-
"""rev264 (10/12/2026): efeito do limite do bioma sobre a acurácia das coleções anteriores. Para cada coleção, acurácia global
por bioma (procedimento atual, peso x votos, e sem votos) com o limite usado na época da coleção e com o limite de 2025
(usado no recálculo); as regras de harmonização específicas de cada bioma acompanham o limite. Limite da época: 1:500.000
até a Coleção 4.1; 1:250.000 de 2019 da Coleção 5 à 10; 2025 nas Coleções 10.1 e 11 (MapBiomas). Rótulos: tabelas por coleção."""
import sys, glob
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
src = open('calculadora3.py', encoding='utf-8').read()
exec(src.split('def calc(col):')[0])
b5 = pd.read_csv(T + 'dados_originais/mapbiomas_85k_col5_points_w_edge_and_edited_v3.csv', low_memory=False,
                 usecols=['TARGETID', 'BIOMA_500K'])
pts = pts.merge(b5, on='TARGETID', how='left')
cod = lambda s: B250.get(str(s).upper().strip())
pts['b500'] = pts.BIOMA_500K.map(cod); pts['b250'] = pts.BIOMA_250K.map(cod); pts['b2025'] = pts.BioNB
EPOCA = {'c31': 'b500', 'c4': 'b500', 'c41': 'b500', 'c5': 'b250', 'c6': 'b250', 'c7': 'b250', 'c71': 'b250', 'c8': 'b250',
         'c9': 'b250', 'c10': 'b250', 'c101': 'b2025', 'c11': 'b2025'}
BN = {1: 'Amazônia', 2: 'Caatinga', 3: 'Cerrado', 4: 'Mata Atlântica', 5: 'Pampa', 6: 'Pantanal'}
print({k: int(pts[k].isna().sum()) for k in ('b500', 'b250', 'b2025')}, flush=True)
out = []
for col, lim in EPOCA.items():
    m = pd.read_csv(T + 'resultados/mapa_pontos/mapa_pontos_%s.csv' % col)
    for c in [c for c in m.columns if c.startswith('classification_')]:
        y = int(c[-4:])
        if y not in ROT:
            continue
        d0 = pts.merge(ROT[y], on='TARGETID').merge(m[['TARGETID', c]].rename(columns={c: 'cls'}), on='TARGETID')
        d0['m2'] = d0.cls.map(N2)
        d0 = d0[~d0.m2.isin(RARAS | {27}) & ~d0.r2.isin(RARAS) & d0.m2.notna() & d0.r2.notna()].copy()
        nh = np.array([NH0[h] for h in d0.h0])
        for qual in ('epoca', 'b2025'):
            bc = lim if qual == 'epoca' else 'b2025'
            d = d0.assign(BioNB=d0[bc])
            d['r2'] = regras(d)
            d['m1'] = d.m2.map(N1); d['r1'] = d.r2.map(N1)
            for vn, vc in (('E0', d.v), ('E1', pd.Series(1.0, index=d.index))):
                w = vc * nh / vc.groupby(d.h0).transform('sum')
                for b in range(1, 7):
                    k = (d.BioNB == b).values
                    out.append(dict(colecao=col, limite_epoca=lim, ano=y, calculo=vn, limite=qual, bioma=BN[b], pontos=int(k.sum()),
                                    l1=float((w[k] * (d.m1 == d.r1)[k]).sum() / w[k].sum()),
                                    l2=float((w[k] * (d.m2 == d.r2)[k]).sum() / w[k].sum())))
    print(col, flush=True)
R = pd.DataFrame(out)
R.to_csv(T + 'resultados/limite_bioma_colecoes_anos.csv', index=False, encoding='utf-8-sig')
G = R.groupby(['colecao', 'limite_epoca', 'calculo', 'bioma', 'limite'])[['l1', 'l2']].mean().unstack('limite') * 100
for n in ('l1', 'l2'):
    G[(n, 'dif')] = G[(n, 'b2025')] - G[(n, 'epoca')]
G.columns = ['%s_%s' % (a, b) for a, b in G.columns]
G = G.reset_index()
G.round(3).to_csv(T + 'resultados/limite_bioma_colecoes_resumo.csv', index=False, encoding='utf-8-sig')
mud = {k: int((pts[k] != pts.b2025).sum()) for k in ('b500', 'b250')}
print('pontos (sem treinamento) com bioma diferente do de 2025:', mud)
print(G[(G.calculo == 'E0') & (G.limite_epoca != 'b2025')].round(2).to_string(index=False))
