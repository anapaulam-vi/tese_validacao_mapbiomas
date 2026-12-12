# -*- coding: utf-8 -*-
"""Calculadora da acurácia global (Brasil, Níveis 1 e 2) da Coleção 11, ano a ano, com o procedimento do apêndice de acurácia
e as melhorias ligadas uma de cada vez.
E0  procedimento atual: estratos supercarta x declividade original, peso do desenho x votos, ajuste ao total do estrato,
    exclusão de treinamento, borda (já fora das extrações), rótulos excluídos e classes raras, regras gerais e por bioma.
E1  E0 sem multiplicar o peso pelos votos.
E2  E0 com pós-estratos supercarta x declividade NASADEM e totais recalculados.
Saída: resultados/calculadora_acuracia_c11.csv"""
import sys, glob
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd

T = './'
EXT = './dados_originais/acuracia_oficial_colecoes/'
leg = pd.read_csv(T + 'resultados/legenda_mapa_nivel2.csv', encoding='utf-8-sig')
N2 = dict(zip(leg.codigo_mapa, leg.n2)); N1 = dict(zip(leg.n2, leg.n1))
N2.update({7: 4, 75: 75, 77: 12, 84: 11, 91: 25, 6: 3, 49: 3, 50: 12})
N1.update({4: 1, 3: 1, 75: 22})
RARAS = {5, 13, 23, 25, 29, 30, 31, 32, 75}

# totais dos estratos: original (planilha) e NASADEM
pl = pd.read_excel(T + 'dados_originais/estratificação_mapbiomas_161_cenas_100mil_final_30m.ods', engine='odf',
                   sheet_name='Pixels - Declividade', header=None).iloc[2:129, :7]
pl.columns = ['codigo', 1, 2, 3, 4, 5, 6]
pl = pl.dropna(subset=['codigo']).set_index('codigo').astype(float)
NH0 = {(sc, k): pl.loc[sc, k] for sc in pl.index for k in range(1, 7)}
pw = pd.read_csv(T + 'resultados/pesos_pos_estratificados_nasadem.csv', encoding='utf-8-sig')
k1 = dict(zip(pw.TARGETID, pw.k1)); NG = dict(zip(pw.TARGETID, pw.N_g))


def regras(df):
    m, r, b = df.m2, df.r2.copy(), df.BioNB
    r[(m == 21) & r.isin([15, 18])] = 21
    r[(b == 5) & (r == 15)] = 21
    r[(b == 5) & (r == 4)] = 12
    r[(b == 4) & (m == 12) & (r == 15)] = 12
    pan = (b == 6) & m.isin([11, 12, 33]) & r.isin([11, 12])
    r[pan] = m[pan]
    # rev303: regras do Pantanal do script oficial (c110_final_col11_com_regras.R) que faltavam; a da Caatinga (77) ficou de fora
    r[(b == 6) & m.isin([11, 12]) & (df.r2 == 33)] = m
    cls = df['cls'] if 'cls' in df else df['classification'] if 'classification' in df else None
    if cls is not None:
        r[(b == 6) & (cls == 7) & df.r2.isin([11, 4, 33])] = m
    r[(b == 2) & (r == 11)] = 12
    return r


def oa(df, estrato, NH, votos=True):
    v = df.v if votos else 1.0
    df = df.assign(_w=v)
    res = {}
    for nivel, (mc, rc) in {'l2': ('m2', 'r2'), 'l1': ('m1', 'r1')}.items():
        g = df.assign(_a=(df[mc] == df[rc]) * df._w).groupby(estrato)[['_a', '_w']].sum()
        Nh = np.array([NH[i] for i in g.index])
        res[nivel] = float((Nh * g._a / g._w).sum() / Nh.sum())
    return res


linhas = []
for f in sorted(glob.glob(EXT + 'acc_mapbiomas_*.csv')):
    y = int(f[-8:-4])
    d = pd.read_csv(f, usecols=['TARGETID', 'AMOSTRAS', 'BioNB', 'CARTA_2', 'DECLIVIDAD', 'VAL_PESO', 'classification', 'reference'])
    d = d[d.AMOSTRAS.isna() & d.reference.notna()].copy()
    d['m2'] = d.classification.map(N2); d['r2'] = d.reference.astype(int).map(N2)
    d = d[~d.m2.isin(RARAS) & ~d.r2.isin(RARAS) & d.m2.notna() & d.r2.notna()].copy()
    d['r2'] = regras(d)
    d['m1'] = d.m2.map(N1); d['r1'] = d.r2.map(N1)
    d['v'] = 1 / d.VAL_PESO
    d['h0'] = list(zip(d.CARTA_2, d.DECLIVIDAD.str[1].astype(int)))
    d['g1'] = list(zip(d.CARTA_2, d.TARGETID.map(k1)))
    NHg = {}
    for t, h in zip(d.TARGETID, d.g1):
        NHg[h] = NG[t]
    e0 = oa(d, 'h0', NH0); e1 = oa(d, 'h0', NH0, votos=False); e2 = oa(d, 'g1', NHg)
    linhas.append(dict(ano=y, pontos=len(d), E0_l1=e0['l1'], E0_l2=e0['l2'], E1_l1=e1['l1'], E1_l2=e1['l2'], E2_l1=e2['l1'], E2_l2=e2['l2']))
    print(y, len(d), {k: round(100 * v, 2) for k, v in linhas[-1].items() if k.startswith('E')}, flush=True)
r = pd.DataFrame(linhas)
o = pd.read_csv(T + 'dados_originais/acuracia_oficial_c11/acc_c11_85k_col5_v3_info.csv', low_memory=False, dtype={'year': str})
o = o[(o.id_class_ref == 'Total') & (o.territory == 'Brasil') & (o.year != 'Total')]
o = o.pivot_table(index='year', columns='level', values='GlobalAccuracy')
o.index = o.index.astype(int)
r['oficial_l1'] = r.ano.map(o['l1']); r['oficial_l2'] = r.ano.map(o['l2'])
r.to_csv(T + 'resultados/calculadora_acuracia_c11.csv', index=False, encoding='utf-8-sig')
print((100 * r[[c for c in r.columns if c not in ('ano', 'pontos')]].mean()).round(2))
