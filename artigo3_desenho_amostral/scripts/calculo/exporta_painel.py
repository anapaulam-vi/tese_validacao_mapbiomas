# -*- coding: utf-8 -*-
"""rev269 (11/12/2026): arquivos do painel de acurácia da proposta (Artigo 3), a partir de:
  resultados/painel_matrizes.csv e painel_ep.csv (calculadora9_painel.py), novo_calculo_ic.csv (calculadora6.py),
  novo_calculo_incerteza_resumo_todas.csv (calculadora7_todas.py), novo_calculo_incerteza_c11_anos_todas.csv (calculadora7_anos.py),
  concordancia_classes_anos_todas.csv (concord_classes_anos.py), concordancia_por_nivel_ano_todas.csv (funil_e_niveis_todas.py).
Valores em %. Margem = 1,96 x erro-padrão. Discordâncias de quantidade e alocação (Pontius; Millones, 2011) da matriz anual:
  quantidade = 1/2 x soma |área mapeada - área de referência| das classes; alocação = (100 - acurácia) - quantidade.
Saída: texto3/painel/*.json ({columns, rows, meta}; meta traz este código)."""
import sys, os, json
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
T = './'
R = T + 'resultados/'
OUT = T + 'painel/'
os.makedirs(OUT, exist_ok=True)
CODE = open(__file__, encoding='utf-8').read()
BORDA = os.environ.get('BORDA') == '1'   # pontos de borda incluídos (calculadora9_painel.py com BORDA=1)
SUF = '_borda' if BORDA else ''
COL = {'c31': 'Coleção 3.1', 'c4': 'Coleção 4', 'c41': 'Coleção 4.1', 'c5': 'Coleção 5', 'c6': 'Coleção 6', 'c7': 'Coleção 7',
       'c71': 'Coleção 7.1', 'c8': 'Coleção 8', 'c9': 'Coleção 9', 'c10': 'Coleção 10', 'c101': 'Coleção 10.1', 'c11': 'Coleção 11'}
CALC = {'novo': 'Novo cálculo', 'atual': 'Procedimento atual'}
leg = pd.read_csv(R + 'legenda_mapa_nivel2.csv', encoding='utf-8-sig')
NOME = {(2, int(a)): b for a, b in zip(leg.n2, leg.n2_nome)}
NOME.update({(1, int(a)): b for a, b in zip(leg.n1, leg.n1_nome)})
NOME[(2, 13)] = 'Outras Formações não Florestais'


def salva(nome, df, fontes):
    df = df.replace({np.nan: None})
    meta = [{'label': 'exporta_painel.py', 'value': CODE, 'type': 'code', 'lang': 'python'},
            {'label': 'Entradas', 'value': fontes}]
    nome = nome.replace('.json', SUF + '.json')
    with open(OUT + nome, 'w', encoding='utf-8') as f:
        json.dump({'columns': list(df.columns), 'rows': df.values.tolist(), 'meta': meta}, f, ensure_ascii=False,
                  separators=(',', ':'))
    print(nome, len(df), round(os.path.getsize(OUT + nome) / 1e6, 2), 'MB')


M = pd.read_csv(R + 'painel_matrizes' + SUF + '.csv', encoding='utf-8-sig')
E = pd.read_csv(R + 'painel_ep' + SUF + '.csv', encoding='utf-8-sig')
K = ['colecao', 'ano', 'calculo', 'nivel', 'regiao']

