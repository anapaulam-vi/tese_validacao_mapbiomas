# -*- coding: utf-8 -*-
"""Preenche a linha "Melhorias" do fluxograma da autora (imagem original preservada), no mesmo estilo de caixas."""
import sys, textwrap
sys.stdout.reconfigure(encoding='utf-8')
from PIL import Image, ImageDraw, ImageFont

SRC = './scripts/figuras/entrada/fluxograma_autora.png'
OUT = './figuras/F4_1_fluxograma_autora_com_melhorias.png'
im = Image.open(SRC).convert('RGB')
dr = ImageDraw.Draw(im)
BOX = (220, 238, 255)
LINE = im.getpixel((3166, 3200))
F = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 36)

# limpa a área da linha de melhorias (mantém o rótulo "Melhorias" e as linhas divisórias)
Y0, Y1 = 2300, 3585
dr.rectangle((700, Y0, 8279, Y1), fill='white')
for x in (3165, 3166, 3167, 5786, 5787, 5788):
    dr.line((x, Y0, x, Y1), fill=LINE)

COLS = {
    (790, 3150): [
        '1. Limite do IBGE atualizado e declividade recalculada (SRTM 30 m), com dados públicos: novos totais populacionais e '
        'pesos por pós-estratificação',
        '2. Pesos ajustados a cada coleção e ano pelas classes do mapa (supercarta × classe de Nível 2)',
        '3. Pontos nas Lagoas dos Patos, Mirim e Mangueira, no estrato plano da supercarta, com a mesma fração amostral',
        '4. Classes raras integradas aos 85.152 pontos, estáveis entre coleções e distribuídas no espaço (método a definir)'],
    (3200, 5760): [
        '1. Chave de interpretação construída com as equipes de cada bioma, com critérios observáveis e versionada por coleção',
        '2. Triagem automática pela série de NDVI Landsat: classe estável replicada sem revisão, com subamostra de controle',
        '3. Separação das classes hoje agregadas: campo alagado (Pantanal), campos sulinos × pastagem e restingas'],
    (5820, 8250): [
        '1. Agregações de classes explícitas; estimativas com e sem as regras',
        '2. Peso apenas do desenho amostral, sem multiplicar pelos votos',
        '3. Pesos ajustados, dificuldade de interpretação e intérprete nas estimativas (a definir com o Prof. Baumann)',
        '4. Acurácia por ecorregiões de cada bioma',
        '5. Ponto como conglomerado em todos os anos; todas as coleções, da 3.1 à 11'],
}
GAP = 70
for (xa, xb), itens in COLS.items():
    bw = (xb - xa - GAP) // 2
    linhas = [textwrap.wrap(s, 40) for s in itens]
    nrow = (len(itens) + 1) // 2
    rh = [max(len(linhas[k]) for k in range(2 * r, min(2 * r + 2, len(itens)))) * 46 + 70 for r in range(nrow)]
    total = sum(rh) + GAP * (nrow - 1)
    y = Y0 + (Y1 - Y0 - total) // 2
    for r in range(nrow):
        idx = list(range(2 * r, min(2 * r + 2, len(itens))))
        for c, k in enumerate(idx):
            x = xa + c * (bw + GAP) if len(idx) == 2 else xa + (xb - xa - bw) // 2
            dr.rounded_rectangle((x, y, x + bw, y + rh[r]), radius=14, fill=BOX)
            th = len(linhas[k]) * 46
            ty = y + (rh[r] - th) // 2
            for ln in linhas[k]:
                w = dr.textlength(ln, font=F)
                dr.text((x + (bw - w) / 2, ty), ln, fill='black', font=F)
                ty += 46
        y += rh[r] + GAP
im.save(OUT)
print('ok', OUT)
