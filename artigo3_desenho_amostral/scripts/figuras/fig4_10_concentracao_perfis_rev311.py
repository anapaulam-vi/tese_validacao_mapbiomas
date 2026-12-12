# -*- coding: utf-8 -*-
"""rev311 (11/12/2026): Figuras 4.10 (concentração) e 4.11 (perfis) do Artigo 3 juntas em uma figura (pedido da autora:
citadas no mesmo parágrafo). Mesmos dados e estilo de figs_incerteza_rev199.py + ajustes da rev261 (15 cm, 8 pt,
vírgula decimal). Painéis (a)–(d) concentração; (e)–(g) perfis no Nível 2. Intérpretes anônimos.
Saída: texto3/figuras/rev311/F4_10_concentracao_perfis.png/svg"""
import sys, os, locale
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
T = './'; M = T + 'modelagem/'
OUT = T + 'figuras/rev311/'; os.makedirs(OUT, exist_ok=True)
LARG = 15 / 2.54
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e6e5e0'
C_A, C_I, C_COL = '#2a6fb4', '#b4532a', '#0f7a66'
locale.setlocale(locale.LC_NUMERIC, 'Portuguese_Brazil.1252')
_lc = locale.localeconv
locale.localeconv = lambda: {**_lc(), 'thousands_sep': '', 'grouping': []}
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'savefig.dpi': 300, 'savefig.bbox': 'tight',
                     'axes.formatter.use_locale': True, 'axes.edgecolor': '#8a8984', 'axes.labelcolor': INK2,
                     'xtick.color': INK2, 'ytick.color': INK2, 'axes.titlesize': 8, 'legend.fontsize': 7.5})
NIV = {'Nível 1': M + 'metodos_incerteza_final/', 'Nível 2': M + 'metodos_incerteza_final_L2/'}
def estilo(ax, tit, anos=True):
    ax.grid(axis='y', color=GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    ax.set_title(tit, fontsize=8, color=INK, loc='left')
    if anos:
        for x in (2018.5, 2020.5): ax.axvline(x, color='#b9b8b3', lw=0.7, ls=':')
        ax.set_xlim(1984, 2025); ax.set_xticks([1985, 1995, 2005, 2015, 2024])

fig = plt.figure(figsize=(LARG, 7.4))
gs = fig.add_gridspec(3, 6, height_ratios=[1, 1, 1.05], hspace=0.62, wspace=0.9)
A = [[fig.add_subplot(gs[r, 0:3]), fig.add_subplot(gs[r, 3:6])] for r in (0, 1)]
for j, (niv, pasta) in enumerate(NIV.items()):
    c = pd.read_csv(pasta + 'analise_amostragem_interpretes/concentracao_interpretes.csv')
    g = c[(c.versao == 'v4_sem_borda') & (c.fonte == 'colecoes')].sort_values('ano')
    A[0][j].plot(g.ano, g.top1, color=C_COL, lw=1.6); A[1][j].plot(g.ano, g.n_efetivo, color=C_COL, lw=1.6)
    estilo(A[0][j], f'({"ab"[j]}) {niv}'); estilo(A[1][j], f'({"cd"[j]}) {niv}')
    A[0][j].set_ylim(0, 60); A[1][j].set_ylim(0, 14); A[1][j].set_xlabel('Ano')
A[0][0].set_ylabel('Participação do intérprete\nde maior participação (%)')
A[1][0].set_ylabel('Número efetivo\nde intérpretes (1/HHI)')

dd = pd.read_csv(M + 'metodos_incerteza_final_L2/analise_amostragem_interpretes/interpretes_por_nome_detalhe.csv')
x = dd[(dd.versao == 'v4_sem_borda') & (dd.fonte == 'colecoes')].copy()
x['vol'] = x.n_aval / x.groupby('ano').n_aval.transform('sum') * 100
B = [fig.add_subplot(gs[2, 2 * k:2 * k + 2]) for k in range(3)]
for k, (ax, (ano, let)) in enumerate(zip(B, ((2015, 'e'), (2019, 'f'), (2023, 'g')))):
    g = x[x.ano == ano]
    cor = np.where(g.dif_colegas_pp >= 0, C_A, C_I)
    ax.scatter(g.vol, g.dif_colegas_pp, s=g.participacao_pct * 9 + 4, c=cor, alpha=0.75, edgecolors='white', lw=0.6, zorder=3)
    ax.axhline(0, color='#8a8984', lw=0.7)
    estilo(ax, f'({let}) Nível 2, {ano}', anos=False); ax.grid(color=GRID, lw=0.6)
    ax.set_xlim(0, 16.5); ax.set_xticks([0, 5, 10, 15])
    if k: ax.sharey(B[0]); ax.tick_params(labelleft=False)
B[0].set_ylabel('Diferença em relação\naos demais (pontos percentuais)')
B[1].set_xlabel('Interpretações do ano (%)')
cores = [Line2D([], [], marker='o', ls='', color=C_A, markersize=6), Line2D([], [], marker='o', ls='', color=C_I, markersize=6)]
tams = [Line2D([], [], marker='o', ls='', color='#b9b8b3', markersize=np.sqrt(v * 9 + 4)) for v in (5, 20, 45)]
fig.legend(cores, ['Acerto acima dos demais', 'Acerto abaixo dos demais'], loc='upper right', ncol=1, frameon=False,
           handletextpad=0.4, bbox_to_anchor=(0.49, 0.065))
fig.legend(tams, ['5%', '20%', '45% da componente'], loc='upper left', ncol=3, frameon=False, columnspacing=0.9,
           handletextpad=0.6, borderpad=0.6, bbox_to_anchor=(0.5, 0.07))
fig.subplots_adjust(bottom=0.12)
for _ in range(6):
    bw = fig.get_tightbbox(fig.canvas.get_renderer()).width
    if abs(bw - (LARG - 0.2)) < 0.02: break
    w, h = fig.get_size_inches(); fig.set_size_inches(w + (LARG - 0.2 - bw), h)
for ext in ('png', 'svg'): fig.savefig(OUT + 'F4_10_concentracao_perfis.' + ext)
w, h = fig.get_size_inches(); print('ok', round(w * 2.54, 2), 'x', round(h * 2.54, 2), 'cm')
