# rev307: Figura 4.8 (coleções) refeita com as regras do Pantanal; bloco extraído de figuras_artigo3_rev261.py
# -*- coding: utf-8 -*-
"""rev261 (10/12/2026): figuras dos Resultados do Artigo 3 no padrão do Artigo 2 (15 cm, 8 pt, vírgula decimal, nomes de
classe como no texto). 14 -> 10 figuras: sai a composição da área (antiga 4.5); juntam-se 4.9+4.10 (concordância),
4.12+4.14 (coleções: atual, sem votos, novo cálculo) e 4.15+4.16 (incerteza). As figuras mantidas são refeitas pelos
scripts originais, com largura, fontes e saída ajustadas; as juntadas são desenhadas aqui.
Saída: texto3/figuras/rev261/ (PNG e SVG)."""
import sys, os, re, locale
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.figure
from matplotlib.lines import Line2D

T = './'
S = './scripts/figuras/'
OUT = T + 'figuras/rev261/'
os.makedirs(OUT, exist_ok=True)
LARG = 15 / 2.54
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e6e5e0'
locale.setlocale(locale.LC_NUMERIC, 'Portuguese_Brazil.1252')
_lc = locale.localeconv
locale.localeconv = lambda: {**_lc(), 'thousands_sep': '', 'grouping': []}
BASE_RC = {'font.family': 'DejaVu Sans', 'font.size': 8, 'savefig.dpi': 300, 'savefig.bbox': 'tight',
           'axes.formatter.use_locale': True, 'axes.edgecolor': '#8a8984', 'axes.labelcolor': INK2,
           'xtick.color': INK2, 'ytick.color': INK2, 'axes.titlesize': 8, 'legend.fontsize': 7.5}
plt.rcParams.update(BASE_RC)

_save = matplotlib.figure.Figure.savefig
def ajusta(fig):
    for _ in range(6):
        bw = fig.get_tightbbox(fig.canvas.get_renderer()).width
        if abs(bw - (LARG - 0.2)) < 0.02:   # savefig acrescenta 0,1 pol de cada lado
            break
        w, h = fig.get_size_inches(); fig.set_size_inches(max(w + (LARG - 0.2 - bw), 1.5), h)


def estilo(ax, tit=None):
    ax.grid(axis='y', color=GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    if tit:
        ax.set_title(tit, fontsize=8, color=INK, loc='left')


def salva(fig, nome):
    ajusta(fig)
    for ext in ('png', 'svg'):
        _save(fig, OUT + nome + '.' + ext)
    plt.close(fig)
    print('ok', nome)


# ================================================================== 4.10 coleções: atual, sem votos, novo cálculo (1985–2017)
COLS = ['c31', 'c4', 'c41', 'c5', 'c6', 'c7', 'c71', 'c8', 'c9', 'c10', 'c101', 'c11']
NOM = ['3.1', '4', '4.1', '5', '6', '7', '7.1', '8', '9', '10', '10.1', '11']
A = pd.read_csv(T + 'resultados/novo_calculo_anos.csv', encoding='utf-8-sig')
A = A[A.ano <= 2017].groupby('colecao').mean(numeric_only=True).reindex(COLS) * 100
R = pd.read_csv(T + 'resultados/calculadora_todas_colecoes.csv', encoding='utf-8-sig')
R = R[R.ano <= 2017].groupby('colecao').mean(numeric_only=True).reindex(COLS) * 100
C_AT, C_SV, C_NV = '#1d56a0', '#eb6834', '#0f7a66'
fig, axs = plt.subplots(1, 2, figsize=(LARG, 2.9))
x = np.arange(len(COLS))
for ax, n, tit in ((axs[0], 'l1', '(a) Nível 1'), (axs[1], 'l2', '(b) Nível 2')):
    at, sv, nv = A['atual_' + n], R['E1_' + n], A['novo_' + n]
    ax.vlines(x, nv, at, color='#c9c8c3', lw=1.1, zorder=1)
    ax.scatter(x, at, s=16, color=C_AT, zorder=3)
    ax.scatter(x, sv, s=16, color=C_SV, zorder=3)
    ax.scatter(x, nv, s=16, color=C_NV, zorder=3)
    ax.set_xticks(x, NOM, fontsize=7, rotation=45)
    ax.set_xlabel('Coleção do MapBiomas'); estilo(ax, tit)
    print(n, 'atual C3.1/C11', round(at.iloc[0], 2), round(at.iloc[-1], 2), 'novo', round(nv.iloc[0], 2), round(nv.iloc[-1], 2))
axs[0].set_ylabel('Acurácia global média, 1985–2017 (%)')
fig.legend([Line2D([], [], marker='o', ls='', color=c, markersize=5) for c in (C_AT, C_SV, C_NV)],
           ['Procedimento atual', 'Sem multiplicação do peso pelos votos', 'Novo cálculo'],
           loc='lower center', ncol=3, frameon=False, fontsize=7.5, bbox_to_anchor=(0.5, -0.08))
fig.subplots_adjust(wspace=0.28, bottom=0.3)
salva(fig, 'F4_10_colecoes')
