# -*- coding: utf-8 -*-
"""Figura: variação da acurácia global média (1985–2024) em relação ao procedimento atual, por bioma e Brasil, Níveis 1 e 2:
sem multiplicação do peso pelos votos, pesos pós-estratificados pela declividade recalculada (NASADEM) e pesos
pós-estratificados pela classe do mapa (supercarta x classe N2; calculadora5, 29/11/2026)."""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

T = './'
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e6e5e0'
C_V, C_D, C_P = '#eb6834', '#2a78d6', '#1a9e77'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'savefig.dpi': 300, 'savefig.bbox': 'tight',
                     'axes.edgecolor': '#8a8984', 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2})
B = pd.read_csv(T + 'resultados/calculadora_c11_biomas.csv', encoding='utf-8-sig').groupby('bioma').mean(numeric_only=True)
L = pd.read_csv(T + 'resultados/calculadora_c11_brasil.csv', encoding='utf-8-sig').mean(numeric_only=True)
B.loc['Brasil'] = L[B.columns]
ordem = ['Brasil', 'Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']
P = pd.read_csv(T + 'resultados/calculadora_posestrato_mapa_biomas_c11.csv', encoding='utf-8-sig').groupby('bioma').mean(numeric_only=True)
PR = pd.read_csv(T + 'resultados/calculadora_posestrato_mapa.csv', encoding='utf-8-sig')
PR = PR[PR.colecao == 'c11'].mean(numeric_only=True)
P = P[['E0_l1', 'P0_l1', 'E0_l2', 'P0_l2']]
P.loc['Brasil'] = [PR['E0_l1'], PR['P0_l1'], PR['E0_l2'], PR['P0_l2']]
B = B.loc[ordem]; P = P.loc[ordem]
fig, axs = plt.subplots(1, 2, figsize=(6.8, 4.2), sharey=True)
y = np.arange(len(ordem))[::-1]
for ax, niv, tit in ((axs[0], 'l1', '(a) Nível 1'), (axs[1], 'l2', '(b) Nível 2')):
    dv = 100 * (B['E1_' + niv] - B['E0_' + niv])
    dd = 100 * (B['E2_' + niv] - B['E0_' + niv])
    dp = 100 * (P['P0_' + niv] - P['E0_' + niv])
    for off, v, c in ((0.27, dv, C_V), (0.0, dd, C_D), (-0.27, dp, C_P)):
        ax.barh(y + off, v, height=0.25, color=c)
        for yi, a in zip(y, v):
            ax.text(a + (0.06 if a >= 0 else -0.06), yi + off, f'{a:+.2f}'.replace('.', ',').replace('-', '−'), va='center',
                    ha='left' if a >= 0 else 'right', fontsize=6, color=INK2)
    ax.axvline(0, color='#8a8984', lw=0.8)
    ax.set_xlim(-4.3, 0.6)
    ax.grid(axis='x', color=GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ('top', 'right', 'left'):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis='y', length=0)
    ax.set_title(tit, fontsize=8.5, color=INK, loc='left')
axs[0].set_yticks(y); axs[0].set_yticklabels(ordem)
axs[0].get_yticklabels()[0].set_fontweight('bold')
fig.legend([Line2D([], [], lw=6, color=C_V), Line2D([], [], lw=6, color=C_D), Line2D([], [], lw=6, color=C_P)],
           ['Sem multiplicação do peso pelos votos', 'Pesos pós-estratificados pela declividade recalculada (NASADEM)',
            'Pesos pós-estratificados pela classe do mapa'],
           loc='lower center', ncol=2, frameon=False, fontsize=7, bbox_to_anchor=(0.5, -0.06))
fig.supxlabel('Variação da acurácia global média de 1985 a 2024 em relação ao procedimento atual (pontos percentuais)', fontsize=7.5, color=INK2, y=0.04)
fig.subplots_adjust(wspace=0.08, bottom=0.2)
for ext in ('png', 'svg'):
    fig.savefig(T + 'figuras/F4_11_efeito_melhorias_acuracia.' + ext)
print('ok')