# ---------- acurácia anual, margem da amostragem, quantidade e alocação
lin = M.groupby(K + ['mapa']).p.sum().rename('pm').reset_index()
ref = M.groupby(K + ['ref']).p.sum().rename('pr').reset_index().rename(columns={'ref': 'mapa'})
q = lin.merge(ref, on=K + ['mapa'], how='outer').fillna({'pm': 0, 'pr': 0})
q = (q.assign(d=(q.pm - q.pr).abs()).groupby(K).d.sum() / 2 * 100).rename('quantidade').reset_index()
oa = E[E.estat == 'oa'][K + ['valor', 'ep']].rename(columns={'valor': 'acuracia'})
oa['acuracia'] *= 100
oa['margem_amostragem'] = 196 * oa.pop('ep')
oa = oa.merge(q, on=K)
oa['alocacao'] = 100 - oa.acuracia - oa.quantidade
if not BORDA and os.path.exists(R + 'novo_calculo_incerteza_c11_anos_direto.csv'):
    B = pd.read_csv(R + 'novo_calculo_incerteza_c11_anos_direto.csv', encoding='utf-8-sig')
    rc = [c for c in B.columns if c.endswith('_l1') or c.endswith('_l2')]
    mj = B[B.fonte == 'conjunta'].groupby('ano')[rc].std(ddof=1) * 196
    mj = mj.reset_index().melt(id_vars='ano', var_name='k', value_name='margem_conjunta')
    mj['regiao'] = mj.k.str[:-3].replace({'brasil': 'Brasil'}); mj['nivel'] = mj.k.str[-1].astype(int)
    mj['colecao'] = 'c11'; mj['calculo'] = 'novo'
    oa = oa.merge(mj.drop(columns='k'), on=K, how='left')
else:
    oa['margem_conjunta'] = np.nan
oa = oa.sort_values(K)


def rotula(df):
    df = df.copy()
    df['colecao'] = df.colecao.map(COL); df['calculo'] = df.calculo.map(CALC)
    df['nivel'] = 'Nível ' + df.nivel.astype(str)
    return df


A = rotula(oa)[K + ['acuracia', 'margem_amostragem', 'margem_conjunta', 'quantidade', 'alocacao']].round(3)
salva('painel_acuracia_anual.json', A, 'resultados/painel_matrizes.csv, painel_ep.csv (calculadora9_painel.py); '
      'novo_calculo_incerteza_c11_anos_direto.csv (calculadora7_direto.py, intérpretes pelo estimador direto)')

# ---------- período (média das estimativas anuais) e margens do período
P = oa.groupby(['colecao', 'calculo', 'nivel', 'regiao'])[['acuracia', 'quantidade', 'alocacao']].mean().reset_index()
P['ano_inicial'] = oa.groupby(['colecao', 'calculo', 'nivel', 'regiao']).ano.min().values
P['ano_final'] = oa.groupby(['colecao', 'calculo', 'nivel', 'regiao']).ano.max().values
ic = pd.read_csv(R + 'novo_calculo_ic' + SUF + '.csv', encoding='utf-8-sig')
ic = ic.melt(id_vars=['colecao', 'calculo'], var_name='k', value_name='margem_amostragem')
ic['nivel'] = ic.k.str[-1].astype(int); ic['regiao'] = 'Brasil'
P = P.merge(ic.drop(columns='k'), on=['colecao', 'calculo', 'nivel', 'regiao'], how='left')
S = pd.read_csv(R + 'novo_calculo_incerteza_resumo_todas.csv', encoding='utf-8-sig')
if BORDA:   # bootstrap só sem os pontos de borda
    S = S.iloc[0:0]
S['nivel'] = S.estatistica.str[-1].astype(int)
S['regiao'] = S.estatistica.str[:-3].replace({'brasil': 'Brasil'})
S['calculo'] = 'novo'
sa = S[S.fonte == 'amostragem'].assign(m=lambda x: 1.96 * x.ep)[['colecao', 'calculo', 'nivel', 'regiao', 'm']]
P = P.merge(sa, on=['colecao', 'calculo', 'nivel', 'regiao'], how='left')
P['margem_amostragem'] = P.pop('m').fillna(P.margem_amostragem)   # bootstrap (C11, como no artigo) antes da linearização
SD = pd.read_csv(R + 'novo_calculo_incerteza_resumo_direto.csv', encoding='utf-8-sig')   # rev288: intérpretes pelo estimador direto
if BORDA:
    SD = SD.iloc[0:0]
SD['nivel'] = SD.estatistica.str[-1].astype(int); SD['regiao'] = SD.estatistica.str[:-3].replace({'brasil': 'Brasil'}); SD['calculo'] = 'novo'
sc = SD[SD.fonte == 'conjunta'].assign(margem_conjunta=lambda x: 1.96 * x.ep)[['colecao', 'calculo', 'nivel', 'regiao', 'margem_conjunta']]
P = P.merge(sc, on=['colecao', 'calculo', 'nivel', 'regiao'], how='left')
P = rotula(P)[['colecao', 'calculo', 'nivel', 'regiao', 'ano_inicial', 'ano_final', 'acuracia', 'margem_amostragem',
               'margem_conjunta', 'quantidade', 'alocacao']].round(3)
