# -*- coding: utf-8 -*-
"""Figura dos Resultados: o que muda nos 85.152 pontos com os ajustes do desenho de amostragem — classe de declividade
(original x NASADEM), bioma (1:500.000 -> 1:250.000 de 2019 e 2019 -> 2025) e lagoas sem pontos (amostra complementar)."""
import sys, json, glob
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon

T = './'
EXT = './dados_originais/acuracia_oficial_colecoes/'
INK2 = '#52514e'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'savefig.dpi': 300, 'savefig.bbox': 'tight'})
fmt = lambda n: f'{n:,}'.replace(',', '.')

p = pd.read_csv(T + 'dados_originais/mapbiomas_85k_col5_points_w_edge_and_edited_v3.csv', low_memory=False,
                usecols=['TARGETID', 'LAT', 'LON', 'DECLIVIDAD', 'BIOMA_250K', 'BIOMA_500K'])
n = pd.read_csv(T + 'dados_originais/declividade_nasadem/declividade_85k_pontos.csv', usecols=['TARGETID', 'classe_decliv'])
p = p.merge(n, on='TARGETID', how='left')
p['d0'] = p.DECLIVIDAD.str[1].astype(int)
p['d1'] = p.classe_decliv.astype(int)
b5 = p.BIOMA_500K.astype(str).str.upper().str.strip()
b2 = p.BIOMA_250K.astype(str).str.upper().str.strip()
p['bio_500_250'] = b5 != b2
bio = {}
for f in sorted(glob.glob(EXT + 'acc_mapbiomas_*.csv')):
    b = pd.read_csv(f, usecols=['TARGETID', 'BioNB']).dropna()
    for tid, v in zip(b.TARGETID, b.BioNB):
        bio.setdefault(int(tid), int(v))
BN = {1: 'AMAZÔNIA', 2: 'CAATINGA', 3: 'CERRADO', 4: 'MATA ATLÂNTICA', 5: 'PAMPA', 6: 'PANTANAL'}
b25 = p.TARGETID.map(lambda t: BN.get(bio.get(int(t))))
p['bio_2019_2025'] = b25.notna() & (b25 != b2)

rar = set(pd.read_csv(T + 'resultados/pontos_classes_raras_excluidos.csv').TARGETID)
p['rara'] = p.TARGETID.isin(rar)
igual = p[p.d0 == p.d1]
up = p[p.d1 > p.d0]
dn = p[p.d1 < p.d0]
bA = p[p.bio_500_250]
bB = p[p.bio_2019_2025]
bR = p[p.rara]
print(len(igual), len(up), len(dn), len(bA), len(bB))

sc = json.load(open(T + 'dados_originais/super_cartas.geojson', encoding='utf-8'))
LAG = {
    'Patos': [[-51.40, -30.15], [-50.95, -30.25], [-50.55, -30.75], [-50.70, -31.10], [-51.20, -31.55], [-51.70, -31.95],
              [-52.05, -32.12], [-52.20, -32.05], [-52.30, -31.80], [-51.95, -31.35], [-51.55, -31.00], [-51.30, -30.70],
              [-51.45, -30.35]],
    'Mirim': [[-52.75, -32.15], [-52.45, -32.25], [-52.80, -32.80], [-53.20, -33.20], [-53.55, -33.75], [-53.75, -33.55],
              [-53.45, -32.95], [-53.10, -32.45]],
    'Mangueira': [[-52.95, -32.95], [-52.75, -33.05], [-53.15, -33.55], [-53.45, -33.70], [-53.55, -33.55], [-53.25, -33.15]]}
C_IG, C_UP, C_DN, C_BA, C_BB, C_LAG, C_R = '#c4c3be', '#eb6834', '#1baf7a', '#2a2a7a', '#d6336c', '#16a3b8', '#e09b00'

fig, ax = plt.subplots(figsize=(7.4, 7.6))
for f in sc['features']:
    xy = np.array(f['geometry']['coordinates'][0])
    ax.plot(xy[:, 0], xy[:, 1], color='#bdbcb7', lw=0.3, zorder=1)
ax.scatter(igual.LON, igual.LAT, s=0.35, color=C_IG, lw=0, zorder=2)
mud = pd.concat([up, dn])
ax.scatter(mud.LON, mud.LAT, s=0.35, color=C_UP, lw=0, zorder=3)
ax.scatter(bA.LON, bA.LAT, s=4, color=C_BA, lw=0.2, edgecolor='white', zorder=5)
ax.scatter(bB.LON, bB.LAT, s=4, color=C_BB, lw=0.2, edgecolor='white', zorder=6)
for xy in LAG.values():
    ax.add_patch(Polygon(xy, closed=True, fc=C_LAG, ec='white', lw=0.4, zorder=7))
ax.set_xlim(-74.5, -33.5); ax.set_ylim(-34.5, 6); ax.set_aspect('equal'); ax.axis('off')
ins = ax.inset_axes([0.0, 0.03, 0.33, 0.33])
for f in sc['features']:
    xy = np.array(f['geometry']['coordinates'][0])
    ins.plot(xy[:, 0], xy[:, 1], color='#bdbcb7', lw=0.4)
z = p[p.LON.between(-54.3, -49.8) & p.LAT.between(-34.0, -29.5)]
ins.scatter(z.LON, z.LAT, s=1.2, color='#9b9a95', lw=0)
for xy in LAG.values():
    ins.add_patch(Polygon(xy, closed=True, fc=C_LAG, ec='white', lw=0.5))
ins.set_xlim(-54.3, -49.8); ins.set_ylim(-34.0, -29.5); ins.set_aspect('equal'); ins.set_xticks([]); ins.set_yticks([])
for sp in ins.spines.values():
    sp.set_color('#9b9a95'); sp.set_linewidth(0.6)
ins.set_title('Lagoas dos Patos, Mirim e Mangueira', fontsize=6, color=INK2, pad=2)
ax.indicate_inset_zoom(ins, edgecolor='#9b9a95', lw=0.6)
leg = [Line2D([], [], ls='', marker='o', ms=5, color=C_IG), Line2D([], [], ls='', marker='o', ms=5, color=C_UP), Line2D([], [], ls='', marker='o', ms=5.5, color=C_BA, mec='white'),
       Line2D([], [], ls='', marker='o', ms=5.5, color=C_BB, mec='white'), Patch(fc=C_LAG, ec='white')]
sem = igual[~(igual.bio_500_250 | igual.bio_2019_2025)]
lab = ['Sem alteração (%s)' % fmt(len(sem)),
       'Declividade: mudou de classe (%s)' % fmt(len(up) + len(dn)),
       'Bioma: mudou do limite 1:500.000 para o de 1:250.000 de 2019 (%s)' % fmt(len(bA)),
       'Bioma: mudou do limite de 2019 para o de 2025 (%s)' % fmt(len(bB)),
       'Lagoas sem pontos: recebem 164 pontos da amostra complementar']
ax.legend(leg, lab, loc='upper left', frameon=False, fontsize=7, bbox_to_anchor=(0.02, 0.0), ncol=1)
for ext in ('png', 'svg'):
    fig.savefig(T + 'figuras/F4_10_pontos_alteracoes.' + ext)
print('ok')
