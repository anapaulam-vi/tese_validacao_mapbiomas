# -*- coding: utf-8 -*-
"""Figura 4.2 traduzida para o português: textos da figura original substituídos, mapas preservados."""
from PIL import Image, ImageDraw, ImageFont
SRC = './figuras/F4_2_desenho_amostral_declividade_colecao3.jpg'
OUT = './figuras/F4_2_desenho_amostral_declividade_colecao3_PT.png'
im = Image.open(SRC).convert('RGB'); dr = ImageDraw.Draw(im)
F = lambda s: ImageFont.truetype('C:/Windows/Fonts/arial.ttf', s)
WH = 'white'; K = (40, 40, 40)
def wipe(*b): dr.rectangle(b, fill=WH)
def txt(x, ymid, s, f=22): dr.text((x, ymid), s, font=F(f), fill=K, anchor='lm')
# legenda
for b in [(58, 893, 152, 922), (103, 925, 200, 953), (103, 955, 240, 984), (362, 881, 434, 911), (395, 911, 728, 1098),
          (776, 885, 950, 916), (744, 917, 990, 947), (779, 944, 1001, 1100), (1040, 941, 1336, 1098), (1380, 941, 1702, 1098),
          (1745, 941, 1999, 1098)]:
    wipe(*b)
txt(62, 908, 'Legenda'); txt(106, 939, 'Área ampliada'); txt(106, 970, 'Articulação IBGE')
txt(367, 897, 'Declividade')
for y, s in zip((928, 958, 989, 1020, 1050, 1081), ['Plano (0–3%)', 'Suave ondulado (3–8%)', 'Ondulado (8–20%)',
                                                    'Forte ondulado (20–45%)', 'Montanhoso (45–75%)', 'Escarpado (>75%)']):
    txt(400, y, s)
txt(783, 901, 'Pontos amostrais'); txt(750, 932, 'MapBiomas, Coleção 3 (2015)')
COLS = [(783, (962, 993, 1024, 1054, 1085), ['Formação florestal', 'Formação savânica', 'Mangue', 'Floresta plantada', 'Área úmida']),
        (1043, (957, 988, 1019, 1050, 1081), ['Formação campestre', 'Outra formação não florestal', 'Pastagem', 'Lavoura temporária',
                                              'Lavoura perene']),
        (1383, (957, 988, 1019, 1050, 1081), ['Cana-de-açúcar', 'Mosaico agricultura/pastagem', 'Praia e duna',
                                              'Infraestrutura urbana', 'Outra área não vegetada']),
        (1748, (958, 990, 1021, 1051, 1082), ['Não observado', 'Afloramento rochoso', 'Mineração', 'Apicum', 'Rio, lago e oceano'])]
for x, ys, ss in COLS:
    for y, s in zip(ys, ss):
        f = 22
        while dr.textlength(s, font=F(f)) > (1700 - 1383 if x == 1383 else 1999 - x if x == 1748 else 1336 - x if x == 1043 else 1000 - x) and f > 17:
            f -= 1
        txt(x, y, s, f)
# projeção
wipe(58, 776, 372, 805); wipe(1640, 781, 1960, 812)
txt(64, 790, 'Coordenadas geográficas, WGS 84', 20); dr.text((1950, 796), 'Coordenadas geográficas, WGS 84', font=F(20), fill=K, anchor='rm')
# coordenadas superiores
for y0, y1, xs in [(38, 66, (150, 311, 472, 631)), (45, 73, (1281, 1441, 1602, 1763))]:
    for x, s in zip(xs, ('70,0°O', '60,0°O', '50,0°O', '40,0°O')):
        wipe(x - 52, y0, x + 52, y1); dr.text((x, (y0 + y1) / 2), s, font=F(20), fill=K, anchor='mm')
# coordenadas laterais (giradas)
def vert(xc, yc, s, box):
    wipe(*box)
    t = Image.new('RGB', (120, 30), WH); ImageDraw.Draw(t).text((60, 15), s, font=F(20), fill=K, anchor='mm')
    t = t.rotate(90, expand=True); im.paste(t, (int(xc - 15), int(yc - 60)))
for xc, ys in [(36, (183, 334, 486, 638)), (1945, (187, 339, 490, 641))]:
    for yc, s in zip(ys, ('0,0°', '10,0°S', '20,0°S', '30,0°S')):
        vert(xc, yc, s, (xc - 16, yc - 42, xc + 16, yc + 42))
im.save(OUT); print('ok')
