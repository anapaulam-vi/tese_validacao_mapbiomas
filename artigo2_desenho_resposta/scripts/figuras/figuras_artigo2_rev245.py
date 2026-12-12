# -*- coding: utf-8 -*-
"""rev245 (10/12/2026): Figuras dos Resultados do Artigo 2 refeitas - 5 figuras (eram 9), valores ponderados
(20_estimativas_ponderadas.csv, 22_padroes_concordancia_ponderado.csv), 15 cm de largura no tamanho final, letra 8 pt,
vírgula decimal, mesma ordem de biomas e cores por cenário. Intérpretes: 13_interpreter_accuracy_by_class.csv (como no texto)."""
import os, sys
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter
sys.stdout.reconfigure(encoding='utf-8')
BASE = '.'
OUT = os.path.join(BASE, 'figuras_artigo2', 'rev245'); os.makedirs(OUT, exist_ok=True)
LARG = 15 / 2.54
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.titlesize': 8, 'legend.fontsize': 8,
                     'xtick.labelsize': 8, 'ytick.labelsize': 8, 'axes.labelsize': 8,
                     'axes.edgecolor': '#8a8984', 'axes.linewidth': 0.6, 'axes.labelcolor': '#0b0b0b',
                     'xtick.color': '#52514e', 'ytick.color': '#52514e', 'axes.spines.top': False,
                     'axes.spines.right': False, 'savefig.dpi': 300, 'savefig.bbox': 'tight', 'savefig.pad_inches': 0.03})
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e6e5e0'
SEQ = LinearSegmentedColormap.from_list('azul', ['#f4f8fd', '#cde2fb', '#86b6ef', '#3987e5', '#1c5cab', '#0d366b'])
CEN = ['Landsat', 'Sentinel-2', 'VHR', 'Multifonte']
COR = {'Landsat': '#2a78d6', 'Sentinel-2': '#eb6834', 'VHR': '#1baf7a', 'Multifonte': '#eda100'}
MARK = {'Landsat': 'o', 'Sentinel-2': 's', 'VHR': '^', 'Multifonte': 'D'}
ORDC = ['Water', 'Built up', 'Tree cover', 'Cropland', 'Bare land/sparse vegetation', 'Grassland', 'Shrub cover', 'Wetland']
CLS = {'Water': 'Corpos d’água\npermanentes', 'Built up': 'Área\nurbanizada', 'Tree cover': 'Cobertura\narbórea',
       'Cropland': 'Lavoura', 'Bare land/sparse vegetation': 'Solo exposto ou\nveg. esparsa',
       'Grassland': 'Form. campestre\ne pastagem', 'Shrub cover': 'Vegetação\narbustiva', 'Wetland': 'Áreas\númidas'}
ORDB = ['Amazônia', 'Caatinga', 'Cerrado', 'Mata Atlântica', 'Pampa', 'Pantanal']
INT = {c: c for c in ['I1', 'I2', 'I3', 'I4', 'I5']}  # base já com códigos
vg = lambda x, d=1: f'{x:.{d}f}'.replace('.', ',')
FMT = FuncFormatter(lambda x, _: vg(x, 0))
EST = pd.read_csv(os.path.join(BASE, 'results', '20_estimativas_ponderadas.csv'), encoding='utf-8')
def est(tipo, dom, cen):
    r = EST[(EST.tipo == tipo) & (EST.dominio == dom) & (EST.cenario == cen)]
    assert len(r) == 1, (tipo, dom, cen); r = r.iloc[0]; return r.est, r.li, r.ls
def salvar(fig, nome):
    for ext in ('png', 'svg'): fig.savefig(os.path.join(OUT, f'{nome}.{ext}'))
    plt.close(fig); print('ok', nome)

# ---- A: concordância plena por bioma (só o painel b; os padrões no Brasil estão no texto)
fig, a2 = plt.subplots(figsize=(LARG, 2.4))
for i, b in enumerate(ORDB):
    p, lo, hi = est('PLENA', b, '4/4'); a2.errorbar(p, i, xerr=[[p - lo], [hi - p]], fmt='o', color='#1c5cab', ms=4, lw=1.4)
    a2.text(hi + 1.2, i, vg(p), va='center', color=INK, bbox=dict(facecolor='white', edgecolor='none', pad=0.6))
pb = est('PLENA', 'Brasil', '4/4')[0]; a2.axvline(pb, color=INK2, ls='--', lw=0.7)
a2.text(pb + 0.8, -0.6, f'Brasil ({vg(pb)})', color=INK2, fontsize=7)
a2.set_yticks(range(6), ORDB); a2.set_ylim(5.5, -0.9); a2.set_xlim(0, 90); a2.xaxis.set_major_formatter(FMT)
a2.set_xlabel('Concordância plena nos quatro cenários (% da área)')
a2.grid(axis='x', color=GRID, lw=0.6); a2.set_axisbelow(True)
salvar(fig, 'FA_concordancia')

# ---- B: acurácia global no Brasil e por bioma
fig, ax = plt.subplots(figsize=(LARG, 3.6))
off = dict(zip(CEN, [-0.27, -0.09, 0.09, 0.27])); doms = ['Brasil'] + ORDB
for c in CEN:
    for i, b in enumerate(doms):
        p, lo, hi = est('OA', b, c)
        ax.errorbar(p, i + off[c], xerr=[[p - lo], [hi - p]], fmt=MARK[c], color=COR[c], ms=4, lw=1.3, label=c if i == 0 else None)
