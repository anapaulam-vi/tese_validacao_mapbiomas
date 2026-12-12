# -*- coding: utf-8 -*-
"""rev268: concordância com TODAS as interpretações humanas acumuladas do ponto (até 8). Colunas v1..vK detectadas.
3 = unanimidade (todas na mesma classe); 2 = maioria (uma classe com mais da metade); 1 = sem maioria."""
import re
import numpy as np, pandas as pd


def _vc(h):
    return sorted([c for c in h.columns if re.fullmatch(r'v\d+', c)], key=lambda c: int(c[1:]))


def validos(h, mp):
    """pontos com pelo menos 2 interpretações na legenda; como no E3, a interpretação com rótulo antigo sem correspondência
    na legenda atual (ex.: 'outra formação natural não florestal' da coleção de pontos 1) é descartada, e não o ponto."""
    v = h[_vc(h)]
    return h[v.isin(mp.keys()).sum(axis=1) >= 2]


def categoria(h, mp):
    vc = _vc(h)
    x = np.stack([h[c].map(mp).astype(float).to_numpy(dtype=float, na_value=np.nan) for c in vc], 1)
    pres = ~np.isnan(x)
    m = pres.sum(1)
    cnt = np.stack([((x == x[:, [k]]) & pres).sum(1) * pres[:, k] for k in range(len(vc))], 1)
    mx = cnt.max(1)
    return np.where(mx == m, 3, np.where(2 * mx > m, 2, 1))


def n_interp(h):
    v = h[_vc(h)]
    return (~(v.isna() | v.isin(['NAN', 'NONE', '']))).sum(axis=1)
