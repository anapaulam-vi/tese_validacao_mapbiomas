# -*- coding: utf-8 -*-
"""rev205: (1) esquema da grade do bootstrap cruzado (Métodos), a partir do relatório de incerteza;
(2) acurácia (proporção de acerto das interpretações individuais) ± margem de erro de 95%, Níveis 1 e 2, tabelas por coleção,
sem os pontos de borda (M2). Fontes: texto3/modelagem/metodos_incerteza_final{,_L2}/comparacao_harmonizado_colecoes.csv."""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
T = './'
M = T + 'modelagem/'
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e6e5e0'
C_A, C_I, C_COL = '#2a6fb4', '#b4532a', '#0f7a66'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'savefig.dpi': 300, 'savefig.bbox': 'tight',
                     'axes.edgecolor': '#8a8984', 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2,
                     'mathtext.fontset': 'dejavusans'})

# ---------- (1) grade do bootstrap cruzado
SEQ = ['#e3eef9', '#c3daf1', '#9cc1e6', '#6fa3d8', '#4483c5', '#2563a8']
fig, ax = plt.subplots(figsize=(6.3, 2.9)); ax.set_xlim(0, 100); ax.set_ylim(0, 46)
plt.rcParams['font.size'] = 7.5; ax.axis('off'); ax.set_aspect('equal')
n, cs, g, x0, y0 = 8, 3.2, 0.45, 42, 40          # y0 = topo da grade
def caixa(x, y, cor=None, borda=None):
    ax.add_patch(FancyBboxPatch((x, y), cs, cs, boxstyle='round,pad=0,rounding_size=0.5', fc=cor or 'none',
                                ec=borda or 'none', lw=1.3))
for i in range(n):
    for j in range(n):
        v = 0.35 + 0.5 * abs(np.sin(i * 1.7 + j * 0.9))
        caixa(x0 + j * (cs + g), y0 - (i + 1) * (cs + g), SEQ[int(round(v * 5))])
xr = x0 + n * (cs + g) + 2.2
for i in range(n):
    caixa(xr, y0 - (i + 1) * (cs + g), borda=C_A)
yb = y0 - (n + 1) * (cs + g) - 2.2
for j in range(n):
    caixa(x0 + j * (cs + g), yb, borda=C_I)
wg = n * (cs + g)
ax.text(x0 + wg / 2, y0 + 1.2, r'$M_1\ \ldots\ M_{300}$  (intérpretes)', ha='center', va='bottom', color=INK)
ax.text(x0 - 1.5, y0 - wg / 2 + 1.6, r'$W_1\ \ldots\ W_{300}$', ha='right', va='center', color=INK)
ax.text(x0 - 1.5, y0 - wg / 2 - 1.8, '(amostragem)', ha='right', va='center', color=INK)
ax.text(xr + cs + 1.6, y0 - wg / 2 + 1.6, 'médias de linha', ha='left', va='center', color=C_A)
ax.text(xr + cs + 1.6, y0 - wg / 2 - 1.8, r'variância $= V_A$', ha='left', va='center', color=INK2)
ax.text(xr + cs + 1.6, yb + cs / 2, r'médias de coluna: variância $= V_I$', ha='left', va='center', color=C_I)
ax.text(1, 12, r'Cada célula: $\hat{A}(W_a, M_b)$', ha='left', va='center', color=INK)
ax.text(1, 7.5, r'$V_T$ = variância de todas as células', ha='left', va='center', color=INK2)
ax.text(1, 3, r'$V_{AI} = V_T - V_A - V_I$ (interação)', ha='left', va='center', color=INK2)
for ext in ('png', 'svg'):
    fig.savefig(T + 'figuras/F4_4_grade_bootstrap_cruzado.' + ext)
plt.close(fig)

# ---------- (2) acurácia ± margem de erro, Níveis 1 e 2
fig, axs = plt.subplots(1, 2, figsize=(6.8, 2.8))
for ax, (tit, f) in zip(axs, (('(a) Nível 1', 'metodos_incerteza_final'), ('(b) Nível 2', 'metodos_incerteza_final_L2'))):
    d = pd.read_csv(M + f + '/comparacao_harmonizado_colecoes.csv')
    d = d[(d.metodo == 'M2') & (d.versao == 'v4_sem_borda') & (d.fonte == 'colecoes_depara')].sort_values('ano')
    a, e = d.acuracia * 100, 1.96 * d.EP * 100
    ax.fill_between(d.ano, a - e, a + e, color=C_COL, alpha=0.25, lw=0)
    ax.plot(d.ano, a, color=C_COL, lw=1.6)
    ax.grid(axis='y', color=GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    for x in (2018.5, 2020.5): ax.axvline(x, color='#b9b8b3', lw=0.7, ls=':')
    ax.set_xlim(1984, 2025); ax.set_xticks([1985, 1995, 2005, 2015, 2024])
    ax.set_title(tit, fontsize=8.5, color=INK, loc='left'); ax.set_xlabel('Ano')
    print(tit, round(a.min(), 2), round(a.max(), 2), round(e.min(), 2), round(e.max(), 2))
axs[0].set_ylabel('Proporção de acerto (%)')
fig.subplots_adjust(wspace=0.25)
for ext in ('png', 'svg'):
    fig.savefig(T + 'figuras/F4_15_acuracia_margem_erro.' + ext)
print('ok')
