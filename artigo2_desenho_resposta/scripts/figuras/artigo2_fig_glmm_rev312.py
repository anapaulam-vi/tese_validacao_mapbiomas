# -*- coding: utf-8 -*-
"""rev312 (11/12/2026): Figura do modelo misto do Artigo 2 (item 4 dos comentários da autora). Probabilidades de acerto
previstas pelo GLMM (emmeans, pesos iguais, IC 95%), de rodada_11-12/glmm_emmeans_fig_rev298.R:
(a) cenário | bioma (modelo principal; biomas com todas as classes), (b) cenário | classe (média dos quatro biomas com todas
as classes; valores do texto: 47,9% e 88,4%), (c) intérprete | classe (intérprete fixo + intérprete × classe).
Sem letras (pedido da autora: diferenças só no texto). Padrão das figuras do Artigo 2 (figuras_artigo2_rev245.py)."""
import os, sys
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.lines import Line2D
sys.stdout.reconfigure(encoding='utf-8')
D = './figuras/rev298/'
LARG = 15 / 2.54
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.titlesize': 8, 'legend.fontsize': 8,
                     'xtick.labelsize': 8, 'ytick.labelsize': 8, 'axes.labelsize': 8,
                     'axes.edgecolor': '#8a8984', 'axes.linewidth': 0.6, 'axes.labelcolor': '#0b0b0b',
                     'xtick.color': '#52514e', 'ytick.color': '#52514e', 'axes.spines.top': False,
                     'axes.spines.right': False, 'savefig.dpi': 300, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.03})
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e6e5e0'
FON = {'Landsat': 'Landsat', 'Sentinel': 'Sentinel-2', 'GE': 'VHR', 'GE_Info': 'Multifonte'}
CEN = ['Landsat', 'Sentinel-2', 'VHR', 'Multifonte']
COR = {'Landsat': '#2a78d6', 'Sentinel-2': '#eb6834', 'VHR': '#1baf7a', 'Multifonte': '#eda100'}
MARK = {'Landsat': 'o', 'Sentinel-2': 's', 'VHR': '^', 'Multifonte': 'D'}
ORDC = ['Water', 'Built up', 'Tree cover', 'Cropland', 'Bare land/sparse vegetation', 'Grassland', 'Shrub cover', 'Wetland']
CLS = {'Water': 'Corpos\nd’água', 'Built up': 'Área\nurbanizada', 'Tree cover': 'Cobertura\narbórea',
       'Cropland': 'Lavoura', 'Bare land/sparse vegetation': 'Solo exp.\nou veg.\nesparsa',
       'Grassland': 'Form.\ncampestre e\npastagem', 'Shrub cover': 'Vegetação\narbustiva', 'Wetland': 'Áreas\númidas'}
ORDB = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica']
INTS = ['I1', 'I2', 'I3', 'I4', 'I5']
CI = {'I1': '#0f7a66', 'I2': '#8a6bb4', 'I3': '#b4532a', 'I4': '#2a6fb4', 'I5': '#52514e'}
MI = {'I1': 'o', 'I2': 's', 'I3': '^', 'I4': 'D', 'I5': 'v'}
FMT = FuncFormatter(lambda x, _: f'{x:.0f}')

def painel(ax, df, gcol, grupos, rot, scol, series, cor, mk, letras=True):
    n = len(series); w = 0.8 / n
    for j, s in enumerate(series):
        for i, g in enumerate(grupos):
            r = df[(df[gcol] == g) & (df[scol] == s)]
            if r.empty or pd.isna(r.prob.iloc[0]): continue
            r = r.iloc[0]; x = i + (j - (n - 1) / 2) * w
            p, lo, hi = r.prob * 100, r['asymp.LCL'] * 100, r['asymp.UCL'] * 100
            ax.plot([x, x], [lo, hi], color=cor[s], lw=1.1, solid_capstyle='butt')
            ax.plot(x, p, mk[s], color=cor[s], ms=3.6, mec='white', mew=0.5, zorder=3)
            if letras:
                ax.text(x, hi + 2, str(r['.group']).strip(), ha='center', va='bottom', fontsize=7, color=INK2)
    ax.set_xticks(range(len(grupos)), rot); ax.set_xlim(-0.55, len(grupos) - 0.45)
    ax.set_ylim(0, 112 if letras else 104); ax.set_yticks([0, 25, 50, 75, 100]); ax.yaxis.set_major_formatter(FMT)
    ax.grid(axis='y', color=GRID, lw=0.6); ax.set_axisbelow(True); ax.tick_params(axis='x', length=0, labelsize=7.5)
    ax.set_ylabel('Probabilidade de acerto (%)')

cb = pd.read_csv(D + 'emm_cenario_bioma.csv'); cb['cen'] = cb.fonte.map(FON)
cc = pd.read_csv(D + 'emm_cenario_classe_4biomas.csv'); cc['cen'] = cc.fonte.map(FON)
ic = pd.read_csv(D + 'emm_interprete_classe.csv')
fig = plt.figure(figsize=(LARG, 8.2))
gs = fig.add_gridspec(3, 1, height_ratios=[0.8, 1, 1], hspace=0.7)
a, b, c = (fig.add_subplot(gs[k]) for k in range(3))
painel(a, cb, 'bioma', ORDB, ORDB, 'cen', CEN, COR, MARK, letras=False)
painel(b, cc, 'true_class', ORDC, [CLS[k] for k in ORDC], 'cen', CEN, COR, MARK, letras=False)
painel(c, ic, 'true_class', ORDC, [CLS[k] for k in ORDC], 'interprete_uid', INTS, CI, MI, letras=False)
for ax, t in zip((a, b, c), ('(a) Cenário de informação, por bioma', '(b) Cenário de informação, por classe de referência',
                             '(c) Intérprete, por classe de referência')):
    ax.set_title(t, loc='left', color=INK)
h1 = [Line2D([], [], marker=MARK[s], ls='-', lw=1.1, color=COR[s], ms=4, mec='white', mew=0.5) for s in CEN]
a.legend(h1, CEN, ncol=4, frameon=False, loc='lower center', bbox_to_anchor=(0.5, 1.1), handlelength=1.4, columnspacing=1.4)
h2 = [Line2D([], [], marker=MI[s], ls='-', lw=1.1, color=CI[s], ms=4, mec='white', mew=0.5) for s in INTS]
c.legend(h2, INTS, ncol=5, frameon=False, loc='lower center', bbox_to_anchor=(0.5, 1.1), handlelength=1.4, columnspacing=1.4)
OUT = './figuras/rev312/'; os.makedirs(OUT, exist_ok=True)
for _ in range(6):
    bw = fig.get_tightbbox(fig.canvas.get_renderer()).width
    if abs(bw - (LARG - 0.06)) < 0.02: break
    w, h = fig.get_size_inches(); fig.set_size_inches(w + (LARG - 0.06 - bw), h)
for ext in ('png', 'svg'): fig.savefig(OUT + 'F3_10_modelo_misto.' + ext)
from PIL import Image
im = Image.open(OUT + 'F3_10_modelo_misto.png'); print('ok', im.size, 'altura a 15 cm:', round(15 * im.size[1] / im.size[0], 1), 'cm')
