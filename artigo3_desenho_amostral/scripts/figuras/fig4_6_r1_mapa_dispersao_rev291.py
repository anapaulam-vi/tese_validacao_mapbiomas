# -*- coding: utf-8 -*-
# rev291 (11/12/2026): Figura 4.6 (R1) — (a) mapa com todos os pontos do mesmo tamanho; (b) acerto acumulado × incerteza (EP dos
# intérpretes) por ponto, com as linhas do 1º quartil do acerto e do 3º quartil da incerteza (limiares.csv). Pedido da autora.
import sys; sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd, geopandas as gpd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter
plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 8, 'axes.formatter.use_locale': False})
T = './'
D = T + 'modelagem/selecao_pontos_revisao_L2_colecoes/'
p = pd.read_csv(D + 'pontos_acuracia_acumulada.csv', encoding='utf-8-sig')
L = pd.read_csv(D + 'limiares.csv').set_index('item').valor
g = gpd.read_file('./dados_externos/lm_bioma_250.shp')
fmt = lambda n: f'{n:,}'.replace(',', '.')
vir = FuncFormatter(lambda v, _: f'{v:.1f}'.replace('.', ','))
Q = [('4', '#CFCFCF', 'Consistentes'), ('3', '#5DADE2', 'Acerto alto, intérpretes discordantes'),
     ('2', '#E6A100', 'Acerto baixo, intérpretes concordantes (provável erro do mapa)'),
     ('1', '#C0392B', 'Revisar a série completa (acerto ≤ 1º quartil e incerteza ≥ 3º quartil)')]
S = 0.6
fig = plt.figure(figsize=(15 / 2.54, 9.6 / 2.54))
a1 = fig.add_axes([0.0, 0.17, 0.52, 0.81]); a2 = fig.add_axes([0.60, 0.25, 0.38, 0.68])
g.boundary.plot(ax=a1, color='#8a8a8a', lw=.3, zorder=1)
h = []
for z, (q, cor, lab) in enumerate(Q):
    d = p[p.quadrante.str.startswith(q)]
    a1.scatter(d.lon, d.lat, s=S, color=cor, lw=0, zorder=2 + z, rasterized=True)
    a2.scatter(d.acc, d.ep, s=S, color=cor, lw=0, zorder=2 + z, rasterized=True)
    h.append((Line2D([], [], ls='', marker='o', ms=4, color=cor), f'{lab}: {fmt(len(d))}'))
a1.set_aspect('equal'); a1.axis('off'); a1.set_xlim(-74.5, -34); a1.set_ylim(-34.5, 5.6)
a1.text(0.02, 0.98, '(a)', transform=a1.transAxes, va='top')
a2.axvline(L['P25_acuracia'], color='#444', lw=.6, ls='--', zorder=9); a2.axhline(L['P75_ep'], color='#444', lw=.6, ls='--', zorder=9)
a2.set_xlim(-0.03, 1.03); a2.set_ylim(-0.01, None)
a2.xaxis.set_major_formatter(vir); a2.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:.2f}'.replace('.', ',')))
a2.set_xlabel('Acerto acumulado do ponto'); a2.set_ylabel('Incerteza (erro-padrão dos intérpretes)')
for s in ('top', 'right'): a2.spines[s].set_visible(False)
a2.text(-0.02, 1.07, '(b)', transform=a2.transAxes, va='top')
h = h[::-1]
fig.legend([a for a, b in h], [b for a, b in h], loc='lower center', ncol=2, frameon=False, fontsize=8, handletextpad=.2,
           columnspacing=1.0, bbox_to_anchor=(0.5, 0.0))
for ext in ('png', 'svg'): fig.savefig(T + 'figuras/F4_6_r1_mapa_dispersao.' + ext, dpi=300)
print('ok', p.ep.max(), p.groupby(pd.cut(p.acc, [0, .2, .4, .6, .8, 1], include_lowest=True)).ep.mean().round(3).to_dict())