salva('painel_periodo.json', P, 'painel_acuracia_anual.json; novo_calculo_ic.csv (calculadora6.py, ponto como conglomerado); '
      'novo_calculo_incerteza_resumo_todas.csv (amostragem, calculadora7_todas.py); novo_calculo_incerteza_resumo_direto.csv (conjunta, calculadora7_direto.py)')

# ---------- classes: usuário, produtor, erros de inclusão e omissão, margens
C = E[E.estat.isin(['ua', 'pa'])].copy()
C['classe'] = [NOME.get((n, int(c)), str(c)) for n, c in zip(C.nivel, C.classe)]
C = C.pivot_table(index=K + ['classe'], columns='estat', values=['valor', 'ep']).reset_index()
C.columns = [a if not b else '%s_%s' % (a, b) for a, b in C.columns]
C['usuario'] = 100 * C.valor_ua; C['produtor'] = 100 * C.valor_pa
C['erro_inclusao'] = 100 - C.usuario; C['erro_omissao'] = 100 - C.produtor
C['margem_usuario'] = 196 * C.ep_ua; C['margem_produtor'] = 196 * C.ep_pa
C = rotula(C)[K + ['classe', 'usuario', 'produtor', 'margem_usuario', 'margem_produtor']].round(2)
salva('painel_classes_anual.json', C, 'resultados/painel_ep.csv (calculadora9_painel.py)')

# ---------- composição dos erros (matriz média do período, % da área)
Z = M.groupby(['colecao', 'calculo', 'nivel', 'regiao', 'mapa', 'ref']).p.sum().reset_index()
ny = M.groupby(['colecao', 'calculo', 'nivel', 'regiao']).ano.nunique().rename('ny').reset_index()
Z = Z.merge(ny, on=['colecao', 'calculo', 'nivel', 'regiao'])
Z['proporcao'] = 100 * Z.p / Z.ny
Z['mapa'] = [NOME.get((n, int(c)), str(c)) for n, c in zip(Z.nivel, Z.mapa)]
Z['referencia'] = [NOME.get((n, int(c)), str(c)) for n, c in zip(Z.nivel, Z.ref)]
Z = rotula(Z)[['colecao', 'calculo', 'nivel', 'regiao', 'mapa', 'referencia', 'proporcao']]
Z = Z[Z.proporcao >= 0.0005].round(4)
salva('painel_matriz_periodo.json', Z, 'resultados/painel_matrizes.csv (calculadora9_painel.py)')

if BORDA:
    sys.exit(0)
# ---------- concordância entre intérpretes (não depende dos pontos de borda)
Q = pd.read_csv(R + 'concordancia_classes_anos_todas.csv', encoding='utf-8-sig')
G = pd.read_csv(R + 'concordancia_por_nivel_ano_todas.csv', encoding='utf-8-sig')
tot = []
for n in (2, 1):
    t = G[['ano', 'pontos']].copy(); t['nivel'] = n; t['classe'] = 'Todas as classes'
    u = G['unanime_n%d' % n]; s = G['sem_maioria_n%d' % n]
    t['unanimidade'] = 100 * u; t['sem_maioria'] = 100 * s; t['maioria'] = 100 * (1 - u - s)
    tot.append(t)
for c in ('unanimidade', 'maioria', 'sem_maioria'):
    Q[c] = 100 * Q[c] / Q.pontos
Q = pd.concat(tot + [Q])
Q['nivel'] = 'Nível ' + Q.nivel.astype(str)
Q = Q[['ano', 'nivel', 'classe', 'pontos', 'unanimidade', 'maioria', 'sem_maioria']].round(2)
salva('painel_concordancia.json', Q, 'resultados/concordancia_classes_anos_todas.csv (concord_classes_anos.py); '
      'concordancia_por_nivel_ano_todas.csv (funil_e_niveis_todas.py)')
