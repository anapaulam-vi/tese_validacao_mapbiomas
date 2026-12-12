# -*- coding: utf-8 -*-
"""rev315 (12/12/2026), parecer crítico, ponto C2: margem de erro da DIFERENÇA pareada entre cada melhoria e a reprodução
do procedimento atual (Coleção 11, 1985-2024, Brasil). As duas estimativas usam os mesmos pontos; comparar a diferença com a
margem de uma só estimativa (±0,13/±0,17) não é o teste da diferença.
Estimativas (mesmas definições das calculadoras 4, 5 e 6):
  E0  reprodução: estrato original (supercarta x declividade), peso x votos, regras;
  E2  E0 sem votos;   E1r  E0 sem as regras de harmonização;   A1  estratos supercarta x declividade NASADEM (com votos);
  E1c  compatibilização dos rótulos;   A2  pós-estratos supercarta x classe N2 do mapa (com votos, P0 da calculadora5);   NC  novo cálculo (calculadora6).
Variância: linearização do estimador de razão do período (cada ano com peso 1/40), variável linearizada da diferença
u = z_melhoria - z_E0 somada por ponto (conglomerado), estratos do sorteio original (supercarta x declividade), pesos fixos.
Saída: resultados/diferenca_pareada_c11.csv"""
import sys, os
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'calculadora3.py'), encoding='utf-8').read()
pre = src.split('def calc(col):')[0].replace(
    "    ROT[y] = h[['TARGETID', 'r2', 'v', 'v1n', 'maj1']].dropna(subset=['TARGETID', 'r2', 'v'])",
    "    ROT[y] = h[['TARGETID', 'ref', 'r2', 'v', 'v1n', 'maj1']].dropna(subset=['TARGETID', 'r2', 'v'])")
exec(pre)
O = './dados_originais/gee/'
W4 = pd.read_csv(T + 'resultados/pesos_pos_estratificados_nasadem.csv', encoding='utf-8-sig', usecols=['TARGETID', 'k1', 'w', 'N_g'])
pts = pts.merge(W4, on='TARGETID', how='left')
todos = pd.read_csv(T + 'dados_originais/mapbiomas_85k_col5_points_w_edge_and_edited_v3.csv', low_memory=False,
                    usecols=['TARGETID', 'CARTA_2', 'DECLIVIDAD'])
todos['h0'] = list(zip(todos.CARTA_2, todos.DECLIVIDAD.str[1].astype(int)))
nh = todos.h0.value_counts()
pts['d'] = [NH0[h] / nh[h] for h in pts.h0]
m = pd.read_csv(T + 'resultados/mapa_pontos/mapa_pontos_c11.csv')
px = pd.read_csv(O + 'pixels_classe_mapa_c11.csv'); px['m2'] = px.classe.map(N2)


def pw(d, key, tot, u):
    return u * tot / u.groupby(key).transform('sum')


