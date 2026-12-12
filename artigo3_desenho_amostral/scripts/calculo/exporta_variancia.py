# -*- coding: utf-8 -*-
"""rev269e (11/12/2026): arquivos da seção "Incerteza: amostragem e intérpretes" do painel (substitui a concordância).
Fonte: decomposição da variância da proporção de acerto das interpretações individuais (bootstrap cruzado, método M2,
tabelas por coleção com a compatibilização da legenda), Coleção 11, Brasil, 1985-2024, Níveis 1 e 2, com e sem pontos de borda:
  texto3/modelagem/metodos_incerteza_final{,_L2}/comparacao_harmonizado_colecoes.csv (fonte colecoes_depara, metodo M2)
  .../analise_amostragem_interpretes/concentracao_interpretes.csv (fonte colecoes)
  .../analise_amostragem_interpretes/interpretes_por_nome_detalhe.csv (fonte colecoes)
Intérpretes ANÔNIMOS: nomes e a coluna top1_nome não são exportados; as linhas por intérprete saem ordenadas pela participação.
Saídas: texto3/painel/painel_variancia.json (um registro por nível, borda e ano) e painel_variancia_interpretes.json."""
import sys, os, json
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
M = './modelagem/'
OUT = './painel/'
CODE = open(__file__, encoding='utf-8').read()
NIV = {'Nível 1': M + 'metodos_incerteza_final/', 'Nível 2': M + 'metodos_incerteza_final_L2/'}
BOR = {'v4_sem_borda': 'sem', 'v4': 'com'}


def salva(nome, df, fontes):
    df = df.replace({np.nan: None})
    meta = [{'label': 'exporta_variancia.py', 'value': CODE, 'type': 'code', 'lang': 'python'}, {'label': 'Entradas', 'value': fontes}]
    with open(OUT + nome, 'w', encoding='utf-8') as f:
        json.dump({'columns': list(df.columns), 'rows': df.values.tolist(), 'meta': meta}, f, ensure_ascii=False, separators=(',', ':'))
    print(nome, len(df), round(os.path.getsize(OUT + nome) / 1e6, 2), 'MB')


V, I = [], []
for nv, pasta in NIV.items():
    d = pd.read_csv(pasta + 'comparacao_harmonizado_colecoes.csv')
    d = d[(d.fonte == 'colecoes_depara') & (d.metodo == 'M2') & d.versao.isin(BOR)].copy()
    d['nivel'] = nv; d['borda'] = d.versao.map(BOR)
    d['proporcao_acerto'] = 100 * d.acuracia
    d['ic_inf'] = 100 * d.IC95_inf; d['ic_sup'] = 100 * d.IC95_sup
    d['margem'] = 196 * d.EP
    d['ep_amostragem'] = 100 * np.sqrt(d.VA); d['ep_interpretes'] = 100 * np.sqrt(d.VI)
    d['parcela_interpretes'] = d.PI
    c = pd.read_csv(pasta + 'analise_amostragem_interpretes/concentracao_interpretes.csv')
    c = c[(c.fonte == 'colecoes') & c.versao.isin(BOR)][['versao', 'ano', 'n_interpretes', 'top1', 'n_efetivo', 'gini', 'n_80pct']]
    d = d.merge(c, on=['versao', 'ano'], how='left')
    V.append(d[['nivel', 'borda', 'ano', 'proporcao_acerto', 'ic_inf', 'ic_sup', 'margem', 'ep_amostragem', 'ep_interpretes',
                'parcela_interpretes', 'n_aval', 'n_pontos', 'n_interpretes', 'top1', 'n_efetivo', 'gini', 'n_80pct']])
    x = pd.read_csv(pasta + 'analise_amostragem_interpretes/interpretes_por_nome_detalhe.csv')
    x = x[(x.fonte == 'colecoes') & x.versao.isin(BOR)].copy()
    x['interpretacoes_pct'] = 100 * x.n_aval / x.groupby(['versao', 'ano']).n_aval.transform('sum')
    x['nivel'] = nv; x['borda'] = x.versao.map(BOR)
    x = x.sort_values(['versao', 'ano', 'participacao_pct'], ascending=[True, True, False])
    I.append(x[['nivel', 'borda', 'ano', 'interpretacoes_pct', 'acuracia_pct', 'dif_colegas_pp', 'participacao_pct']])
V = pd.concat(V).round(4); I = pd.concat(I).round(3)
assert 'interprete' not in I.columns
salva('painel_variancia.json', V, 'modelagem/metodos_incerteza_final{,_L2}: comparacao_harmonizado_colecoes.csv, concentracao_interpretes.csv')
salva('painel_variancia_interpretes.json', I, 'modelagem/metodos_incerteza_final{,_L2}/analise_amostragem_interpretes/interpretes_por_nome_detalhe.csv (sem nomes)')
s = V[(V.borda == 'sem') & (V.ano == 2015)]
print(s[['nivel', 'proporcao_acerto', 'margem', 'ep_amostragem', 'ep_interpretes', 'parcela_interpretes', 'n_efetivo']].round(2).to_string(index=False))
