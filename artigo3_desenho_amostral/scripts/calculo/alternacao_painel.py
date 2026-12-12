# -*- coding: utf-8 -*-
"""rev269b (11/12/2026): Alternação (Matos et al., 2025a) para o painel da proposta, com o peso do novo cálculo.
Mesmo método e mesmos dados do Artigo 1 (artigo1_alternation: dados/pontos_<col>.csv.gz, alternation.py, config.py, 27 desconsiderado),
com três mudanças, decididas com a autora em 11/12/2026:
  1. peso = peso do desenho reajustado ao limite atual e à declividade NASADEM (A1; pesos_pos_estratificados_nasadem.csv, coluna w),
     fixo no tempo (a trajetória precisa de um peso por ponto; a pós-estratificação anual pela classe do mapa fica só nas
     métricas anuais);
  2. sem os pontos de treinamento, com o peso recalibrado no estrato NASADEM (supercarta x declividade) para manter a área total;
  3. vegetação urbana da referência -> área urbanizada (24), como no novo cálculo;
  4. pontos de borda: por padrão, o ano em que o ponto é de borda (BORDA_ano = 1 nas tabelas por coleção) é desconsiderado como
     ano não observado no mapa e na referência (como o 27); com BORDA=1, os pontos de borda entram como no Artigo 1 (sufixo _borda).
Regiões: Brasil e biomas pelo limite de 2025 (BioNB), como no novo cálculo. Períodos: série completa e 1985–2017 (comum).
Níveis 1 e 2. Saídas (Mha; componentes anuais em % da área):
  resultados/alternacao_painel_componentes.csv  Quantidade, Alocação, Alternação (mapa e referência)
  resultados/alternacao_painel_transicoes.csv   Alternação por transição (de -> para)
  resultados/alternacao_painel_anuais.csv       acerto/omissão/falso alarme da mudança por par de anos"""
import sys, glob
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
A1 = './'
sys.path.insert(0, A1)
import config as C
C.REF_ROTULO_PARA_L3['VEGETAÇÃO URBANA'] = 24
C._REF_ESQ = {C.esqueleto(k): v for k, v in C.REF_ROTULO_PARA_L3.items()}
import alternation as A
import os, importlib.util
BORDA = os.environ.get('BORDA') == '1'
SUF = '_borda' if BORDA else ''
spec = importlib.util.spec_from_file_location('calc2', A1 + '02_calcular.py')
K2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(K2)

T = './'
EXT = './dados_originais/acuracia_oficial_colecoes/'
pts = pd.read_csv(T + 'dados_originais/mapbiomas_85k_col5_points_w_edge_and_edited_v3.csv', low_memory=False,
                  usecols=['TARGETID', 'AMOSTRAS', 'BIOMA_250K'])
bio = {}
for f in sorted(glob.glob(EXT + 'acc_mapbiomas_*.csv')):
    b = pd.read_csv(f, usecols=['TARGETID', 'BioNB']).dropna()
    for tid, v in zip(b.TARGETID, b.BioNB):
        bio.setdefault(int(tid), int(v))
B250 = {'AMAZÔNIA': 1, 'CAATINGA': 2, 'CERRADO': 3, 'MATA ATLÂNTICA': 4, 'PAMPA': 5, 'PANTANAL': 6}
BN = {1: 'Amazônia', 2: 'Caatinga', 3: 'Cerrado', 4: 'Mata Atlântica', 5: 'Pampa', 6: 'Pantanal'}
pts['bioma'] = [BN.get(bio.get(int(t), B250.get(str(b).upper().strip()))) for t, b in zip(pts.TARGETID, pts.BIOMA_250K)]
W4 = pd.read_csv(T + 'resultados/pesos_pos_estratificados_nasadem.csv', encoding='utf-8-sig', usecols=['TARGETID', 'CARTA_2', 'k1', 'w'])
pts = pts.merge(W4, on='TARGETID')
pts['treino'] = pts.AMOSTRAS.notna()
g = pts.groupby(['CARTA_2', 'k1']).w
pts['wa'] = np.where(pts.treino, 0.0, pts.w * g.transform('sum') / pts.w.where(~pts.treino, 0).groupby([pts.CARTA_2, pts.k1]).transform('sum'))
print('área total (Mha): todos %.1f | sem treino recalibrado %.1f' % (pts.w.sum() * 0.09 / 1e6, pts.wa.sum() * 0.09 / 1e6))
WA = dict(zip(pts.TARGETID, pts.wa)); BIO = dict(zip(pts.TARGETID, pts.bioma))
BD = {}
for f in sorted(glob.glob(T + 'modelagem/dados_originais/colecoes_c11_votos/tabela_*.csv')):
    y = int(f[-8:-4])
    h = pd.read_csv(f, usecols=['TARGETID', 'BORDA_%d' % y])
    BD[y] = dict(zip(h.TARGETID, pd.to_numeric(h['BORDA_%d' % y], errors='coerce').fillna(0)))
