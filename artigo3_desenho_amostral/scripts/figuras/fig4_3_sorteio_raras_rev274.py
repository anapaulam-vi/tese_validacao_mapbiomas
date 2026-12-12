# -*- coding: utf-8 -*-
# rev274 (11/12/2026): Figura 4.3 nova — sorteio das classes raras com números aleatórios permanentes (ilustração esquemática).
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 8, 'axes.formatter.use_locale': False})
OUT = './figuras/F4_3_sorteio_raras_numeros_permanentes'
C, R = 22, 12
rng = np.random.default_rng(86)
u = rng.random((R, C))
cc, rr = np.meshgrid(np.arange(C), np.arange(R))
quadro = (((cc - 6) / 4.2) ** 2 + ((rr - 5.5) / 3.3) ** 2 < 1) | (((cc - 16) / 3.0) ** 2 + ((rr - 7.5) / 2.4) ** 2 < 1)
N = int(quadro.sum()); n1, n2 = 6, 10; L1, L2 = n1 / N, n2 / N
princ = [(2, 2), (10, 9), (19, 3), (7, 6), (15, 8), (20, 10)]
TEAL, TEALD, CORAL, PURP, GRAY = '#9FE1CB', '#0F6E56', '#D85A30', '#534AB7', '#E6E5E0'
fmt = lambda v: f'{v:.3f}'.replace('.', ',')

fig = plt.figure(figsize=(15 / 2.54, 8.6 / 2.54))
gs = fig.add_gridspec(2, 2, height_ratios=[3.2, 1.1], hspace=0.12, wspace=0.08, left=0.02, right=0.98, top=0.95, bottom=0.17)

def grade(ax, L, Lant, titulo):
    for r in range(R):
        for c in range(C):
            ax.add_patch(Rectangle((c + .06, R - 1 - r + .06), .88, .88, fc=TEAL if quadro[r, c] else GRAY,
                                   ec=TEALD if quadro[r, c] else 'none', lw=.3))
            if quadro[r, c] and u[r, c] < L:
                cheio = Lant is None or u[r, c] < Lant
                ax.plot(c + .5, R - 1 - r + .5, 'o', ms=4.2, mfc=CORAL if cheio else 'white', mec=CORAL, mew=1.1)
    for c, r in princ:
        ax.add_patch(Rectangle((c + .27, R - 1 - r + .27), .46, .46, fc=PURP, ec='none'))
    ax.set_xlim(0, C); ax.set_ylim(0, R); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title(titulo, fontsize=8, loc='left', pad=3)

grade(fig.add_subplot(gs[0, 0]), L1, None, f'(a) {n1} pontos: limiar = {n1} ÷ {N} = {fmt(L1)}')
grade(fig.add_subplot(gs[0, 1]), L2, L1, f'(b) {n2} pontos: limiar = {n2} ÷ {N} = {fmt(L2)}')

ax = fig.add_subplot(gs[1, :])
v = np.sort(u[quadro])
ax.axhline(0, color='#888780', lw=.6)
for x in v:
    if x < L1: ax.plot(x, 0, 'o', ms=4.2, mfc=CORAL, mec=CORAL)
    elif x < L2: ax.plot(x, 0, 'o', ms=4.2, mfc='white', mec=CORAL, mew=1.1)
    else: ax.plot(x, 0, '|', ms=7, color=TEALD, mew=.6)
for L, t, ha in ((L1, 'limiar de (a) ', 'right'), (L2, ' limiar de (b)', 'left')):
    ax.axvline(L, color='#444441', lw=.7, ls='--', ymin=.15, ymax=.85)
    ax.text(L, .55, t, ha=ha, va='bottom', fontsize=8)
ax.set_xlim(0, 1); ax.set_ylim(-.6, 1.05); ax.set_yticks([])
ax.set_xticks(np.linspace(0, 1, 11)); ax.set_xticklabels([f'{t:.1f}'.replace('.', ',') for t in np.linspace(0, 1, 11)])
for s in ('left', 'right', 'top'): ax.spines[s].set_visible(False)
ax.set_title('(c) Números aleatórios permanentes dos pixels do quadro', fontsize=8, loc='left', pad=3)

h = [Rectangle((0, 0), 1, 1, fc=TEAL, ec=TEALD, lw=.3),
     plt.Line2D([], [], ls='', marker='o', ms=4.2, mfc=CORAL, mec=CORAL),
     plt.Line2D([], [], ls='', marker='o', ms=4.2, mfc='white', mec=CORAL, mew=1.1),
     Rectangle((0, 0), 1, 1, fc=PURP, ec='none'),
     Rectangle((0, 0), 1, 1, fc=GRAY, ec='none')]
fig.legend(h, ['quadro da classe', 'sorteado em (a)', 'acrescentado em (b)', 'ponto do conjunto principal', 'fora do quadro'],
           loc='lower center', ncol=5, frameon=False, fontsize=8, handlelength=1.2, columnspacing=1.2, bbox_to_anchor=(.5, -.015))
fig.savefig(OUT + '.png', dpi=300); fig.savefig(OUT + '.svg')
print(N, fmt(L1), fmt(L2), int(((u < L1) & quadro).sum()), int(((u < L2) & quadro).sum()))
