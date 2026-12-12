# -*- coding: utf-8 -*-
"""Calculadora, parte 3: acurácia global (Brasil, Níveis 1 e 2) de todas as coleções, da 3.1 à 11, com os rótulos mais recentes
(como no procedimento atual), E0 (com votos) e E1 (sem votos). Dados locais: classe do mapa nos pontos por coleção
(resultados/mapa_pontos), rótulos harmonizados (classe final, borda, votos), estratos e pesos do desenho; bioma pelo limite de 2025
(BioNB das extrações da Coleção 11) ou, na falta, BIOMA_250K."""
import sys, glob
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
exec(open('calculadora.py', encoding='utf-8').read().split('linhas = []')[0])   # N2, N1, RARAS, regras, NH0

REF = {'PASTAGEM': 15, 'APICUM': 32, 'CAMPO ALAGADO E ÁREA PANTANOSA': 11, 'FORMAÇÃO SAVÂNICA': 4, 'FORMAÇÃO FLORESTAL': 3,
       'OUTRA ÁREA NÃO VEGETADA': 25, 'LAVOURA TEMPORÁRIA': 19, 'FLORESTA PLANTADA': 9, 'INFRAESTRUTURA URBANA': 24,
       'VEGETAÇÃO URBANA': 25, 'CANA': 20, 'FLORESTA INUNDÁVEL': 6, 'AFLORAMENTO ROCHOSO': 29, 'RESTINGA HERBÁCEA': 50,
       'AQUICULTURA': 31, 'MINERAÇÃO': 30, 'RIO, LAGO E OCEANO': 33, 'LAVOURA PERENE': 36, 'PRAIA E DUNA': 23, 'MANGUE': 5,
       'FORMAÇÃO CAMPESTRE': 12}
EXCL = {'NÃO OBSERVADO', 'ERRO', 'DESMATAMENTO', 'REGENERAÇÃO', 'NÃO CONSOLIDADO'}
N2.update({19: 18, 18: 18, 36: 18, 13: 13, 27: 27})
legr = pd.read_csv(T + 'resultados/legenda_referencia_nivel2.csv', encoding='utf-8-sig')
R1 = dict(zip(legr.rotulo_referencia.str.upper().str.strip(), legr.n1))
pts = pd.read_csv(T + 'dados_originais/mapbiomas_85k_col5_points_w_edge_and_edited_v3.csv', low_memory=False,
                  usecols=['TARGETID', 'AMOSTRAS', 'CARTA_2', 'DECLIVIDAD', 'BIOMA_250K'])
pts = pts[pts.AMOSTRAS.isna()]
bio = {}
for f in sorted(glob.glob(EXT + 'acc_mapbiomas_*.csv')):
    b = pd.read_csv(f, usecols=['TARGETID', 'BioNB']).dropna()
    for tid, v in zip(b.TARGETID, b.BioNB):
        bio.setdefault(int(tid), int(v))
B250 = {'AMAZÔNIA': 1, 'CAATINGA': 2, 'CERRADO': 3, 'MATA ATLÂNTICA': 4, 'PAMPA': 5, 'PANTANAL': 6}
pts['BioNB'] = [bio.get(int(t), B250.get(str(b).upper().strip())) for t, b in zip(pts.TARGETID, pts.BIOMA_250K)]
pts['h0'] = list(zip(pts.CARTA_2, pts.DECLIVIDAD.str[1].astype(int)))
ROT = {}
for f in sorted(glob.glob(T + 'modelagem/dados_originais/colecoes_c11_votos/tabela_*.csv')):
    y = int(f[-8:-4])
    h = pd.read_csv(f, low_memory=False, usecols=['TARGETID', 'CLASS_%d' % y, 'BORDA_%d' % y, 'COUNT_%d' % y] +
                    ['class_%d_%d' % (y, k) for k in (1, 2, 3)])
    h = h.rename(columns={'CLASS_%d' % y: 'ref', 'BORDA_%d' % y: 'borda', 'COUNT_%d' % y: 'v'})
    x = [h['class_%d_%d' % (y, k)].astype(str).str.upper().str.strip().map(R1) for k in (1, 2, 3)]
    h['v1n'] = 1 + ((x[0] == x[1]) | (x[0] == x[2]) | (x[1] == x[2])).astype(int) + ((x[0] == x[1]) & (x[1] == x[2])).astype(int)
    h['maj1'] = np.where((x[0] == x[1]) | (x[0] == x[2]), x[0], np.where(x[1] == x[2], x[1], np.nan))
    h['ref'] = h.ref.astype(str).str.upper().str.strip()
    h = h[(h.borda == 0) & ~h.ref.isin(EXCL)]
    h['r2'] = h.ref.map(REF).map(N2)
    h['v'] = pd.to_numeric(h.v, errors='coerce').clip(1, 3).fillna(1)
    ROT[y] = h[['TARGETID', 'r2', 'v', 'v1n', 'maj1']].dropna(subset=['TARGETID', 'r2', 'v'])
