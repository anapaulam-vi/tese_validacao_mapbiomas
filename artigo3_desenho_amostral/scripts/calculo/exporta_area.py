# -*- coding: utf-8 -*-
"""rev269d (11/12/2026): arquivo da seção "Área por classe" do painel, a partir de resultados/painel_area.csv
(calculadora10_area.py). Áreas em milhões de hectares; margem = 1,96 x erro-padrão da área estimada;
diferenca = área mapeada - área estimada (positivo: o mapa tem mais área que a estimativa pela referência).
BORDA=1 lê e grava as versões com os pontos de borda (sufixo _borda).
Saída: texto3/painel/painel_area.json ({columns, rows, meta}; meta traz este código)."""
import sys, os, json
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
T = './'
R = T + 'resultados/'; OUT = T + 'painel/'
CODE = open(__file__, encoding='utf-8').read()
BORDA = os.environ.get('BORDA') == '1'
SUF = '_borda' if BORDA else ''
COL = {'c31': 'Coleção 3.1', 'c4': 'Coleção 4', 'c41': 'Coleção 4.1', 'c5': 'Coleção 5', 'c6': 'Coleção 6', 'c7': 'Coleção 7',
       'c71': 'Coleção 7.1', 'c8': 'Coleção 8', 'c9': 'Coleção 9', 'c10': 'Coleção 10', 'c101': 'Coleção 10.1', 'c11': 'Coleção 11'}
CALC = {'novo': 'Novo cálculo', 'atual': 'Procedimento atual'}
leg = pd.read_csv(R + 'legenda_mapa_nivel2.csv', encoding='utf-8-sig')
NOME = {(2, int(a)): b for a, b in zip(leg.n2, leg.n2_nome)}
NOME.update({(1, int(a)): b for a, b in zip(leg.n1, leg.n1_nome)})
NOME[(2, 13)] = 'Outras Formações não Florestais'

A = pd.read_csv(R + 'painel_area' + SUF + '.csv', encoding='utf-8-sig')
A['classe'] = [NOME.get((n, int(c)), str(c)) for n, c in zip(A.nivel, A.classe)]
A['colecao'] = A.colecao.map(COL); A['calculo'] = A.calculo.map(CALC); A['nivel'] = 'Nível ' + A.nivel.astype(str)
A['margem_area'] = 1.96 * A.pop('ep_area')
A['diferenca'] = A.area_mapa - A.area_estimada
A['diferenca_pct'] = np.where(A.area_estimada > 0, 100 * A.diferenca / A.area_estimada, np.nan)
A = A[['colecao', 'ano', 'calculo', 'nivel', 'regiao', 'classe', 'area_mapa', 'area_estimada', 'margem_area', 'diferenca',
       'diferenca_pct', 'pontos_mapa']]
A[['area_mapa', 'area_estimada', 'margem_area', 'diferenca']] = A[['area_mapa', 'area_estimada', 'margem_area', 'diferenca']].round(3)
A['diferenca_pct'] = A.diferenca_pct.round(1)
A = A.replace({np.nan: None})
nome = 'painel_area' + SUF + '.json'
meta = [{'label': 'exporta_area.py', 'value': CODE, 'type': 'code', 'lang': 'python'},
        {'label': 'Entradas', 'value': 'resultados/painel_area' + SUF + '.csv (calculadora10_area.py)'}]
with open(OUT + nome, 'w', encoding='utf-8') as f:
    json.dump({'columns': list(A.columns), 'rows': A.values.tolist(), 'meta': meta}, f, ensure_ascii=False, separators=(',', ':'))
print(nome, len(A), round(os.path.getsize(OUT + nome) / 1e6, 2), 'MB')