ax.axhline(0.55, color=GRID, lw=0.8)
ax.set_yticks(range(len(doms)), doms); ax.get_yticklabels()[0].set_fontweight('bold'); ax.invert_yaxis()
ax.set_xlim(30, 100); ax.xaxis.set_major_formatter(FMT); ax.set_xlabel('Acurácia em relação à referência consensual (%)')
ax.grid(axis='x', color=GRID, lw=0.6); ax.set_axisbelow(True)
ax.legend(ncol=4, frameon=False, loc='lower center', bbox_to_anchor=(0.5, 1.0), handletextpad=0.3)
salvar(fig, 'FB_acuracia_brasil_biomas')

# ---- C: ES e EA por classe
fig, axes = plt.subplots(2, 4, figsize=(LARG, 3.9), sharey=True, sharex=True)
for ax, k in zip(axes.flat, ORDC):
    x = np.arange(4)
    ax.plot(x, [est('ES', k, c)[0] for c in CEN], '-o', color='#2a78d6', lw=1.4, ms=3.2, label='Sensibilidade (ES)')
    ax.plot(x, [est('EA', k, c)[0] for c in CEN], '--s', color='#eb6834', lw=1.4, ms=3.2, label='Acurácia do avaliador (EA)')
    ax.set_title(CLS[k], fontsize=7.5); ax.set_xticks(x, ['L', 'S2', 'VHR', 'M']); ax.set_ylim(0, 100)
    ax.yaxis.set_major_formatter(FMT); ax.grid(axis='y', color=GRID, lw=0.6); ax.set_axisbelow(True)
    ax.tick_params(labelsize=7)
for ax in axes[:, 0]: ax.set_ylabel('%')
h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h, l, ncol=2, frameon=False, loc='lower center', bbox_to_anchor=(0.5, -0.04))
fig.text(0.5, -0.09, 'L = Landsat; S2 = Sentinel-2; M = Multifonte', ha='center', color=INK2, fontsize=7)
fig.tight_layout(h_pad=0.6, w_pad=0.4)
salvar(fig, 'FC_es_ea_classe')

# ---- D: causas por cenário
r = pd.read_csv(os.path.join(BASE, 'results', '10_reason_decomposition_by_source_rowlevel.csv'))
mapa = {'Spatial resolution': 'Resolução espacial insuficiente', 'Interpreter error': 'Erro do intérprete',
        'Lack of information': 'Informação insuficiente', 'Mixed': 'Heterogeneidade subpixel', 'Temporal change': 'Mudança intra-anual'}
ORDK = ['Resolução espacial insuficiente', 'Informação insuficiente', 'Erro do intérprete', 'Heterogeneidade subpixel',
        'Mudança intra-anual', 'Causas combinadas']
CK = dict(zip(ORDK, ['#2a78d6', '#eb6834', '#1baf7a', '#eda100', '#e87ba4', '#8a8984']))
srcs = {'Landsat': 'landsat_cause', 'Sentinel-2': 'sentinel_cause', 'VHR': 'ge_cause', 'Multifonte': 'ge_info_cause'}
fig, ax = plt.subplots(figsize=(LARG, 2.5))
for i, c in enumerate(CEN):
    s = r[srcs[c]].dropna().map(lambda x: 'Causas combinadas' if '+' in x else mapa.get(x, x))
    pc = 100 * s.value_counts(normalize=True).reindex(ORDK, fill_value=0); left = 0
    for k in ORDK:
        w = pc[k]; ax.barh(i, w - 0.4 if w > 0.4 else w, left=left, color=CK[k], height=0.6, label=k if i == 0 else None)
        if w >= 7: ax.text(left + w / 2, i, vg(w, 0) + '%', ha='center', va='center',
                           color='white' if k in ORDK[:1] + ORDK[2:3] else INK)
        left += w
    ax.text(101.5, i, f'n = {len(s)}', va='center', color=INK2, fontsize=7)
ax.set_yticks(range(4), CEN); ax.invert_yaxis(); ax.set_xlim(0, 100); ax.xaxis.set_major_formatter(FMT)
ax.set_xlabel('Proporção das interpretações divergentes (%)'); ax.spines['left'].set_visible(False); ax.tick_params(axis='y', length=0)
ax.legend(ncol=3, frameon=False, loc='lower center', bbox_to_anchor=(0.5, 1.0), fontsize=7, columnspacing=1)
salvar(fig, 'FD_causas_cenario')

# ---- E: intérprete × classe (acurácia bruta, como no texto)
t = pd.read_csv(os.path.join(BASE, 'results', '13_interpreter_accuracy_by_class.csv'), encoding='utf-8-sig')
t['int'] = t['interpreter'].map(INT); t = t[t['class'].isin(ORDC)]
A = t.pivot(index='int', columns='class', values='accuracy_pct').reindex(index=['I1', 'I2', 'I3', 'I4', 'I5'], columns=ORDC)
fig, ax = plt.subplots(figsize=(LARG, 2.7))
im = ax.imshow(A.values, cmap=SEQ, vmin=20, vmax=100, aspect='auto')
for i in range(5):
    for j in range(8):
        val = A.values[i, j]; ax.text(j, i, vg(val, 0), ha='center', va='center', color='white' if val > 70 else INK)
CUR = ['Corpos\nd’água', 'Área\nurbanizada', 'Cobertura\narbórea', 'Lavoura', 'Solo\nexposto\nou veg.\nesparsa', 'Formação\ncampestre\ne pastagem', 'Vegetação\narbustiva', 'Áreas\númidas']
ax.set_yticks(range(5), A.index); ax.set_xticks(range(8), CUR, fontsize=6.5)
ax.xaxis.tick_top(); ax.spines[:].set_visible(False); ax.tick_params(length=0)
cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02); cb.set_label('Acurácia (%)', color=INK2); cb.outline.set_visible(False)
cb.ax.yaxis.set_major_formatter(FMT)
salvar(fig, 'FE_interprete_classe')
