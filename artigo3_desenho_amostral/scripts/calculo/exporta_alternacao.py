# -*- coding: utf-8 -*-
"""rev269b (11/12/2026): arquivos da seção de Alternação do painel, a partir de alternacao_painel.py
(resultados/alternacao_painel_componentes.csv, _transicoes.csv, _anuais.csv).
Mudança total = Quantidade + Alocação + Alternação (Mha); parcela da Alternação = Alternação / mudança total (%);
razão = Alternação do mapa / Alternação da referência (na linha do mapa).
Componentes por par de anos (% da área): acerto de mudança (mapa e referência mudam para a mesma classe), mudança errada
(os dois mudam, para classes diferentes), mudança omitida (só a referência muda) e falso alarme (só o mapa muda).
Saída: texto3/painel/painel_alternacao*.json"""
import sys, os, json
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
T = './'
R = T + 'resultados/'; OUT = T + 'painel/'
CODE = open(__file__, encoding='utf-8').read()
BORDA = os.environ.get('BORDA') == '1'   # pontos de borda incluídos (alternacao_painel.py com BORDA=1)
SUF = '_borda' if BORDA else ''
COL = {'c31': 'Coleção 3.1', 'c4': 'Coleção 4', 'c41': 'Coleção 4.1', 'c5': 'Coleção 5', 'c6': 'Coleção 6', 'c7': 'Coleção 7',
       'c71': 'Coleção 7.1', 'c8': 'Coleção 8', 'c9': 'Coleção 9', 'c10': 'Coleção 10', 'c101': 'Coleção 10.1', 'c11': 'Coleção 11'}
leg = pd.read_csv(R + 'legenda_mapa_nivel2.csv', encoding='utf-8-sig')
NOME = {(2, int(a)): b for a, b in zip(leg.n2, leg.n2_nome)}
NOME.update({(1, int(a)): b for a, b in zip(leg.n1, leg.n1_nome)})
NOME.update({(2, 13): 'Outras Formações não Florestais', (2, 7): 'Savana Alagável', (2, 77): 'Formação Herbácea e Arbustiva',
             (2, 84): 'Marisma', (2, 91): 'Usina Eólica', (2, 49): 'Restinga Arbórea'})


def salva(nome, df, fontes):
    df = df.replace({np.nan: None})
    meta = [{'label': 'exporta_alternacao.py', 'value': CODE, 'type': 'code', 'lang': 'python'}, {'label': 'Entradas', 'value': fontes}]
    nome = nome.replace('.json', SUF + '.json')
    with open(OUT + nome, 'w', encoding='utf-8') as f:
        json.dump({'columns': list(df.columns), 'rows': df.values.tolist(), 'meta': meta}, f, ensure_ascii=False, separators=(',', ':'))
    print(nome, len(df), round(os.path.getsize(OUT + nome) / 1e6, 2), 'MB')


C = pd.read_csv(R + 'alternacao_painel_componentes' + SUF + '.csv', encoding='utf-8-sig')
C['mudanca_total'] = C.quantidade + C.alocacao + C.alternacao
C['parcela_alternacao'] = 100 * C.alternacao / C.mudanca_total
k = ['colecao', 'periodo', 'nivel', 'regiao']
ref = C[C.serie == 'Referência'].set_index(k).alternacao
C['razao_mapa_referencia'] = [m / ref.get(tuple(x), np.nan) if s == 'Mapa' else np.nan
                              for m, s, x in zip(C.alternacao, C.serie, C[k].values)]
C['colecao'] = C.colecao.map(COL); C['nivel'] = 'Nível ' + C.nivel.astype(str)
C = C[['colecao', 'periodo', 'anos', 'nivel', 'regiao', 'serie', 'quantidade', 'alocacao', 'alternacao', 'mudanca_total',
       'parcela_alternacao', 'razao_mapa_referencia']].round(3)
salva('painel_alternacao.json', C, 'resultados/alternacao_painel_componentes.csv (alternacao_painel.py)')

Tr = pd.read_csv(R + 'alternacao_painel_transicoes' + SUF + '.csv', encoding='utf-8-sig')
Tr['de'] = [NOME.get((n, c), str(c)) for n, c in zip(Tr.nivel, Tr.de)]
Tr['para'] = [NOME.get((n, c), str(c)) for n, c in zip(Tr.nivel, Tr.para)]
Tr['colecao'] = Tr.colecao.map(COL); Tr['nivel'] = 'Nível ' + Tr.nivel.astype(str)
Tr = Tr[Tr.alternacao >= 0.01].round(3)
salva('painel_alternacao_transicoes.json', Tr, 'resultados/alternacao_painel_transicoes.csv (alternacao_painel.py)')

An = pd.read_csv(R + 'alternacao_painel_anuais' + SUF + '.csv', encoding='utf-8-sig')
An = An.rename(columns={'correct_hit': 'acerto_mudanca', 'wrong_hit': 'mudanca_errada', 'miss': 'mudanca_omitida', 'false_alarm': 'falso_alarme'})
An['colecao'] = An.colecao.map(COL); An['nivel'] = 'Nível ' + An.nivel.astype(str)
An = An[['colecao', 'nivel', 'regiao', 'inicio', 'fim', 'acerto_mudanca', 'mudanca_errada', 'mudanca_omitida', 'falso_alarme']].round(3)
salva('painel_alternacao_anuais.json', An, 'resultados/alternacao_painel_anuais.csv (alternacao_painel.py)')
