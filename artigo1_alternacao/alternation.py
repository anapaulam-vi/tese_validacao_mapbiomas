"""
Métricas de qualidade temporal (Matos et al., 2025; Pontius, 2022).

Entrada de todas as funções:
    X : matriz (n_pontos × n_anos) de códigos de classe de UMA série
        (referência ou mapa), já no nível de legenda desejado.
    w : vetor (n_pontos) com a área de cada ponto (ha).
O código 27 (config.NA) é "Not observed".

Conceitos
---------
Transição: X[t] != X[t+1] num ponto.
Not Alternation (eq. A.9; gain|loss na Fig. 6): X[primeiro ano] != X[último ano].
Alternação (Fig. 6; eq. A.12): Σ transições − Not Alternation.
    É a identidade de Pontius (2022): mudança somada nos intervalos
    = mudança de extensão + alternação.
Quantidade e Alocação (Pontius e Millones, 2011): decomposição da mudança
    de extensão (primeiro × último ano) em discrepância de quantidade
    (0,5 Σ|ganho − perda|) e alocação (o restante).
Componentes "NA" (só aparecem na referência):
    NA allocation  = mudança de extensão em que o primeiro ou o último ano é 27;
    NA alternation = parte da alternação criada por entradas/saídas do 27.

Componentes anuais (Fig. 3, todas as classes) para cada par de anos:
    Correct Stable, Wrong Stable, Miss, False Alarm, Correct Hit, Wrong Hit,
    e No Data (par em que a referência ou o mapa é 27/ausente).
Componentes anuais por classe (Fig. 4): ganho/perda de cada classe.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from config import NA

COMPONENTES = [
    "CORRECT_STABLE", "WRONG_STABLE", "MISS", "FALSE_ALARM",
    "CORRECT_HIT", "WRONG_HIT", "NO_DATA",
]


# =============================================================================
# 0. Anos sem dado
# =============================================================================
def preencher_na(X: np.ndarray) -> np.ndarray:
    """Desconsidera os anos 27: cada um recebe a classe observada anterior
    (ou, no início da série, a primeira observada depois).

    Assim, a transição através de uma lacuna compara a classe de antes com a de
    depois. Pontos sem nenhum ano observado continuam todos 27.
    """
    df = pd.DataFrame(np.where(np.asarray(X) == NA, np.nan, X))
    return df.ffill(axis=1).bfill(axis=1).fillna(NA).to_numpy(dtype=int)


# =============================================================================
# 1. Por ponto: transições, extensão e alternação
# =============================================================================
def componentes_por_ponto(X: np.ndarray) -> pd.DataFrame:
    """Contagens por ponto para uma série (referência ou mapa).

    Colunas:
        N_TRANS, N_TRANS_NA      transições (total; que envolvem 27)
        NOT_ALTERNATION          1 se primeiro != último (eq. A.9 do suplementar)
        NOT_ALTERNATION_NA       idem, com 27 no primeiro ou no último ano
        ALTERNATION              N_TRANS − NOT_ALTERNATION (eq. A.12)
        ALTERNATION_VALID        max(transições sem 27 − extensão sem 27, 0)
        ALTERNATION_NA           ALTERNATION − ALTERNATION_VALID (sempre ≥ 0)
    """
    X = np.asarray(X)
    a, b = X[:, :-1], X[:, 1:]
    muda = a != b
    par_na = (a == NA) | (b == NA)

    n_trans = muda.sum(1)
    n_trans_na = (muda & par_na).sum(1)
    n_trans_val = n_trans - n_trans_na

    ini, fim = X[:, 0], X[:, -1]
    extent = (ini != fim).astype(int)
    extent_na = (extent.astype(bool) & ((ini == NA) | (fim == NA))).astype(int)
    extent_val = extent - extent_na

    alt = n_trans - extent
    alt_val = np.maximum(n_trans_val - extent_val, 0)
    alt_na = alt - alt_val
    assert (alt >= 0).all() and (alt_na >= 0).all()

    return pd.DataFrame({
        "N_TRANS": n_trans, "N_TRANS_NA": n_trans_na,
        "NOT_ALTERNATION": extent, "NOT_ALTERNATION_NA": extent_na,
        "ALTERNATION": alt, "ALTERNATION_VALID": alt_val, "ALTERNATION_NA": alt_na,
    })


# =============================================================================
# 2. Quantidade, Alocação e Alternação em área (Fig. 8)
# =============================================================================
def quantidade_alocacao(ini: np.ndarray, fim: np.ndarray, w: np.ndarray) -> dict:
    """Decompõe a mudança primeiro→último ano (sem 27) em quantidade e alocação."""
    ok = (ini != NA) & (fim != NA)
    tab = (
        pd.DataFrame({"i": ini[ok], "f": fim[ok], "w": w[ok]})
        .pivot_table(index="i", columns="f", values="w", aggfunc="sum", fill_value=0.0)
    )
    classes = sorted(set(tab.index) | set(tab.columns))
    tab = tab.reindex(index=classes, columns=classes, fill_value=0.0).to_numpy()
    diag = np.diag(tab)
    perda = tab.sum(1) - diag
    ganho = tab.sum(0) - diag
    mudanca = tab.sum() - diag.sum()
    quantidade = np.maximum(ganho - perda, 0).sum()  # eq. A.10
    return {"QUANTITY": quantidade, "ALLOCATION": mudanca - quantidade}  # eq. A.11


def resumo_componentes(X: np.ndarray, w: np.ndarray) -> dict:
    """Tabela da Fig. 8 para uma série: áreas (mesma unidade de w)."""
    p = componentes_por_ponto(X)
    qa = quantidade_alocacao(X[:, 0], X[:, -1], w)
    return {
        **qa,
        "NA_ALLOCATION": float((p.NOT_ALTERNATION_NA * w).sum()),
        "ALTERNATION": float((p.ALTERNATION_VALID * w).sum()),
        "NA_ALTERNATION": float((p.ALTERNATION_NA * w).sum()),
        "ALTERNATION_TOTAL": float((p.ALTERNATION * w).sum()),
        "SUM_TRANSITIONS": float((p.N_TRANS * w).sum()),
        "AREA_POINTS_WITH_ALTERNATION": float((w * (p.ALTERNATION > 0)).sum()),
    }


# =============================================================================
# 3. Componentes anuais, todas as classes (Fig. 3 e Fig. 7)
# =============================================================================
def classificar_par(r0, r1, m0, m1) -> np.ndarray:
    """Componente de cada ponto num par de anos (vetorizado)."""
    r0, r1, m0, m1 = map(np.asarray, (r0, r1, m0, m1))
    rm = r0 != r1
    mm = m0 != m1
    out = np.empty(r0.shape, dtype=object)
    out[~rm & ~mm & (r0 == m0)] = "CORRECT_STABLE"
    out[~rm & ~mm & (r0 != m0)] = "WRONG_STABLE"
    out[rm & ~mm] = "MISS"
    out[~rm & mm] = "FALSE_ALARM"
    out[rm & mm & (r0 == m0) & (r1 == m1)] = "CORRECT_HIT"
    out[rm & mm & ~((r0 == m0) & (r1 == m1))] = "WRONG_HIT"
    sem = (r0 == NA) | (r1 == NA) | (m0 == NA) | (m1 == NA)
    out[sem] = "NO_DATA"
    return out


def componentes_anuais(R: np.ndarray, M: np.ndarray, w: np.ndarray, anos) -> pd.DataFrame:
    """Área de cada componente em cada par de anos (linhas = pares)."""
    linhas = []
    for t in range(len(anos) - 1):
        comp = classificar_par(R[:, t], R[:, t + 1], M[:, t], M[:, t + 1])
        areas = pd.Series(w).groupby(comp).sum()
        linhas.append({"START": anos[t], "END": anos[t + 1],
                       **{c: float(areas.get(c, 0.0)) for c in COMPONENTES}})
    return pd.DataFrame(linhas)


# =============================================================================
# 4. Componentes anuais por classe (Fig. 4)
# =============================================================================
# Estado de uma classe k num par: SP (presença estável), L (perda),
# G (ganho), SA (ausência estável).
_FIG4 = {
    # (referência, mapa): componente
    ("SP", "SP"): "CORRECT_STABLE", ("L", "SP"): "MISS", ("G", "SP"): "MISS", ("SA", "SP"): "WRONG_STABLE",
    ("SP", "L"): "FALSE_ALARM", ("L", "L"): "CORRECT_HIT", ("G", "L"): "WRONG_HIT", ("SA", "L"): "FALSE_ALARM",
    ("SP", "G"): "FALSE_ALARM", ("L", "G"): "WRONG_HIT", ("G", "G"): "CORRECT_HIT", ("SA", "G"): "FALSE_ALARM",
    ("SP", "SA"): "WRONG_STABLE", ("L", "SA"): "MISS", ("G", "SA"): "MISS", ("SA", "SA"): "CORRECT_STABLE",
}


_ESTADOS = ["SP", "L", "G", "SA"]
_COMP_CLASSE = [c for c in COMPONENTES if c != "NO_DATA"]
# Tabela 4×4 (estado ref × estado mapa) -> índice do componente.
_LUT = np.array([[_COMP_CLASSE.index(_FIG4[(r, m)]) for m in _ESTADOS] for r in _ESTADOS])


def _estado(x0, x1, k) -> np.ndarray:
    """0=SP, 1=L, 2=G, 3=SA (índices de _ESTADOS)."""
    p0, p1 = x0 == k, x1 == k
    return np.select([p0 & p1, p0 & ~p1, ~p0 & p1], [0, 1, 2], 3)


def componentes_anuais_classe(R, M, w, anos, classes) -> pd.DataFrame:
    """Área por componente (Fig. 4) para cada classe e par de anos."""
    linhas = []
    for t in range(len(anos) - 1):
        r0, r1, m0, m1 = R[:, t], R[:, t + 1], M[:, t], M[:, t + 1]
        ok = ~((r0 == NA) | (r1 == NA) | (m0 == NA) | (m1 == NA))
        r0, r1, m0, m1, wk = r0[ok], r1[ok], m0[ok], m1[ok], w[ok]
        for k in classes:
            if k == NA:
                continue
            er, em = _estado(r0, r1, k), _estado(m0, m1, k)
            areas = np.bincount(_LUT[er, em], weights=wk, minlength=len(_COMP_CLASSE))
            linhas.append({
                "START": anos[t], "END": anos[t + 1], "CLASS": int(k),
                "REF_GAIN": float(wk[er == 2].sum()), "REF_LOSS": float(wk[er == 1].sum()),
                "MAP_GAIN": float(wk[em == 2].sum()), "MAP_LOSS": float(wk[em == 1].sum()),
                **dict(zip(_COMP_CLASSE, map(float, areas))),
            })
    return pd.DataFrame(linhas)


# =============================================================================
# 5. Matrizes de ganho/perda (Tabela S3) e transições de → para (Fig. 9, Tabela S4)
# =============================================================================
def matrizes(X: np.ndarray, w: np.ndarray, classes) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Matrizes da Tabela S3, com o 27 como classe.

    M0: primeiro × último ano (REF0/MAP0).
    M1: soma de todos os pares de anos consecutivos (REF1/MAP1), diagonal incluída.
    """
    idx = {c: i for i, c in enumerate(classes)}
    k = len(classes)
    cod = np.vectorize(idx.__getitem__)

    def tab(a, b, ww):
        return np.bincount(cod(a) * k + cod(b), weights=ww, minlength=k * k).reshape(k, k)

    m0 = tab(X[:, 0], X[:, -1], w)
    W = np.repeat(w[:, None], X.shape[1] - 1, axis=1)
    m1 = tab(X[:, :-1].ravel(), X[:, 1:].ravel(), W.ravel())
    f = lambda m: pd.DataFrame(m, index=classes, columns=classes)
    return f(m0), f(m1)


