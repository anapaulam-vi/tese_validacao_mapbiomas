# -*- coding: utf-8 -*-
"""rev262, opção (b) da autora (10/12/2026): concordância com os intérpretes HUMANOS disponíveis em cada ponto (2 ou 3),
sem a classificação automática. Categoria: 3 = unanimidade (todos os humanos na mesma classe), 2 = maioria (2 de 3),
1 = sem maioria (nenhuma classe com mais da metade dos votos, inclusive 1 x 1 entre dois intérpretes)."""
import numpy as np, pandas as pd


def validos(h, mp):
    """pontos com pelo menos 2 votos humanos, todos na legenda"""
    v = h[['v1', 'v2', 'v3']]
    pres = ~(v.isna() | v.isin(['NAN', 'NONE', '']))   # pandas 3: astype(str) mantém NaN
    ok = (v.isin(mp.keys()) | ~pres).all(axis=1) & (pres.sum(axis=1) >= 2)
    return h[ok]


def categoria(h, mp):
    x = np.stack([h[c].map(mp).astype(float).to_numpy(dtype=float, na_value=np.nan) for c in ('v1', 'v2', 'v3')], 1)
    pres = ~np.isnan(x)
    m = pres.sum(1)
    cnt = np.stack([((x == x[:, [k]]) & pres).sum(1) * pres[:, k] for k in range(3)], 1)
    mx = cnt.max(1)
    return np.where(mx == m, 3, np.where(2 * mx > m, 2, 1))
