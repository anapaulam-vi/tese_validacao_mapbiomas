# -*- coding: utf-8 -*-
"""Figuras das melhorias 2, 3 e 4 do desenho de amostragem (Artigo 3), com dados reais.
F4_3: proporção de área das classes de Nível 2 em 2015, por coleção (motiva o peso por coleção).
F4_4: Lagoas dos Patos, Mirim e Mangueira, com os pontos amostrais e as supercartas (motiva a cobertura do território).
F4_5: número de pontos de validação mapeados em cada classe na Coleção 11 (2015 e 2024), com o limiar de 300 pontos."""
import sys, json
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

BASE = './'
OUT = BASE + 'figuras/'
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e6e5e0'
BLUE, ORANGE, GREEN, AMBER = '#2a78d6', '#eb6834', '#1baf7a', '#eda100'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'savefig.dpi': 300, 'savefig.bbox': 'tight',
                     'axes.edgecolor': '#8a8984', 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2})

leg = pd.read_csv(BASE + 'resultados/legenda_mapa_nivel2.csv', encoding='utf-8-sig')
code2n2 = dict(zip(leg.codigo_mapa, leg.n2_nome))
code2n2.update({7: 'Savana Alagada', 77: 'Formação Herbácea Arbustiva', 84: 'Marisma', 91: 'Parque Eólico'})
ORDEM = ['Formação Florestal', 'Formação Savânica', 'Mangue', 'Floresta Alagável', 'Restinga Arbórea', 'Savana Alagada',
         'Campo Alagado e Área Pantanosa', 'Formação Campestre', 'Apicum', 'Afloramento Rochoso', 'Restinga Herbácea',
         'Formação Herbácea Arbustiva', 'Marisma', 'Outras Formações não Florestais', 'Pastagem', 'Agricultura', 'Silvicultura',
         'Mosaico de Usos', 'Praia, Duna e Areal', 'Área Urbanizada', 'Mineração', 'Usina Fotovoltaica', 'Parque Eólico',
         'Outras Áreas não Vegetadas', 'Rio, Lago e Oceano', 'Aquicultura']
COLS = [('c31', '3'), ('c4', '4'), ('c5', '5'), ('c6', '6'), ('c7', '7'), ('c8', '8'), ('c9', '9'), ('c10', '10'), ('c11', '11')]

# ---------------------------------------------------------------- F4_3
df = pd.read_csv(BASE + 'resultados/contagens/proporcoes_colecao_ano_classe_brasil.csv')
df = df[(df.ano == 2015) & (df.classe != 27) & (df.colecao.isin([c for c, _ in COLS]))].copy()
df['n2'] = df.classe.map(code2n2)
tab = df.groupby(['n2', 'colecao']).pixels.sum().unstack()
tab = tab.div(tab.sum(axis=0), axis=1) * 100
tab = tab.reindex(index=[c for c in ORDEM if c in tab.index], columns=[c for c, _ in COLS])
cmap = LinearSegmentedColormap.from_list('seq', ['#f2f6fc', '#9ec2ee', BLUE, '#16427a'])
fig, ax = plt.subplots(figsize=(6.3, 6.4))
vals = np.log10(tab.values.astype(float) + 1e-3)
im = ax.imshow(np.ma.masked_invalid(np.where(np.isnan(tab.values.astype(float)), np.nan, vals)), cmap=cmap, aspect='auto',
               vmin=-3, vmax=np.log10(60))
for i in range(tab.shape[0]):
    for j in range(tab.shape[1]):
        v = tab.values[i, j]
        if np.isnan(v):
            continue
        s = f'{v:.1f}'.replace('.', ',') if v >= 0.1 else ('<0,1')
        ax.text(j, i, s, ha='center', va='center', fontsize=6.3, color='white' if v >= 5 else INK)
ax.set_xticks(range(len(COLS)), [lab for _, lab in COLS]); ax.xaxis.tick_top(); ax.xaxis.set_label_position('top')
ax.set_xlabel('Coleção do MapBiomas', labelpad=6)
ax.set_yticks(range(tab.shape[0]), tab.index)
ax.set_xticks(np.arange(-.5, len(COLS)), minor=True); ax.set_yticks(np.arange(-.5, tab.shape[0]), minor=True)
ax.grid(which='minor', color='white', linewidth=1.5); ax.tick_params(which='minor', length=0); ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)
ax.text(1.0, -0.035, 'Valores em % da área mapeada em 2015; células vazias: classe ausente na coleção.', transform=ax.transAxes,
        ha='right', va='top', fontsize=6.5, color=INK2)
for ext in ('png', 'svg'):
    fig.savefig(OUT + f'F4_3_proporcao_classes_2015_colecoes.{ext}')
plt.close(fig)
print('F4_3 ok')

# ---------------------------------------------------------------- F4_5
pts = pd.read_csv(BASE + 'dados_originais/mapbiomas_85k_col5_points_w_edge_and_edited_v3.csv',
                  usecols=['TARGETID', 'AMOSTRAS', 'LAT', 'LON', 'CARTA_2'])
