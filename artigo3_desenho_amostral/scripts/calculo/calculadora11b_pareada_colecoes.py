# -*- coding: utf-8 -*-
"""rev315 (12/12/2026), parecer crítico C2: margem de erro da diferença pareada ENTRE COLEÇÕES no novo cálculo (1985-2017,
Brasil), mesmos pontos e rótulos; linearização da razão, ponto como conglomerado, estratos do sorteio original.
Usa calc() da calculadora6. Saída: resultados/diferenca_pareada_colecoes.csv"""
import sys, os
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'calculadora6.py'), encoding='utf-8').read().split("COLS = ['c31'")[0]
exec(src)
H0 = dict(zip(pts.TARGETID, pts.h0))
COLS = ['c31', 'c4', 'c41', 'c5', 'c6', 'c7', 'c71', 'c8', 'c9', 'c10', 'c101', 'c11']
est, U = {}, {}
for col in COLS:
    _, _, A = calc(col)
    X = A[(A.ano > 0) & (A.ano <= 2017) & (A.w > 0)].copy()
    X['w'] = X.w / X.groupby('ano').w.transform('sum') / X.ano.nunique()
    X['h0'] = X.TARGETID.map(H0)
    for a in ('a1', 'a2'):
        est[col, a] = float((X.w * X[a]).sum())
        R = (X.w * X[a]).groupby(X.ano).transform('sum') / X.w.groupby(X.ano).transform('sum')
        U[col, a] = (X.w * (X[a] - R)).groupby([X.h0, X.TARGETID]).sum()
    print(col, round(100 * est[col, 'a1'], 2), round(100 * est[col, 'a2'], 2), flush=True)


def ep(S):
    g = S.groupby(level=0); n = g.transform('size'); zb = g.transform('mean')
    return float(np.sqrt(((S - zb) ** 2 * n / (n - 1)).where(n > 1, 0).sum()))


out = []
pares = list(zip(COLS[:-1], COLS[1:])) + [('c31', 'c11'), ('c9', 'c11'), ('c10', 'c11')]
for c0, c1 in pares:
    for a, niv in (('a1', 'Nível 1'), ('a2', 'Nível 2')):
        i = U[c0, a].index.union(U[c1, a].index)
        d = U[c1, a].reindex(i, fill_value=0.0) - U[c0, a].reindex(i, fill_value=0.0)
        dif = 100 * (est[c1, a] - est[c0, a]); me = 196 * ep(d)
        out.append(dict(de=c0, para=c1, nivel=niv, diferenca=dif, margem_diferenca=me,
                        margem_c0=196 * ep(U[c0, a]), margem_c1=196 * ep(U[c1, a]), detectavel=abs(dif) > me))
R = pd.DataFrame(out)
R.round(4).to_csv(T + 'resultados/diferenca_pareada_colecoes.csv', index=False, encoding='utf-8-sig')
print(R.round(3).to_string(index=False))
