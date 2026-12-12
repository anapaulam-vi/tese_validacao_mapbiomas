# -*- coding: utf-8 -*-
"""Figura: Alternação do mapa e da referência (Nível 1, Mha) por coleção, no período comum 1985–2017 e na série completa de cada uma."""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

A = './resultados/resumo_colecoes.csv'
T = './'
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e6e5e0'
CM, CR = '#eb6834', '#1d56a0'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'savefig.dpi': 300, 'savefig.bbox': 'tight',
                     'axes.edgecolor': '#8a8984', 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2})
r = pd.read_csv(A)
r = r[r.LEVEL == 1]
NOM = {3.1: '3.1', 4.0: '4', 4.1: '4.1', 5.0: '5', 6.0: '6', 7.0: '7', 7.1: '7.1', 8.0: '8', 9.0: '9', 10.0: '10', 10.1: '10.1', 11.0: '11'}
fig, axs = plt.subplots(1, 2, figsize=(7.0, 3.0), sharey=True)
for ax, per, tit in ((axs[0], '1985-2017', '(a) Período comum, 1985–2017'), (axs[1], 'serie_completa', '(b) Série completa de cada coleção')):
    s = r[r.PERIODO == per].pivot_table(index=['COLECAO', 'ANOS'], columns='DATASET', values='ALTERNATION').reset_index()
    s = s.sort_values('COLECAO')
    x = np.arange(len(s))
    ax.bar(x - 0.2, s.MAP, width=0.38, color=CM)
    ax.bar(x + 0.2, s.REFERENCE, width=0.38, color=CR)
    for xi, v in zip(x, s.MAP):
        ax.text(xi - 0.2, v + 15, f'{v:.0f}', ha='center', va='bottom', fontsize=5.8, color=INK2, rotation=90)
    lab = [NOM[c] if per == '1985-2017' else '%s\n(%s)' % (NOM[c], a.split('–')[1][2:]) for c, a in zip(s.COLECAO, s.ANOS)]
    ax.set_xticks(x); ax.set_xticklabels(lab, fontsize=6.5)
    ax.set_xlabel('Coleção do MapBiomas' + ('' if per == '1985-2017' else ' (último ano)'))
    ax.grid(axis='y', color=GRID, lw=0.6); ax.set_axisbelow(True)
    for sp in ('top', 'right'):
        ax.spines[sp].set_visible(False)
    ax.set_title(tit, fontsize=8.5, color=INK, loc='left')
axs[0].set_ylabel('Alternação, Nível 1 (Mha)')
axs[0].set_ylim(0, 1300)
fig.legend([Line2D([], [], lw=6, color=CM), Line2D([], [], lw=6, color=CR)], ['Mapa', 'Referência'],
           loc='lower center', ncol=2, frameon=False, fontsize=7, bbox_to_anchor=(0.5, -0.08))
fig.subplots_adjust(wspace=0.08, bottom=0.27)
for ext in ('png', 'svg'):
    fig.savefig(T + 'figuras/F4_13_alternacao_colecoes.' + ext)
print('ok')