def transicoes_de_para(X: np.ndarray, w: np.ndarray) -> pd.DataFrame:
    """Por transição (de, para), sem 27 (Tabela S4 e Fig. 9).

    SUM_TRANSITIONS  área somada da transição em todos os pares de anos (REF1/MAP1)
    NOT_ALTERNATION  área da transição entre o primeiro e o último ano (REF0/MAP0)
    ALTERNATION      SUM_TRANSITIONS − NOT_ALTERNATION ("Est Alternation" da S4;
                     pode ser negativa numa transição isolada)
    """
    a, b = X[:, :-1], X[:, 1:]
    W = np.repeat(w[:, None], a.shape[1], axis=1)
    sel = (a != b) & (a != NA) & (b != NA)
    soma = pd.DataFrame({"FROM": a[sel], "TO": b[sel], "AREA": W[sel]})         .groupby(["FROM", "TO"])["AREA"].sum().rename("SUM_TRANSITIONS")
    i, f = X[:, 0], X[:, -1]
    sel0 = (i != f) & (i != NA) & (f != NA)
    ext = pd.DataFrame({"FROM": i[sel0], "TO": f[sel0], "AREA": w[sel0]})         .groupby(["FROM", "TO"])["AREA"].sum().rename("NOT_ALTERNATION")
    out = pd.concat([soma, ext], axis=1).fillna(0.0)
    out["ALTERNATION"] = out.SUM_TRANSITIONS - out.NOT_ALTERNATION
    return out.reset_index().sort_values("ALTERNATION", ascending=False)
