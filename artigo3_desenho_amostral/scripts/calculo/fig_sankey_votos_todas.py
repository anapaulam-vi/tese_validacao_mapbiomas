# rev268: versão com TODAS as interpretações acumuladas (colecoes_c11_votos_todas)
# -*- coding: utf-8 -*-
"""Sankey: número de votos na classe final do Nível 2 -> número de votos no Nível 1, pontos usados em um ano."""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
from votos_humanos_todas import validos, categoria
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Rectangle

T = './'
ANO = int(sys.argv[1]) if len(sys.argv) > 1 else 2015
INK, INK2 = '#0b0b0b', '#52514e'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'savefig.dpi': 300, 'savefig.bbox': 'tight'})
EXCL = {'NÃO OBSERVADO', 'ERRO', 'DESMATAMENTO', 'REGENERAÇÃO', 'NÃO CONSOLIDADO'}
RARAS = {'MANGUE', 'APICUM', 'PRAIA E DUNA', 'AQUICULTURA', 'MINERAÇÃO', 'AFLORAMENTO ROCHOSO', 'OUTRA ÁREA NÃO VEGETADA', 'VEGETAÇÃO URBANA'}
leg = pd.read_csv(T + 'resultados/legenda_referencia_nivel2.csv', encoding='utf-8-sig')
n2 = dict(zip(leg.rotulo_referencia.str.upper().str.strip(), leg.n2))
n1 = dict(zip(leg.rotulo_referencia.str.upper().str.strip(), leg.n1))
pts = pd.read_csv(T + 'dados_originais/mapbiomas_85k_col5_points_w_edge_and_edited_v3.csv', low_memory=False, usecols=['TARGETID', 'AMOSTRAS'])
treino = set(pts.loc[pts.AMOSTRAS.notna(), 'TARGETID'])
y = ANO
h = pd.read_csv(T + 'modelagem/dados_originais/colecoes_c11_votos_todas/tabela_%d.csv' % y, low_memory=False,
                usecols=['TARGETID', 'CLASS_%d' % y, 'BORDA_%d' % y] + ['class_%d_%d' % (y, k) for k in range(1, 10)])
h = h.rename(columns={'CLASS_%d' % y: 'ref', 'BORDA_%d' % y: 'borda', **{'class_%d_%d' % (y, k): 'v%d' % k for k in range(1, 10)}})
for c in ['ref'] + ['v%d' % k for k in range(1, 10)]:
    h[c] = h[c].astype(str).str.upper().str.strip()
h = h[~h.TARGETID.isin(treino) & (h.borda == 0) & ~h.ref.isin(EXCL) & ~h.ref.isin(RARAS)]
h = validos(h, n2)


def votos(mp):
    return pd.Series(categoria(h, mp), index=h.index)


ct = pd.crosstab(votos(n2), votos(n1))
print(ct)
ct.to_csv(T + 'resultados/votos_n2_x_n1_%d_todas.csv' % ANO, encoding='utf-8-sig')
