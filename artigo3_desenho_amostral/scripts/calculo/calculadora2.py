# -*- coding: utf-8 -*-
"""Calculadora, parte 2 (Coleção 11): por bioma; votos e classe de referência recalculados no Nível 1; erro-padrão do conjunto
dos anos com ponto-ano independente x ponto como conglomerado.
E0 procedimento atual | E1 sem votos | E2 pós-estratos NASADEM | E3 (Nível 1) votos recalculados no Nível 1 |
E4 (Nível 1) classe de referência pela maioria dos votos agregados no Nível 1 (votos do Nível 1)."""
import sys, glob
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
exec(open('calculadora.py', encoding='utf-8').read().split('linhas = []')[0])   # mapas, regras, totais

HARM = T + 'modelagem/dados_originais/colecoes_c11_votos/'
legr = pd.read_csv(T + 'resultados/legenda_referencia_nivel2.csv', encoding='utf-8-sig')
R1 = dict(zip(legr.rotulo_referencia.str.upper().str.strip(), legr.n1))
BN = {1: 'Amazônia', 2: 'Caatinga', 3: 'Cerrado', 4: 'Mata Atlântica', 5: 'Pampa', 6: 'Pantanal'}


def votos_n1(y):
    h = pd.read_csv(HARM + 'tabela_%d.csv' % y, low_memory=False, usecols=['TARGETID'] + ['class_%d_%d' % (y, k) for k in (1, 2, 3)])
    x = [h['class_%d_%d' % (y, k)].astype(str).str.upper().str.strip().map(R1) for k in (1, 2, 3)]
    v = 1 + ((x[0] == x[1]) | (x[0] == x[2]) | (x[1] == x[2])).astype(int) + ((x[0] == x[1]) & (x[1] == x[2])).astype(int)
    maj = np.where((x[0] == x[1]) | (x[0] == x[2]), x[0], np.where(x[1] == x[2], x[1], np.nan))
    return pd.DataFrame({'TARGETID': h.TARGETID, 'v1n': v, 'maj1': maj})


def pesos(df, estrato, NH, vcol):
    s = df.groupby(estrato)[vcol].transform('sum')
    return df[vcol] * np.array([NH[h] for h in df[estrato]]) / s


def razao(df, w, acerto, dominio=None):
    m = np.ones(len(df), bool) if dominio is None else dominio
    return float((w * acerto * m).sum() / (w * m).sum())


base, lin, bio = [], [], []
for f in sorted(glob.glob(EXT + 'acc_mapbiomas_*.csv')):
    y = int(f[-8:-4])
    d = pd.read_csv(f, usecols=['TARGETID', 'AMOSTRAS', 'BioNB', 'CARTA_2', 'DECLIVIDAD', 'VAL_PESO', 'classification', 'reference'])
    d = d[d.AMOSTRAS.isna() & d.reference.notna()].copy()
    d['m2'] = d.classification.map(N2); d['r2'] = d.reference.astype(int).map(N2)
    d = d[~d.m2.isin(RARAS) & ~d.r2.isin(RARAS) & d.m2.notna() & d.r2.notna()].copy()
    d['r2'] = regras(d)
    d['m1'] = d.m2.map(N1); d['r1'] = d.r2.map(N1)
    d['v'] = 1 / d.VAL_PESO; d['um'] = 1.0
    d = d.merge(votos_n1(y), on='TARGETID', how='left')
    d['v1n'] = d.v1n.fillna(d.v)
    d['r1_maj'] = np.where(d.maj1.notna(), d.maj1, d.r1)
    d['h0'] = list(zip(d.CARTA_2, d.DECLIVIDAD.str[1].astype(int)))
    d['g1'] = list(zip(d.CARTA_2, d.TARGETID.map(k1)))
    NHg = {h: NG[t] for t, h in zip(d.TARGETID, d.g1)}
    w0, w1, w2, w3 = pesos(d, 'h0', NH0, 'v'), pesos(d, 'h0', NH0, 'um'), pesos(d, 'g1', NHg, 'v'), pesos(d, 'h0', NH0, 'v1n')
    a2, a1, a1m = (d.m2 == d.r2).astype(float), (d.m1 == d.r1).astype(float), (d.m1 == d.r1_maj).astype(float)
    lin.append(dict(ano=y, E0_l1=razao(d, w0, a1), E0_l2=razao(d, w0, a2), E1_l1=razao(d, w1, a1), E1_l2=razao(d, w1, a2),
                    E2_l1=razao(d, w2, a1), E2_l2=razao(d, w2, a2), E3_l1=razao(d, w3, a1), E4_l1=razao(d, w3, a1m)))
    for b, nb in BN.items():
        dm = (d.BioNB == b).values
        bio.append(dict(ano=y, bioma=nb, E0_l1=razao(d, w0, a1, dm), E0_l2=razao(d, w0, a2, dm), E1_l1=razao(d, w1, a1, dm),
                        E1_l2=razao(d, w1, a2, dm), E2_l1=razao(d, w2, a1, dm), E2_l2=razao(d, w2, a2, dm)))
    base.append(pd.DataFrame({'ano': y, 'TARGETID': d.TARGETID, 'h0': d.h0, 'w0': w0, 'w1': w1, 'a1': a1, 'a2': a2}))
    print(y, flush=True)

L = pd.DataFrame(lin); B = pd.DataFrame(bio)
L.to_csv(T + 'resultados/calculadora_c11_brasil.csv', index=False, encoding='utf-8-sig')
B.to_csv(T + 'resultados/calculadora_c11_biomas.csv', index=False, encoding='utf-8-sig')
print('\nBrasil, média 1985–2024 (%):'); print((100 * L.drop(columns='ano').mean()).round(2))
print('\nBiomas, média (%):'); print((100 * B.groupby('bioma')[[c for c in B.columns if c.startswith('E')]].mean()).round(2))

# erro-padrão do conjunto dos anos (estimador de razão estratificado, linearização)
A = pd.concat(base)


def ep(A, wcol, acol, cluster):
    R = (A[wcol] * A[acol]).sum() / A[wcol].sum()
    A = A.assign(z=A[wcol] * (A[acol] - R))
    if cluster:
        A = A.groupby(['h0', 'TARGETID'], as_index=False).z.sum()
    g = A.groupby('h0').z
    n = g.transform('size'); zb = g.transform('mean')
    contrib = ((A.z - zb) ** 2 * n / (n - 1)).where(n > 1, 0)
    return R, float(np.sqrt(contrib.sum()) / A[wcol].sum() * (1 if not cluster else 1)) if not cluster else \
        float(np.sqrt(contrib.sum()) / base_wsum[wcol])


base_wsum = {c: A[c].sum() for c in ('w0', 'w1')}
res = []
for wcol, nome in (('w0', 'E0'), ('w1', 'E1')):
    for acol, niv in (('a1', 'Nível 1'), ('a2', 'Nível 2')):
        R, s_ind = ep(A, wcol, acol, False)
        _, s_cl = ep(A, wcol, acol, True)
        res.append(dict(versao=nome, nivel=niv, acuracia=100 * R, ep_independente=100 * s_ind, ep_conglomerado=100 * s_cl,
                        ic95_ind=100 * 1.96 * s_ind, ic95_cong=100 * 1.96 * s_cl, razao_ep=s_cl / s_ind))
res = pd.DataFrame(res)
res.to_csv(T + 'resultados/calculadora_c11_ep_conglomerado.csv', index=False, encoding='utf-8-sig')
print('\nConjunto dos anos:'); print(res.round(3).to_string(index=False))
