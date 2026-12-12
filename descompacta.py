# -*- coding: utf-8 -*-
"""Descompacta, ao lado do original, todos os arquivos .csv.gz do repositório (exceto os pontos do Artigo 1,
que o código lê comprimidos). Os scripts leem os .csv descompactados. Uso: python descompacta.py"""
import gzip, os, shutil

RAIZ = os.path.dirname(os.path.abspath(__file__))
for pasta, _, arquivos in os.walk(RAIZ):
    if '.git' in pasta or os.path.join('artigo1_alternacao', 'dados') in pasta:
        continue
    for a in arquivos:
        if a.endswith('.csv.gz'):
            gz = os.path.join(pasta, a)
            csv = gz[:-3]
            if not os.path.exists(csv):
                with gzip.open(gz, 'rb') as f, open(csv, 'wb') as g:
                    shutil.copyfileobj(f, g)
                print('descompactado:', os.path.relpath(csv, RAIZ))
