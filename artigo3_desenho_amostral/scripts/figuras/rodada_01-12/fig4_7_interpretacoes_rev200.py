# -*- coding: utf-8 -*-
"""Figura 4.7 (rev200; rev201: coleção de pontos 2 cobre 2019–2022, painel (a) = campanha do rótulo final): (a) origem dos rótulos de referência por ano e (b) número de interpretações humanas por ponto e ano.
Fonte: tabelas por coleção (texto3/modelagem/dados_originais/colecoes_c11/tabela_ANO.csv), sem a tabela harmonizada
(a origem dos rótulos é idêntica nas duas). Interpretações humanas = colunas class_ANO_1 a class_ANO_9 preenchidas
(Coleções 1, 3 e 5); a classe replicada (classificação automática) não está nessas tabelas."""
import sys, glob, os
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
T = './'
SRC = T + 'modelagem/dados_originais/colecoes_c11/'
INK, INK2 = '#0b0b0b', '#52514e'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'savefig.dpi': 300, 'savefig.bbox': 'tight',
                     'axes.edgecolor': '#8a8984', 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2})
ROT = {'col1': 'Coleção de pontos 1: interpretação inicial', 'col3v2': 'Coleção de pontos 2: revisão completa',
       'col5v2': 'Coleção de pontos 3: revisão completa', 'col3v1': 'Coleção de pontos 2: réplica revisada (2019–2022)',
       'col5v1': 'Coleção de pontos 3: réplica revisada (2021–2024)', 'outra': 'Revisões pontuais'}
COR = {'col1': '#16427a', 'col3v2': '#2b78d4', 'col5v2': '#9ec2ee', 'col3v1': '#eea200', 'col5v1': '#ec6a35', 'outra': '#bdbcb7'}
GRP = {'1–2': (1, 2), '3': (3,), '4': (4,), '5': (5,), '6': (6,), '7–9': (7, 8, 9)}
CG = ['#e8f4f0', '#a3d4c2', '#6cb89f', '#3b9a7d', '#1b7a5f', '#0b4f3c']
orig, nint, media = [], [], {}
for f in sorted(glob.glob(SRC + 'tabela_*.csv')):
    a = int(os.path.basename(f)[7:11])
    cols = ['colecao'] + [f'user_{k}' for k in range(1, 10)] + [f'class_{a}_{k}' for k in range(1, 10)]
    d = pd.read_csv(f, usecols=cols, low_memory=False)
    c = d.colecao.fillna('outra'); c = c.where(c.isin(ROT), 'outra')
    vc = c.value_counts(); vc.name = a; orig.append(vc)
    n = sum((d[f'class_{a}_{k}'].notna() & ~d[f'user_{k}'].astype(str).str.upper().str.contains('AUTOM')).astype(int)
            for k in range(1, 10))
    media[a] = n.mean()
    s = pd.Series({g: n.isin(v).sum() for g, v in GRP.items()}, name=a); nint.append(s)
O = pd.DataFrame(orig).fillna(0)[[k for k in ROT if k in pd.DataFrame(orig).columns]]
N = pd.DataFrame(nint)
assert (N.sum(axis=1) == O.sum(axis=1)).all()
po, pn = O.div(O.sum(axis=1), axis=0) * 100, N.div(N.sum(axis=1), axis=0) * 100
fig, axs = plt.subplots(2, 1, figsize=(6.3, 5.6), sharex=True, gridspec_kw={'hspace': 0.62})
for ax, P, cores, rot in ((axs[0], po, [COR[k] for k in po.columns], [ROT[k] for k in po.columns]),
                          (axs[1], pn, CG, list(pn.columns))):
    b = np.zeros(len(P))
    for k, cor, lab in zip(P.columns, cores, rot):
        ax.bar(P.index, P[k], bottom=b, color=cor, width=0.85, edgecolor='white', linewidth=0.4, label=lab)
        b += P[k].values
    ax.set_xlim(1984.3, 2024.7); ax.set_ylim(0, 100); ax.set_ylabel('% dos pontos no ano')
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
axs[0].set_title('(a) Campanha do rótulo final', fontsize=8.5, color=INK, loc='left')
axs[1].set_title('(b) Número de interpretações por ponto', fontsize=8.5, color=INK, loc='left')
axs[1].set_xticks(range(1985, 2025, 5)); axs[1].tick_params(labelbottom=True)
axs[0].legend(frameon=False, fontsize=6.6, ncol=2, loc='upper center', bbox_to_anchor=(0.5, -0.08))
axs[1].legend(frameon=False, fontsize=6.6, ncol=6, loc='upper center', bbox_to_anchor=(0.5, -0.13), handlelength=1.2,
              columnspacing=1.2, title='Interpretações por ponto', title_fontsize=6.8)
for ext in ('png', 'svg'):
    fig.savefig(T + f'figuras/F4_7_origem_rotulos_por_ano.{ext}')
O.to_csv(T + 'resultados/origem_rotulos_por_ano.csv', encoding='utf-8-sig')
N.assign(media=pd.Series(media)).to_csv(T + 'resultados/interpretacoes_por_ponto_ano.csv', encoding='utf-8-sig')
print(pd.Series(media).round(2).to_dict()); print('ok')
