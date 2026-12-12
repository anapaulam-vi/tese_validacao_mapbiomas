# -*- coding: utf-8 -*-
"""Fluxograma da metodologia do Artigo 2."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams.update({'font.family': 'DejaVu Sans', 'savefig.dpi': 300, 'savefig.bbox': 'tight'})
INK, INK2 = '#0b0b0b', '#52514e'
FILL, EDGE = '#eef4fc', '#2a78d6'

etapas = [
    ('Desenho amostral', ['2.000 pontos no Brasil', '8 estratos (ESA', 'WorldCover) × 250', '6 biomas como domínios']),
    ('Interpretação', ['5 intérpretes', 'VHR → Landsat →', 'Sentinel-2 → Multifonte', 'Geo-Wiki e TVI']),
    ('Auditoria', ['Pontos com divergência', 'Causa da divergência', 'Referência consensual']),
    ('Análises', ['Concordância', 'e acurácia', 'Intérpretes ×', 'bioma e classe', 'Classes e causas', 'Modelo misto']),
]
fig, ax = plt.subplots(figsize=(10, 3.3))
ax.set_xlim(0, 103); ax.set_ylim(0, 30); ax.axis('off')
w, gap, x0, y0, h = 21, 5.6, 1, 1, 28
for i, (tit, linhas) in enumerate(etapas):
    x = x0 + i * (w + gap)
    ax.add_patch(FancyBboxPatch((x, y0), w, h, boxstyle='round,pad=0,rounding_size=1.2', fc=FILL, ec=EDGE, lw=0.9))
    ax.text(x + w / 2, y0 + h - 3.6, tit, ha='center', va='center', fontsize=10.5, fontweight='bold', color=INK)
    for k, l in enumerate(linhas):
        ax.text(x + w / 2, y0 + h - 8.6 - k * 3.3, l, ha='center', va='center', fontsize=7.6, color=INK2)
    if i < len(etapas) - 1:
        ax.annotate('', xy=(x + w + gap - 0.6, y0 + h / 2), xytext=(x + w + 0.6, y0 + h / 2),
                    arrowprops=dict(arrowstyle='-|>', color=INK2, lw=1.2, mutation_scale=12))
for ext in ('png', 'svg'):
    fig.savefig(rf'./figuras/F0_fluxograma_metodologia.{ext}')
print('ok')
