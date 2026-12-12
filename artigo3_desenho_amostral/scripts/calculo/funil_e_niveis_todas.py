# rev268: versão com TODAS as interpretações acumuladas (colecoes_c11_votos_todas)
# -*- coding: utf-8 -*-
"""Resultados: (1) funil dos pontos por ano (treinamento, borda, rótulos excluídos, classes raras) e
(2) concordância entre intérpretes recalculada por nível da legenda a partir dos três votos."""
import sys, glob
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
from votos_humanos_todas import validos, categoria

T = './'
EXCL = {'NÃO OBSERVADO', 'ERRO', 'DESMATAMENTO', 'REGENERAÇÃO', 'NÃO CONSOLIDADO'}
RARAS_REF = {'MANGUE', 'APICUM', 'PRAIA E DUNA', 'AQUICULTURA', 'MINERAÇÃO', 'AFLORAMENTO ROCHOSO', 'OUTRA ÁREA NÃO VEGETADA',
             'VEGETAÇÃO URBANA'}
leg = pd.read_csv(T + 'resultados/legenda_referencia_nivel2.csv', encoding='utf-8-sig')
n2 = dict(zip(leg.rotulo_referencia.str.upper().str.strip(), leg.n2))
n1 = dict(zip(leg.rotulo_referencia.str.upper().str.strip(), leg.n1))
pts = pd.read_csv(T + 'dados_originais/mapbiomas_85k_col5_points_w_edge_and_edited_v3.csv', low_memory=False, usecols=['TARGETID', 'AMOSTRAS'])
treino = set(pts.loc[pts.AMOSTRAS.notna(), 'TARGETID'])
fun, niv = [], []
for f in sorted(glob.glob(T + 'modelagem/dados_originais/colecoes_c11_votos_todas/tabela_*.csv')):
    y = int(f[-8:-4])
    h = pd.read_csv(f, low_memory=False, usecols=['TARGETID', 'CLASS_%d' % y, 'BORDA_%d' % y] + ['class_%d_%d' % (y, k) for k in range(1, 10)])
    h = h.rename(columns={'CLASS_%d' % y: 'ref', 'BORDA_%d' % y: 'borda', **{'class_%d_%d' % (y, k): 'v%d' % k for k in range(1, 10)}})
    for c in ['ref'] + ['v%d' % k for k in range(1, 10)]:
        h[c] = h[c].astype(str).str.upper().str.strip()
    tot = len(h)
    a = h[~h.TARGETID.isin(treino)]
    b = a[a.borda.astype(str).isin(['0', '0.0', 'False'])]
    c = b[~b.ref.isin(EXCL)]
    dd = c[~c.ref.isin(RARAS_REF)]
    fun.append(dict(ano=y, total=tot, sem_treinamento=len(a), sem_borda=len(b), sem_rotulos_excluidos=len(c),
                    sem_classes_raras_ref=len(dd)))
    # votos por nível (pontos usados, com os três votos válidos)
    v = validos(dd, n2)
    for nome, mp in (('n2', n2), ('n1', n1)):
        v = v.assign(**{'votos_' + nome: categoria(v, mp)})
    niv.append(dict(ano=y, pontos=len(v),
                    unanime_n2=(v.votos_n2 == 3).mean(), unanime_n1=(v.votos_n1 == 3).mean(),
                    sem_maioria_n2=(v.votos_n2 == 1).mean(), sem_maioria_n1=(v.votos_n1 == 1).mean(),
                    ganham_voto_n1=(v.votos_n1 > v.votos_n2).mean(),
                    sem_maioria_n2_com_maioria_n1=((v.votos_n2 == 1) & (v.votos_n1 >= 2)).mean()))
    print(y, fun[-1], {k: round(val, 3) if isinstance(val, float) else val for k, val in niv[-1].items()}, flush=True)
pd.DataFrame(niv).to_csv(T + 'resultados/concordancia_por_nivel_ano_todas.csv', index=False, encoding='utf-8-sig')
print('ok')
