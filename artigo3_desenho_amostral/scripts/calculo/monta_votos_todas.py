# -*- coding: utf-8 -*-
"""rev268 (10/12/2026), decisão da autora: TODAS as interpretações acumuladas a cada revisão ou atualização (tabelas por
coleção: slots 1-3 = coleção de pontos 1, 4-6 = 2, 7-9 = 3), e não só as do grupo que deu a classe final. A classificação
automática (réplica) não é interpretação e fica vazia. Saída: modelagem/dados_originais/colecoes_c11_votos_todas/."""
import sys, glob, os
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
T = './'
SRC = T + 'modelagem/dados_originais/colecoes_c11/'
OUT = T + 'modelagem/dados_originais/colecoes_c11_votos_todas/'
os.makedirs(OUT, exist_ok=True)
for f in sorted(glob.glob(SRC + 'tabela_*.csv')):
    y = int(f[-8:-4])
    a = pd.read_csv(f, low_memory=False, dtype={'TARGETID': int})
    cols = ['id', 'TARGETID', 'CARTA_2', 'BIOMA_250K', 'CLASS_%d' % y, 'BORDA_%d' % y, 'COUNT_%d' % y, 'colecao']
    cols += [c for k in range(1, 10) for c in ('user_%d' % k, 'class_%d_%d' % (y, k), 'border_%d_%d' % (y, k))]
    o = a[cols].copy()
    for k in range(1, 10):
        aut = o['user_%d' % k].astype(str).str.upper().str.contains('AUTOM') | \
              o['class_%d_%d' % (y, k)].astype(str).str.upper().str.contains('AUTOM')
        o.loc[aut, ['user_%d' % k, 'class_%d_%d' % (y, k)]] = None
    o.to_csv(OUT + 'tabela_%d.csv' % y, index=False, encoding='utf-8')
    nv = o[['class_%d_%d' % (y, k) for k in range(1, 10)]].notna().sum(axis=1)
    print(y, len(o), 'interpretações por ponto: média %.2f' % nv.mean(), nv.value_counts().sort_index().to_dict(), flush=True)
