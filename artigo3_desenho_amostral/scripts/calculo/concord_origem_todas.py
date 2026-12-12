# rev268: versão com TODAS as interpretações acumuladas (colecoes_c11_votos_todas)
import sys, glob
sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
from votos_humanos_todas import validos, categoria
T = './'
EXCL = {'NÃO OBSERVADO', 'ERRO', 'DESMATAMENTO', 'REGENERAÇÃO', 'NÃO CONSOLIDADO'}
RARAS = {'MANGUE', 'APICUM', 'PRAIA E DUNA', 'AQUICULTURA', 'MINERAÇÃO', 'AFLORAMENTO ROCHOSO', 'OUTRA ÁREA NÃO VEGETADA', 'VEGETAÇÃO URBANA'}
leg = pd.read_csv(T + 'resultados/legenda_referencia_nivel2.csv', encoding='utf-8-sig')
n2 = dict(zip(leg.rotulo_referencia.str.upper().str.strip(), leg.n2)); n1 = dict(zip(leg.rotulo_referencia.str.upper().str.strip(), leg.n1))
pts = pd.read_csv(T + 'dados_originais/mapbiomas_85k_col5_points_w_edge_and_edited_v3.csv', low_memory=False, usecols=['TARGETID', 'AMOSTRAS'])
treino = set(pts.loc[pts.AMOSTRAS.notna(), 'TARGETID'])
out = []
for f in sorted(glob.glob(T + 'modelagem/dados_originais/colecoes_c11_votos_todas/tabela_*.csv')):
    y = int(f[-8:-4])
    h = pd.read_csv(f, low_memory=False, usecols=['TARGETID', 'CLASS_%d' % y, 'BORDA_%d' % y, 'colecao'] + ['class_%d_%d' % (y, k) for k in range(1, 10)])
    h = h.rename(columns={'CLASS_%d' % y: 'ref', 'BORDA_%d' % y: 'borda', **{'class_%d_%d' % (y, k): 'v%d' % k for k in range(1, 10)}})
    for c in ['ref'] + ['v%d' % k for k in range(1, 10)]:
        h[c] = h[c].astype(str).str.upper().str.strip()
    h = h[~h.TARGETID.isin(treino) & (h.borda == 0) & ~h.ref.isin(EXCL) & ~h.ref.isin(RARAS)]
    h = validos(h, n2)
    for nome, mp in (('n2', n2), ('n1', n1)):
        h = h.assign(**{'votos_' + nome: categoria(h, mp)})
    h['ano'] = y
    out.append(h[['ano', 'colecao', 'votos_n2', 'votos_n1']])
d = pd.concat(out)
g = d.groupby('colecao').agg(pontos_ano=('ano', 'size'), unanime_n2=('votos_n2', lambda s: (s == 3).mean()), unanime_n1=('votos_n1', lambda s: (s == 3).mean()),
                             sem_maioria_n2=('votos_n2', lambda s: (s == 1).mean()), sem_maioria_n1=('votos_n1', lambda s: (s == 1).mean()))
print((g.assign(**{c: (100 * g[c]).round(1) for c in g.columns if c != 'pontos_ano'})).to_string())
g.to_csv(T + 'resultados/concordancia_por_origem_todas.csv', encoding='utf-8-sig')
