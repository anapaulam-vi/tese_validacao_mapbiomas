# -*- coding: utf-8 -*-
"""rev269 (11/12/2026): concordância entre intérpretes por classe de referência final, em cada ano (1985–2024), nos Níveis 2 e 1,
com todas as interpretações acumuladas (tabelas por coleção, slots 1–9), como em votos_humanos_todas.py; pontos de treinamento
excluídos; classes do Nível 2 da estimação (legenda_referencia_nivel2.csv). Para o painel da proposta.
Saída: resultados/concordancia_classes_anos_todas.csv"""
import sys, glob
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
from votos_humanos_todas import validos, categoria
T = './'
pts = pd.read_csv(T + 'dados_originais/mapbiomas_85k_col5_points_w_edge_and_edited_v3.csv', low_memory=False,
                  usecols=['TARGETID', 'AMOSTRAS'])
ok = set(pts.loc[pts.AMOSTRAS.isna(), 'TARGETID'])
leg = pd.read_csv(T + 'resultados/legenda_referencia_nivel2.csv', encoding='utf-8-sig')
leg['r'] = leg.rotulo_referencia.str.upper().str.strip()
leg = leg[leg.n2 != 27].drop_duplicates('r')
M2 = dict(zip(leg.r, leg.n2)); M1 = dict(zip(leg.r, leg.n1))
NM2 = dict(zip(leg.n2, leg.n2_nome)); NM1 = dict(zip(leg.n1, leg.n1_nome))
L = []
for f in sorted(glob.glob(T + 'modelagem/dados_originais/colecoes_c11_votos_todas/tabela_*.csv')):
    y = int(f[-8:-4])
    h = pd.read_csv(f, low_memory=False, usecols=['TARGETID', 'CLASS_%d' % y] + ['class_%d_%d' % (y, k) for k in range(1, 10)])
    h = h.rename(columns={'class_%d_%d' % (y, k): 'v%d' % k for k in range(1, 10)})
    h = h[h.TARGETID.isin(ok)]
    for c in ['v%d' % k for k in range(1, 10)] + ['CLASS_%d' % y]:
        h[c] = h[c].astype(str).str.upper().str.strip()
    p = validos(h, M2).copy()
    p = p[p['CLASS_%d' % y].isin(M2.keys())]
    for nivel, mp, nm in ((2, M2, NM2), (1, M1, NM1)):
        p['cat'] = categoria(p, mp)
        p['cl'] = p['CLASS_%d' % y].map(mp).map(nm)
        g = p.groupby('cl').cat.value_counts().unstack(fill_value=0).reindex(columns=[3, 2, 1], fill_value=0)
        for cl, r in g.iterrows():
            L.append(dict(ano=y, nivel=nivel, classe=cl, pontos=int(r.sum()), unanimidade=int(r[3]), maioria=int(r[2]),
                          sem_maioria=int(r[1])))
    print(y, len(p), flush=True)
pd.DataFrame(L).to_csv(T + 'resultados/concordancia_classes_anos_todas.csv', index=False, encoding='utf-8-sig')
