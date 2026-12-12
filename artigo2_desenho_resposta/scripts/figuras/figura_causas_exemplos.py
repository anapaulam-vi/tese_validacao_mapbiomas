# -*- coding: utf-8 -*-
"""Figura com exemplos reais de cada causa de divergência (imagens do slide YSSP, slides 18–22)."""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image

MED = r'./dados_externos/imagens_auditoria'
OUT = r'./figuras/F9_exemplos_causas_divergencia'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'savefig.dpi': 300, 'savefig.bbox': 'tight'})
INK, INK2 = '#0b0b0b', '#52514e'


def img(nome, l=0, r=0, t=0, b=0):
    """Abre a imagem aplicando o recorte do slide (frações em 1/100000)."""
    im = Image.open(os.path.join(MED, nome)).convert('RGB')
    w, h = im.size
    return im.crop((int(w * l / 1e5), int(h * t / 1e5), w - int(w * r / 1e5), h - int(h * b / 1e5)))


def vstack(a, b, gap=6):
    w = max(a.width, b.width)
    a = a.resize((w, int(a.height * w / a.width))); b = b.resize((w, int(b.height * w / b.width)))
    out = Image.new('RGB', (w, a.height + b.height + gap), 'white')
    out.paste(a, (0, 0)); out.paste(b, (0, a.height + gap))
    return out


linhas = [
    ('a) Resolução espacial insuficiente', [
        (img('image82.png'), 'Landsat: estrada'),
        (img('image89.png'), 'VHR: cobertura\narbórea')]),
    ('d) Erro do intérprete', [
        (img('image101.png'), 'VHR\nIntérprete: formação campestre\nReferência: lavoura'),
        (img('image88.png'), 'Landsat\nIntérprete: cobertura arbórea\nReferência: formação campestre'),
        (img('image100.png'), 'Erro de definição (VHR)\nIntérprete: lavoura perene\nReferência: vegetação arbustiva')]),
    ('e) Informação insuficiente', [
        (img('image90.png'), 'VHR disponível apenas para 2024'),
        (vstack(img('image96.png', r=74579, b=2752), img('image96.png', l=74579)), 'Imagens de 2020: sem\ninformação suficiente'),
        (img('image77.png'), 'Cobertura de nuvens:\nsem imagem utilizável')]),
    ('b) Mudança intra-anual', [
        (img('image75.png', l=20232, r=22953), 'Sentinel-2: abril'),
        (img('image83.png', l=24021, r=12999), 'VHR: novembro')]),
    ('c) Heterogeneidade subpixel', [
        (img('image104.png'), 'VHR: mistura de\nclasses no pixel'),
        (img('image72.png'), 'VHR: mistura de\nclasses no pixel')]),
]

G = {tit: p for tit, p in linhas}
k = list(G)
LINHAS = [[k[0], k[3], k[4]], [k[1]], [k[2]]]   # a | b | c ; d ; e
W, GAPP, GAPG = 7.5, 0.05, 0.22                 # largura e espaços entre painéis e entre grupos (pol.)
LH, TH, VS = 0.115, 0.20, 0.10                  # linha de legenda, título de grupo, espaço entre linhas
HMAX = min((W - GAPP * (sum(len(G[t]) for t in r) - len(r)) - GAPG * (len(r) - 1)) / sum(im.width / im.height for t in r for im, _ in G[t]) for r in LINHAS)
nlin = lambda s: s.count('\n') + 1
plan, y = [], 0.0
for row in LINHAS:
    asp = [[im.width / im.height for im, _ in G[t]] for t in row]
    n = sum(len(a) for a in asp)
    h = (W - GAPP * (n - len(row)) - GAPG * (len(row) - 1)) / sum(sum(a) for a in asp)
    nl = max(nlin(leg) for t in row for _, leg in G[t])
    y += TH + nl * LH + 0.04
    plan.append((row, asp, h, y, nl)); y += h + VS
H = y
fig = plt.figure(figsize=(W, H))
for row, asp, h, ytop, nl in plan:
    x = 0.0
    for t, a in zip(row, asp):
        fig.text(x / W, 1 - (ytop - nl * LH - 0.06) / H, t, fontsize=8, fontweight='bold', color=INK, ha='left', va='bottom')
        for (im, leg), ai in zip(G[t], a):
            w = ai * h
            ax = fig.add_axes([x / W, 1 - (ytop + h) / H, w / W, h / H]); ax.axis('off')
            ax.imshow(im, aspect='auto'); ax.set_title(leg, fontsize=6.4, color=INK2, pad=2, linespacing=1.15)
            x += w + GAPP
        x += GAPG - GAPP
for ext in ('png', 'svg'):
    fig.savefig(f'{OUT}.{ext}', bbox_inches='tight', pad_inches=0.03)
print('ok', round(H, 2))