mp = pd.read_csv(BASE + 'resultados/mapa_pontos/mapa_pontos_c11.csv', usecols=['TARGETID', 'classification_2015', 'classification_2024'])
m = pts.merge(mp, on='TARGETID')
m = m[m.AMOSTRAS.isna()]
cont = pd.DataFrame({a: m['classification_' + a].map(code2n2).value_counts() for a in ('2015', '2024')}).fillna(0)
cont = cont.drop(index=[i for i in cont.index if i in ('Não Observado',)], errors='ignore')
cont = cont.reindex([c for c in ORDEM if c in cont.index]).fillna(0)
cont = cont.sort_values('2024')
fig, ax = plt.subplots(figsize=(6.3, 5.6))
y = np.arange(len(cont))
ax.barh(y + 0.2, cont['2015'], height=0.38, color='#9ec2ee', label='2015')
ax.barh(y - 0.2, cont['2024'], height=0.38, color=BLUE, label='2024')
ax.set_xscale('log'); ax.set_xlim(0.8, 60000)
ax.axvline(300, color=ORANGE, lw=1.2, ls='--'); ax.text(270, 0.6, 'limiar de classe rara\n(300 pontos)', color=ORANGE, fontsize=7, va='center', ha='right')
from matplotlib.ticker import FuncFormatter
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f'{int(v):,}'.replace(',', '.')))
for yi, (a, b) in enumerate(zip(cont['2015'], cont['2024'])):
    ax.text(max(b, 1) * 1.12, yi - 0.2, f'{int(b):,}'.replace(',', '.'), va='center', fontsize=6.2, color=INK)
ax.set_yticks(y, cont.index)
ax.set_xlabel('Número de pontos de validação mapeados na classe (escala logarítmica)')
ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
for s in ('top', 'right'):
    ax.spines[s].set_visible(False)
ax.legend(frameon=False, loc='lower right', title='Ano do mapa (Coleção 11)', title_fontsize=7)
for ext in ('png', 'svg'):
    fig.savefig(OUT + f'F4_5_pontos_por_classe_c11.{ext}')
plt.close(fig)
cont.to_csv(BASE + 'resultados/pontos_por_classe_c11_2015_2024.csv', encoding='utf-8-sig')
print('F4_5 ok')

# ---------------------------------------------------------------- F4_4 (precisa do GEE)
import os
if os.environ.get('SO_F45'): sys.exit(0)
import ee
ee.Initialize(project='steel-ace-464818-n7')
img = ee.Image('projects/mapbiomas-public/assets/brazil/lulc/collection10/mapbiomas_brazil_collection10_integration_v2').select('classification_2015')
W_, S_, E_, N_ = -54.2, -34.0, -50.0, -29.6
res = 0.004
nx, ny = int((E_ - W_) / res), int((N_ - S_) / res)
arr = ee.data.computePixels({'expression': img.unmask(0), 'fileFormat': 'NUMPY_NDARRAY',
                             'grid': {'dimensions': {'width': nx, 'height': ny},
                                      'affineTransform': {'scaleX': res, 'shearX': 0, 'translateX': W_, 'shearY': 0, 'scaleY': -res, 'translateY': N_},
                                      'crsCode': 'EPSG:4326'}})
a = arr['classification_2015'].astype(int)
rgb = np.ones(a.shape + (3,))
rgb[a > 0] = (0.88, 0.88, 0.86)
rgb[a == 33] = (0.62, 0.76, 0.93)
sc = json.load(open(BASE + 'dados_originais/super_cartas.geojson', encoding='utf-8'))
fig, ax = plt.subplots(figsize=(6.3, 6.6))
ax.imshow(rgb, extent=(W_, E_, S_, N_), interpolation='nearest')
for f in sc['features']:
    code = f['properties']['code'][:7]
    geom = f['geometry']
    polys = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
    for poly in polys:
        xy = np.array(poly[0])
        if xy[:, 0].max() < W_ or xy[:, 0].min() > E_ or xy[:, 1].max() < S_ or xy[:, 1].min() > N_:
            continue
        ax.plot(xy[:, 0], xy[:, 1], color=INK2, lw=0.8)
    cx, cy = np.array(polys[0][0]).mean(axis=0)
    if W_ < cx < E_ and S_ < cy < N_ and code in ('SH-22-Z', 'SI-22-V', 'SH-22-V', 'SH-21-Z'):
        ax.text(cx, cy, code, fontsize=7, color=INK2, ha='center', bbox=dict(fc='white', ec='none', alpha=0.7, pad=1))
sel = pts[(pts.LON.between(W_, E_)) & (pts.LAT.between(S_, N_))]
ax.scatter(sel.LON, sel.LAT, s=2.2, color=INK, lw=0, label='Pontos de validação')
for nome, (x, yv) in {'Lagoa dos Patos': (-51.25, -31.15), 'Lagoa Mirim': (-53.05, -32.75), 'Lagoa Mangueira': (-52.75, -33.25)}.items():
    ax.annotate(nome, (x, yv), xytext=(x + 0.55, yv - 0.15) if nome != 'Lagoa Mirim' else (x - 1.0, yv - 0.6), fontsize=7.5, color=INK,
                arrowprops=dict(arrowstyle='-', color=INK2, lw=0.6))
ax.set_xlim(W_, E_); ax.set_ylim(S_, N_)
ax.set_xlabel('Longitude (°)'); ax.set_ylabel('Latitude (°)')
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
ax.legend(handles=[Patch(color=(0.62, 0.76, 0.93), label='Corpo d’água (MapBiomas, 2015)'),
                   Line2D([], [], color=INK2, lw=0.8, label='Supercartas'),
                   Line2D([], [], marker='o', ls='', color=INK, ms=2.5, label='Pontos de validação')],
          frameon=True, loc='upper left', fontsize=7)
for ext in ('png', 'svg'):
    fig.savefig(OUT + f'F4_4_lagoas_sem_pontos.{ext}')
plt.close(fig)
print('F4_4 ok; pontos no recorte:', len(sel))