Z = []          # linhas: TARGETID, h0, ano, calc, w, a1, a2
for y in range(1985, 2025):
    c = 'classification_%d' % y
    d0 = pts.merge(ROT[y], on='TARGETID').merge(m[['TARGETID', c]].rename(columns={c: 'cls'}), on='TARGETID')
    d0['m2'] = d0.cls.map(N2)
    a = d0[~d0.m2.isin(RARAS | {27}) & ~d0.r2.isin(RARAS) & d0.m2.notna() & d0.r2.notna()].copy()
    r_sem = a.r2.copy(); a['r2'] = regras(a)
    a['m1'] = a.m2.map(N1)
    ac1 = (a.m1 == a.r2.map(N1)).astype(float); ac2 = (a.m2 == a.r2).astype(float)
    s1 = (a.m1 == r_sem.map(N1)).astype(float); s2 = (a.m2 == r_sem).astype(float)
    NH = pd.Series([NH0[h] for h in a.h0], index=a.index)
    h0 = pd.Series(a.h0.values, index=a.index)
    w0 = pw(a, h0, NH, a.v); w2 = pw(a, h0, NH, pd.Series(1.0, index=a.index))
    g1 = pd.Series(list(zip(a.CARTA_2, a.k1)), index=a.index)
    wA1 = pw(a, g1, a.N_g, a.v)
    Ng = px[(px.ano == y) & px.m2.notna() & ~px.m2.isin(RARAS | {27})].groupby(['codigo', 'm2']).pixels_900m2.sum()
    gm = pd.Series(list(zip(a.CARTA_2, a.m2)), index=a.index)
    ng = Ng.reindex(pd.MultiIndex.from_arrays([a.CARTA_2, a.m2])).fillna(0.0).values
    u = a.v * a.d
    wA2 = u * ng / u.groupby(gm).transform('sum')
    for nome, w, x1, x2 in (('E0', w0, ac1, ac2), ('E2', w2, ac1, ac2), ('E1r', w0, s1, s2), ('A1', wA1, ac1, ac2),
                            ('A2', wA2, ac1, ac2)):
        Z.append(pd.DataFrame({'TARGETID': a.TARGETID.values, 'h0': a.h0.values, 'ano': y, 'calc': nome,
                               'w': w.values, 'a1': x1.values, 'a2': x2.values}))
    # E1c: compatibilização dos rótulos (C11: vegetação urbana -> 24), com o restante como E0
    cpt = d0.copy(); cpt.loc[cpt.ref == 'VEGETAÇÃO URBANA', 'r2'] = 24
    cpt = cpt[~cpt.m2.isin(RARAS | {27}) & ~cpt.r2.isin(RARAS) & cpt.m2.notna() & cpt.r2.notna()].copy()
    cpt['r2'] = regras(cpt)
    hc = pd.Series(cpt.h0.values, index=cpt.index)
    wc = pw(cpt, hc, pd.Series([NH0[h] for h in cpt.h0], index=cpt.index), cpt.v)
    c2 = (cpt.m2 == cpt.r2).astype(float); c1 = (cpt.m2.map(N1) == cpt.r2.map(N1)).astype(float)
    Z.append(pd.DataFrame({'TARGETID': cpt.TARGETID.values, 'h0': cpt.h0.values, 'ano': y, 'calc': 'E1c',
                           'w': wc.values, 'a1': c1.values, 'a2': c2.values}))
    # novo cálculo (calculadora6)
    n = d0.copy()
    n.loc[n.ref == 'VEGETAÇÃO URBANA', 'r2'] = 24
    n = n[~n.m2.isin(RARAS | {27}) & ~n.r2.isin(RARAS) & n.m2.notna() & n.r2.notna()].copy()
    n['r2'] = regras(n)
    mi = pd.MultiIndex.from_arrays([n.CARTA_2, n.m2])
    wN = n.w * Ng.reindex(mi).fillna(0.0).values / n.w.groupby([n.CARTA_2, n.m2]).transform('sum')
    b2 = (n.m2 == n.r2).astype(float); b1 = ((n.m2.map(N1) == n.r2.map(N1)) | (b2 == 1)).astype(float)
    Z.append(pd.DataFrame({'TARGETID': n.TARGETID.values, 'h0': n.h0.values, 'ano': y, 'calc': 'NC',
                           'w': wN.values, 'a1': b1.values, 'a2': b2.values}))
    print(y, flush=True)
Z = pd.concat(Z, ignore_index=True)
Z = Z[Z.w > 0].copy()
Z['w'] = Z.w / Z.groupby(['calc', 'ano']).w.transform('sum') / 40.0      # média anual: cada ano soma 1/40


def lin(X, acol):
    R = (X.w * X[acol]).groupby(X.ano).transform('sum') / X.w.groupby(X.ano).transform('sum')
    return X.w * (X[acol] - R)                                            # soma dos pesos do período = 1


def ep(U):
    """U: Series da variável linearizada indexada por (h0, TARGETID), já somada por ponto."""
    g = U.groupby(level=0)
    n = g.transform('size'); zb = g.transform('mean')
    return float(np.sqrt(((U - zb) ** 2 * n / (n - 1)).where(n > 1, 0).sum()))


est, Ulin = {}, {}
for cn, X in Z.groupby('calc'):
    for acol in ('a1', 'a2'):
        est[cn, acol] = float((X.w * X[acol]).sum())
        Ulin[cn, acol] = (lin(X, acol)).groupby([X.h0, X.TARGETID]).sum()
out = []
for acol, niv in (('a1', 'Nível 1'), ('a2', 'Nível 2')):
    base = Ulin['E0', acol]
    out.append(dict(nivel=niv, comparacao='E0 (reprodução)', estimativa=100 * est['E0', acol], diferenca=np.nan,
                    margem_estimativa=196 * ep(base), margem_diferenca=np.nan))
    for cn in ('E2', 'E1r', 'E1c', 'A1', 'A2', 'NC'):
        uc = Ulin[cn, acol]
        idx = base.index.union(uc.index)
        dU = uc.reindex(idx, fill_value=0.0) - base.reindex(idx, fill_value=0.0)
        dif = 100 * (est[cn, acol] - est['E0', acol])
        me = 196 * ep(dU)
        out.append(dict(nivel=niv, comparacao=cn, estimativa=100 * est[cn, acol], diferenca=dif,
                        margem_estimativa=196 * ep(uc), margem_diferenca=me, razao=abs(dif) / me))
R = pd.DataFrame(out)
R.round(4).to_csv(T + 'resultados/diferenca_pareada_c11.csv', index=False, encoding='utf-8-sig')
print(R.round(3).to_string(index=False))