print('tabelas de borda:', len(BD), flush=True)

COLS = {'c31': 'c31', 'c4': 'c4', 'c41': 'c41', 'c5': 'c5', 'c6': 'c6', 'c7': 'c7', 'c71': 'c71', 'c8': 'c8', 'c9': 'c9_2023',
        'c10': 'c10', 'c101': 'c101', 'c11': 'c11'}
COMP, TR, AN = [], [], []
for col, arq in COLS.items():
    for periodo, fim in (('Série completa', None), ('1985–2017', 2017)):
        log = []
        df, R3, M3, _, anos = K2.carregar(arq, '', log, 'preencher' if BORDA else 'classe', fim)
        if not BORDA:
            bm = np.column_stack([df.TARGETID.map(BD.get(a, {})).fillna(0).to_numpy() == 1 for a in anos])
            R3 = np.where(bm, C.NA, R3); M3 = np.where(bm, C.NA, M3)
            R3, M3 = A.preencher_na(R3), A.preencher_na(M3)
            vazio = (R3 == C.NA).all(1) | (M3 == C.NA).all(1)
            df, R3, M3 = df[~vazio].reset_index(drop=True), R3[~vazio], M3[~vazio]
        w = df.TARGETID.map(WA).fillna(0).to_numpy() * C.HA_POR_PIXEL
        reg = df.TARGETID.map(BIO).to_numpy()
        for n in (1, 2):
            R, M = K2.para_nivel(R3, n), K2.para_nivel(M3, n)
            for rg in ['Brasil'] + list(BN.values()):
                k = (w > 0) & ((reg == rg) if rg != 'Brasil' else True)
                for X, ds in ((R, 'Referência'), (M, 'Mapa')):
                    r = A.resumo_componentes(X[k], w[k])
                    COMP.append(dict(colecao=col, periodo=periodo, anos='%d–%d' % (anos[0], anos[-1]), nivel=n, regiao=rg,
                                     serie=ds, quantidade=r['QUANTITY'] / 1e6, alocacao=r['ALLOCATION'] / 1e6,
                                     alternacao=r['ALTERNATION'] / 1e6))
                    if periodo == 'Série completa':
                        t = A.transicoes_de_para(X[k], w[k])
                        for de, para, alt in zip(t.FROM, t.TO, t.ALTERNATION):
                            if alt > 0:
                                TR.append(dict(colecao=col, nivel=n, regiao=rg, serie=ds, de=int(de), para=int(para), alternacao=alt / 1e6))
                if periodo == 'Série completa':
                    an = A.componentes_anuais(R[k], M[k], w[k], anos)
                    tot = w[k].sum()
                    for _, x in an.iterrows():
                        AN.append(dict(colecao=col, nivel=n, regiao=rg, inicio=int(x.START), fim=int(x.END),
                                       **{c.lower(): 100 * x[c] / tot for c in A.COMPONENTES}))
        print(col, periodo, anos[0], anos[-1], flush=True)
R = T + 'resultados/'
pd.DataFrame(COMP).to_csv(R + 'alternacao_painel_componentes' + SUF + '.csv', index=False, encoding='utf-8-sig')
pd.DataFrame(TR).to_csv(R + 'alternacao_painel_transicoes' + SUF + '.csv', index=False, encoding='utf-8-sig')
pd.DataFrame(AN).to_csv(R + 'alternacao_painel_anuais' + SUF + '.csv', index=False, encoding='utf-8-sig')
X = pd.DataFrame(COMP)
x = X[(X.regiao == 'Brasil') & (X.periodo == '1985–2017')].pivot_table(index=['colecao', 'nivel'], columns='serie', values='alternacao')
x['razao'] = x['Mapa'] / x['Referência']
print(x.round(1).to_string())
