# -*- coding: utf-8 -*-
# rev298 (11/12/2026): Figura 3.2 do Artigo 2 refeita (comentário "refazer"): (a) pontos por bioma, com o número de pontos;
# (b) pontos pelo estrato do ESA WorldCover 2021; limites dos biomas de 2019 (IBGE 1:250.000), 15 cm, Times 8 pt.
import sys; sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd, geopandas as gpd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 8})
B = './'
p = pd.read_csv(B + 'worldcover_pontos_brasil_2000.csv')
p = gpd.GeoDataFrame(p, geometry=gpd.points_from_xy(p.longitude, p.latitude), crs='EPSG:4674')
g = gpd.read_file('./dados_externos/lm_bioma_250.shp').to_crs('EPSG:4674')
NB = {1: 'Amazônia', 2: 'Caatinga', 3: 'Cerrado', 4: 'Mata Atlântica', 5: 'Pampa', 6: 'Pantanal'}
CB = {1: '#b5d6a7', 2: '#f6e3a1', 3: '#e2c4a0', 4: '#9fd3cf', 5: '#e9e9c4', 6: '#bcc9ea'}
g['nome'] = g.CD_Bioma.map(NB)
j = gpd.sjoin_nearest(p, g[['CD_Bioma', 'geometry']], how='left'); j = j[~j.index.duplicated()]
n = j.CD_Bioma.value_counts().to_dict(); print('pontos por bioma:', {NB[k]: v for k, v in n.items()})
WC = [(10, 'Cobertura arbórea', '#006400'), (20, 'Vegetação arbustiva', '#ffbb22'), (30, 'Formação campestre e pastagem', '#e0d000'),
      (40, 'Lavoura', '#f096ff'), (50, 'Área urbanizada', '#fa0000'), (60, 'Solo exposto ou veg. esparsa', '#8c8c8c'),
      (80, 'Corpos d’água permanentes', '#0064c8'), (90, 'Áreas úmidas', '#0096a0')]
print('pontos por estrato:', p.wc2021.value_counts().sort_index().to_dict())
fig, (a1, a2) = plt.subplots(1, 2, figsize=(15 / 2.54, 9.2 / 2.54))
fig.subplots_adjust(left=0.065, right=0.995, top=0.99, bottom=0.31, wspace=0.03)
for k in NB: g[g.CD_Bioma == k].plot(ax=a1, color=CB[k], edgecolor='#7a7a7a', lw=.3)
a1.scatter(p.longitude, p.latitude, s=1.2, color='#222222', lw=0)
g.plot(ax=a2, color='#f2f2f2', edgecolor='#7a7a7a', lw=.3)
for c, lab, cor in WC:
    d = p[p.wc2021 == c]; a2.scatter(d.longitude, d.latitude, s=1.6, color=cor, lw=0)
for a, t in ((a1, '(a)'), (a2, '(b)')):
    a.set_xlim(-74.5, -34); a.set_ylim(-34.5, 5.6); a.set_aspect('equal')
    a.set_xticks([-70, -60, -50, -40]); a.set_yticks([0, -10, -20, -30])
    a.set_xticklabels([f'{abs(x)}° O' for x in [-70, -60, -50, -40]]); a.set_yticklabels(['0°'] + [f'{abs(y)}° S' for y in [-10, -20, -30]])
    a.tick_params(length=2, labelsize=7, pad=1); a.grid(color='#d0d0d0', lw=.3); a.set_axisbelow(True)
    for s in a.spines.values(): s.set_linewidth(.5); s.set_color('#7a7a7a')
    a.text(0.03, 0.97, t, transform=a.transAxes, va='top')
a2.set_yticklabels([])
# escala (1° de longitude a 25° S ≈ 101 km) e norte
x0, y0 = -72.5, -32.5; dx = 1000 / 101.0
a1.plot([x0, x0 + dx], [y0, y0], color='k', lw=1.2); a1.text(x0 + dx / 2, y0 + 0.7, '1.000 km', ha='center', fontsize=7)
a1.annotate('N', xy=(-37, 3.8), xytext=(-37, 0.5), ha='center', fontsize=8, arrowprops=dict(arrowstyle='-|>', color='k', lw=.8))
h1 = [Patch(facecolor=CB[k], edgecolor='#7a7a7a', lw=.3, label=f'{NB[k]} ({n.get(k, 0)})') for k in NB]
h2 = [Line2D([], [], ls='', marker='o', ms=3.5, color=cor, label=lab) for c, lab, cor in WC]
fig.legend(handles=h1, loc='lower left', bbox_to_anchor=(0.04, 0.0), ncol=2, frameon=False, handlelength=1.2, columnspacing=1.0,
           title='Bioma (número de pontos)', title_fontsize=8, alignment='left')
fig.legend(handles=h2, loc='lower left', bbox_to_anchor=(0.47, 0.0), ncol=2, frameon=False, handletextpad=.1, columnspacing=.5,
           title='Estrato do ESA WorldCover 2021', title_fontsize=8, alignment='left', fontsize=7)
for ext in ('png', 'svg'): fig.savefig(B + 'figuras_artigo2/rev298/F3_2_mapa_pontos.' + ext, dpi=300)
print('ok')
