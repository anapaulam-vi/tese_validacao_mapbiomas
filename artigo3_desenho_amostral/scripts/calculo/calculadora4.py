# -*- coding: utf-8 -*-
"""Calculadora, parte 4: Coleção 11 pelo caminho local (mesma fonte das demais coleções): E0, E1, E2 (NASADEM), E3, E4,
por bioma, e erro-padrão do conjunto dos anos (ponto-ano independente x ponto como conglomerado)."""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
src = open('calculadora3.py', encoding='utf-8').read()
exec(src.split('def calc(col):')[0])   # dados: pts, ROT, N2, N1, R1, RARAS, regras, NH0, k1, NG
BN = {1: 'Amazônia', 2: 'Caatinga', 3: 'Cerrado', 4: 'Mata Atlântica', 5: 'Pampa', 6: 'Pantanal'}
m = pd.read_csv(T + 'resultados/mapa_pontos/mapa_pontos_c11.csv')
lin, bio, base = [], [], []


def pesos(d, est, NH, vc):
    return d[vc] * np.array([NH[h] for h in d[est]]) / d.groupby(est)[vc].transform('sum')


for y in range(1985, 2025):
    c = 'classification_%d' % y
    d = pts.merge(ROT[y], on='TARGETID').merge(m[['TARGETID', c]].rename(columns={c: 'cls'}), on='TARGETID')
    d['m2'] = d.cls.map(N2)
    d = d[~d.m2.isin(RARAS | {27}) & ~d.r2.isin(RARAS) & d.m2.notna() & d.r2.notna()].copy()
    d['r2'] = regras(d)
    d['m1'] = d.m2.map(N1); d['r1'] = d.r2.map(N1); d['um'] = 1.0
    d['v1n'] = d.v1n.fillna(d.v); d['r1m'] = np.where(d.maj1.notna(), d.maj1, d.r1)
    d['g1'] = list(zip(d.CARTA_2, d.TARGETID.map(k1)))
    NHg = {h: NG[t] for t, h in zip(d.TARGETID, d.g1)}
    w0, w1, w2, w3 = pesos(d, 'h0', NH0, 'v'), pesos(d, 'h0', NH0, 'um'), pesos(d, 'g1', NHg, 'v'), pesos(d, 'h0', NH0, 'v1n')
    a1, a2, a1m = (d.m1 == d.r1).astype(float), (d.m2 == d.r2).astype(float), (d.m1 == d.r1m).astype(float)
    R = lambda w, a, msk=None: float((w * a * (1 if msk is None else msk)).sum() / (w * (1 if msk is None else msk)).sum())
    lin.append(dict(ano=y, E0_l1=R(w0, a1), E0_l2=R(w0, a2), E1_l1=R(w1, a1), E1_l2=R(w1, a2), E2_l1=R(w2, a1), E2_l2=R(w2, a2),
                    E3_l1=R(w3, a1), E4_l1=R(w3, a1m)))
    for b, nb in BN.items():
        mk = (d.BioNB == b).astype(float)
        bio.append(dict(ano=y, bioma=nb, E0_l1=R(w0, a1, mk), E0_l2=R(w0, a2, mk), E1_l1=R(w1, a1, mk), E1_l2=R(w1, a2, mk),
                        E2_l1=R(w2, a1, mk), E2_l2=R(w2, a2, mk)))
    base.append(pd.DataFrame({'TARGETID': d.TARGETID, 'h0': d.h0, 'w0': w0, 'a1': a1, 'a2': a2}))
L, B, A = pd.DataFrame(lin), pd.DataFrame(bio), pd.concat(base)
L.to_csv(T + 'resultados/calculadora_c11_brasil.csv', index=False, encoding='utf-8-sig')
B.to_csv(T + 'resultados/calculadora_c11_biomas.csv', index=False, encoding='utf-8-sig')


def ep(A, acol, cluster):
    Rv = (A.w0 * A[acol]).sum() / A.w0.sum()
    Z = A.assign(z=A.w0 * (A[acol] - Rv))
    if cluster:
        Z = Z.groupby(['h0', 'TARGETID'], as_index=False).z.sum()
    g = Z.groupby('h0').z
    n = g.transform('size'); zb = g.transform('mean')
    return float(np.sqrt(((Z.z - zb) ** 2 * n / (n - 1)).where(n > 1, 0).sum()) / A.w0.sum())


E = pd.DataFrame([dict(nivel=n, ep_ind=ep(A, a, False), ep_cong=ep(A, a, True)) for n, a in (('l1', 'a1'), ('l2', 'a2'))])
E['ic_ind'] = 196 * E.ep_ind; E['ic_cong'] = 196 * E.ep_cong; E['razao'] = E.ep_cong / E.ep_ind
E.to_csv(T + 'resultados/calculadora_c11_ep_conglomerado.csv', index=False, encoding='utf-8-sig')
M = 100 * L.drop(columns='ano').mean()
print(M.round(2)); print((M - M['E0_l1']).round(2)[['E1_l1', 'E2_l1', 'E3_l1', 'E4_l1']])
print('L2:', round(M.E1_l2 - M.E0_l2, 2), round(M.E2_l2 - M.E0_l2, 2))
print((100 * B.groupby('bioma')[[c for c in B.columns if c.startswith('E')]].mean()).round(2))
print(E.round(4))
