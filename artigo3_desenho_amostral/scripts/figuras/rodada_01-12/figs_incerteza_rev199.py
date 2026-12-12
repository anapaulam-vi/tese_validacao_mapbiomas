# -*- coding: utf-8 -*-
"""Figuras 4.14 a 4.16 do Artigo 3 (rev199: só as tabelas por coleção, sem a tabela harmonizada): decomposição da incerteza, concentração e perfis dos intérpretes.
Fontes: texto3/modelagem/metodos_incerteza_final{,_L2}/ (M2, versão sem borda). Intérpretes anônimos."""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
T = './'
M = T + 'modelagem/'
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e6e5e0'
C_A, C_I = '#2a6fb4', '#b4532a'          # amostragem, intérpretes
C_COL, C_HAR = '#0f7a66', '#8a6bb4'      # tabelas por coleção, harmonizada
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'savefig.dpi': 300, 'savefig.bbox': 'tight',
                     'axes.edgecolor': '#8a8984', 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2})
NIV = {'(a) Nível 1': M + 'metodos_incerteza_final/', '(b) Nível 2': M + 'metodos_incerteza_final_L2/'}
def estilo(ax, tit):
    ax.grid(axis='y', color=GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    ax.set_title(tit, fontsize=8.5, color=INK, loc='left')
    for x in (2018.5, 2020.5): ax.axvline(x, color='#b9b8b3', lw=0.7, ls=':')
    ax.set_xlim(1984, 2025); ax.set_xticks([1985, 1995, 2005, 2015, 2024])

# ---------- Figura 4.14: erro-padrão de cada componente
fig, axs = plt.subplots(1, 2, figsize=(6.8, 2.9), sharey=True)
axs[0].set_ylim(0, 0.34)
for ax, (tit, pasta) in zip(axs, NIV.items()):
    d = pd.read_csv(pasta + 'comparacao_harmonizado_colecoes.csv')
    d = d[(d.metodo == 'M2') & (d.versao == 'v4_sem_borda')]
    for fonte, ls in (('colecoes_depara', '-'),):
        g = d[d.fonte == fonte].sort_values('ano')
        ax.plot(g.ano, np.sqrt(g.VA) * 100, color=C_A, ls=ls, lw=1.6)
        ax.plot(g.ano, np.sqrt(g.VI) * 100, color=C_I, ls=ls, lw=1.6)
    estilo(ax, tit); ax.set_xlabel('Ano')
axs[0].set_ylabel('Erro-padrão (ponto percentual)')
fig.legend([Line2D([], [], color=C_A, lw=1.6), Line2D([], [], color=C_I, lw=1.6)],
           ['Amostragem', 'Intérpretes'],
           loc='lower center', ncol=2, frameon=False, fontsize=7.5, bbox_to_anchor=(0.5, -0.06))
fig.subplots_adjust(wspace=0.12, bottom=0.26)
for ext in ('png', 'svg'): fig.savefig(T + 'figuras/F4_14_decomposicao_incerteza.' + ext)
plt.close(fig)

# ---------- Figura 4.15: concentração da componente dos intérpretes
fig, axs = plt.subplots(2, 2, figsize=(6.8, 4.6), sharex=True)
for j, (tit, pasta) in enumerate(NIV.items()):
    c = pd.read_csv(pasta + 'analise_amostragem_interpretes/concentracao_interpretes.csv')
    c = c[c.versao == 'v4_sem_borda']
    for fonte, col in (('colecoes', C_COL),):
        g = c[c.fonte == fonte].sort_values('ano')
        axs[0, j].plot(g.ano, g.top1, color=col, lw=1.6)
        axs[1, j].plot(g.ano, g.n_efetivo, color=col, lw=1.6)
    estilo(axs[0, j], tit)
    estilo(axs[1, j], '(c) Nível 1' if j == 0 else '(d) Nível 2')
    axs[0, j].set_ylim(0, 60); axs[1, j].set_ylim(0, 14); axs[1, j].set_xlabel('Ano')
axs[0, 0].set_ylabel('Participação do intérprete\nde maior participação (%)')
axs[1, 0].set_ylabel('Número efetivo\nde intérpretes (1/HHI)')
fig.subplots_adjust(hspace=0.32, wspace=0.2)
for ext in ('png', 'svg'): fig.savefig(T + 'figuras/F4_15_concentracao_interpretes.' + ext)
plt.close(fig)

# ---------- Figura 4.16: volume × diferença em relação aos demais (Nível 2, tabelas por coleção)
dd = pd.read_csv(M + 'metodos_incerteza_final_L2/analise_amostragem_interpretes/interpretes_por_nome_detalhe.csv')
x = dd[(dd.versao == 'v4_sem_borda') & (dd.fonte == 'colecoes')].copy()
x['vol'] = x.n_aval / x.groupby('ano').n_aval.transform('sum') * 100
fig, axs = plt.subplots(1, 3, figsize=(6.8, 2.7), sharey=True)
for ax, (ano, let) in zip(axs, ((2015, 'a'), (2019, 'b'), (2023, 'c'))):
    g = x[x.ano == ano]
    cor = np.where(g.dif_colegas_pp >= 0, C_A, C_I)
    ax.scatter(g.vol, g.dif_colegas_pp, s=g.participacao_pct * 9 + 4, c=cor, alpha=0.75, edgecolors='white', lw=0.6, zorder=3)
    ax.axhline(0, color='#8a8984', lw=0.7)
    ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    ax.set_title(f'({let}) {ano}', fontsize=8.5, color=INK, loc='left'); ax.set_xlabel('Interpretações do ano (%)')
    ax.set_xlim(0, 16.5)
axs[0].set_ylabel('Diferença em relação\naos demais (pontos percentuais)')
ref = [Line2D([], [], marker='o', ls='', color='#b9b8b3', markersize=np.sqrt(v * 9 + 4)) for v in (5, 20, 45)]
fig.legend(ref, ['5% da componente', '20%', '45%'], loc='lower center', ncol=3, frameon=False, fontsize=7.5,
           bbox_to_anchor=(0.5, -0.1))
fig.subplots_adjust(wspace=0.12, bottom=0.28)
for ext in ('png', 'svg'): fig.savefig(T + 'figuras/F4_16_perfis_interpretes.' + ext)
plt.close(fig)
# conferência
c1 = pd.read_csv(NIV['(a) Nível 1'] + 'analise_amostragem_interpretes/concentracao_interpretes.csv')
c1 = c1[(c1.versao == 'v4_sem_borda') & (c1.fonte == 'colecoes') & (c1.ano <= 2018)]
print('N1 coleções 85-18 n_efetivo', c1.n_efetivo.min().round(1), c1.n_efetivo.max().round(1)); print('ok')
