# -*- coding: utf-8 -*-
"""rev262 (10/12/2026): tabelas de rótulos a partir das TABELAS POR COLEÇÃO (texto3/modelagem/dados_originais/colecoes_c11),
no formato que as calculadoras liam da pasta modelagem/dados_originais/colecoes_c11_votos/: classe final, borda e COUNT (idênticos nas duas fontes) e, em
user_1..3/class_ANO_1..3, os intérpretes HUMANOS da coleção de pontos que deu o rótulo final (col1 -> 1-3, col3 -> 4-6,
col5 -> 7-9); a classificação automática (réplica da coleção anterior) não entra como voto (fica vazia)."""
import sys, glob, os
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
T = './'
SRC = T + 'modelagem/dados_originais/colecoes_c11/'
OUT = T + 'modelagem/dados_originais/colecoes_c11_votos/'
os.makedirs(OUT, exist_ok=True)
G = {'col1': (1, 2, 3), 'col1ofnf': (1, 2, 3), 'col3v2': (4, 5, 6), 'col3v1': (4, 5, 6), 'col5v2': (7, 8, 9), 'col5v1': (7, 8, 9)}
for f in sorted(glob.glob(SRC + 'tabela_*.csv')):
    y = int(f[-8:-4])
    a = pd.read_csv(f, low_memory=False, dtype={'TARGETID': int})
    o = a[['id', 'TARGETID', 'CARTA_2', 'BIOMA_250K', 'CLASS_%d' % y, 'BORDA_%d' % y, 'COUNT_%d' % y, 'colecao']].copy()
    sem = set(a.colecao.unique()) - set(G)
    assert not sem, (y, sem)
    for k in range(3):
        for campo in ('user', 'class', 'border'):
            nome = (lambda q: f'user_{q}') if campo == 'user' else (lambda q, c=campo: f'{c}_{y}_{q}')
            o[nome(k + 1)] = np.select([a.colecao == g for g in G], [a[nome(G[g][k])] for g in G], default=None)
        aut = o['user_%d' % (k + 1)].astype(str).str.upper().str.contains('AUTOM')
        o.loc[aut, ['user_%d' % (k + 1), 'class_%d_%d' % (y, k + 1)]] = None
    o.to_csv(OUT + 'tabela_%d.csv' % y, index=False, encoding='utf-8')
    nv = o[['class_%d_%d' % (y, k) for k in (1, 2, 3)]].notna().sum(axis=1)
    print(y, len(o), 'humanos por ponto:', nv.value_counts().sort_index().to_dict(), flush=True)