print('rótulos carregados', flush=True)


def calc(col):
    m = pd.read_csv(T + 'resultados/mapa_pontos/mapa_pontos_%s.csv' % col)
    out = []
    for c in [c for c in m.columns if c.startswith('classification_')]:
        y = int(c[-4:])
        if y not in ROT:
            continue
        d = pts.merge(ROT[y], on='TARGETID').merge(m[['TARGETID', c]].rename(columns={c: 'cls'}), on='TARGETID')
        d['m2'] = d.cls.map(N2)
        d = d[~d.m2.isin(RARAS | {27}) & ~d.r2.isin(RARAS) & d.m2.notna() & d.r2.notna()].copy()
        d['r2'] = regras(d)
        d['m1'] = d.m2.map(N1); d['r1'] = d.r2.map(N1)
        d['um'] = 1.0
        r = dict(colecao=col, ano=y, pontos=len(d))
        for nome, vc in (('E0', 'v'), ('E1', 'um')):
            w = d[vc] * np.array([NH0[h] for h in d.h0]) / d.groupby('h0')[vc].transform('sum')
            r[nome + '_l1'] = float((w * (d.m1 == d.r1)).sum() / w.sum())
            r[nome + '_l2'] = float((w * (d.m2 == d.r2)).sum() / w.sum())
        d['v1n'] = d.v1n.fillna(d.v)
        d['r1m'] = np.where(d.maj1.notna(), d.maj1, d.r1)
        w3 = d.v1n * np.array([NH0[h] for h in d.h0]) / d.groupby('h0').v1n.transform('sum')
        r['E3_l1'] = float((w3 * (d.m1 == d.r1)).sum() / w3.sum())
        r['E4_l1'] = float((w3 * (d.m1 == d.r1m)).sum() / w3.sum())
        out.append(r)
    return out


COLS = ['c31', 'c4', 'c41', 'c5', 'c6', 'c7', 'c71', 'c8', 'c9', 'c10', 'c101', 'c11']
res = []
for col in COLS:
    res += calc(col)
    print(col, flush=True)
R = pd.DataFrame(res)
R.to_csv(T + 'resultados/calculadora_todas_colecoes.csv', index=False, encoding='utf-8-sig')
G = R.groupby('colecao', sort=False).agg(anos=('ano', 'size'), inicio=('ano', 'min'), fim=('ano', 'max'),
                                          E0_l1=('E0_l1', 'mean'), E1_l1=('E1_l1', 'mean'), E3_l1=('E3_l1', 'mean'), E4_l1=('E4_l1', 'mean'), E0_l2=('E0_l2', 'mean'), E1_l2=('E1_l2', 'mean'))
G = G.reindex(COLS)
for c in ('E0_l1', 'E1_l1', 'E3_l1', 'E4_l1', 'E0_l2', 'E1_l2'):
    G[c] = (100 * G[c]).round(2)
G['dif_l1'] = (G.E1_l1 - G.E0_l1).round(2); G['dif_E3'] = (G.E3_l1 - G.E0_l1).round(2); G['dif_E4'] = (G.E4_l1 - G.E0_l1).round(2); G['dif_l2'] = (G.E1_l2 - G.E0_l2).round(2)
print(G.to_string())
G.to_csv(T + 'resultados/calculadora_todas_colecoes_resumo.csv', encoding='utf-8-sig')
