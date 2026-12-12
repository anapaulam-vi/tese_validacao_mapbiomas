"""
Passo 3 — Compara os resultados com os números publicados (Matos et al., 2025).

Alvos, do mais exato ao menos exato:
    Tabela S3  matrizes de ganho/perda do nível 1 (ha), 1985×2022 e soma dos pares
    Tabela S4  transições do nível 3 (ha): Quant+Alloc e "Est Alternation"
    Tabela S1  média anual dos componentes (% do Brasil), níveis 1–3
    Tabela S2  componentes por par de anos (%), nível 3
    Fig. 8     Quantity, Allocation, Alternation (Mha, arredondado)
As tabelas S1–S4 foram extraídas de tjde_a_2528604_sm9621.docx para referencia_artigo/.

Observação: a Fig. 8 e as %s do texto não batem com o próprio suplementar
(ex.: Correct Stable L1 = 86,77% no texto e 88,10% na S1; Alternation do mapa L1
= 245 Mha na Fig. 8 e 256,4 Mha pela S3). Por isso a S3 e a S1 são os alvos principais.

O artigo manteve o 27 como classe; por isso a validação usa a saída de
`02_calcular.py --na classe` (pasta resultados/<colecao>_na_classe).

Uso:
    python 03_validar_artigo.py --colecao c9
"""

from __future__ import annotations

import argparse
import csv

import numpy as np
import pandas as pd

import alternation as A
import config as C

REF = C.ROOT / "referencia_artigo"

NOMES_S = {  # nomes das tabelas suplementares -> código
    "FOREST": 1, "NON FOREST NATURAL FORMATION": 10, "FARMING": 14, "NON VEGETATED AREA": 22,
    "WATER": 26, "NON OBSERVED": 27, "NOT OBSERVED": 27,
    "FOREST FORMATION": 3, "SAVANNA FORMATION": 4, "MANGROVE": 5, "FLOODABLE FOREST (BETA)": 6,
    "WOODED SANDBANK VEGETATION": 49, "WETLAND": 11, "GRASSLAND": 12, "HYPERSALINE TIDAL FLAT": 32,
    "ROCKY OUTCROP": 29, "HERBACEOUS SANDBANK VEGETATION": 50, "OTHER NON FOREST FORMATIONS": 13,
    "PASTURE": 15, "TEMPORARY CROP": 19, "SUGAR CANE": 20, "PERENNIAL CROP": 36,
    "FOREST PLANTATION": 9, "MOSAIC OF USES": 21, "BEACH, DUNE AND SAND SPOT": 23,
    "URBAN AREA": 24, "MINING": 30, "OTHER NON VEGETATED AREAS": 25,
    "RIVER, LAKE AND OCEAN": 33, "AQUACULTURE": 31,
}
COD_NOME = {v: k for k, v in C.NOMES_CLASSES.items()}

FIG8 = {
    (1, "REFERENCE"): dict(QUANTITY=105, ALLOCATION=26, NA_ALLOCATION=51, ALTERNATION=63, NA_ALTERNATION=22),
    (1, "MAP"): dict(QUANTITY=105, ALLOCATION=68, ALTERNATION=245),
    (3, "REFERENCE"): dict(QUANTITY=112, ALLOCATION=59, NA_ALLOCATION=51, ALTERNATION=96, NA_ALTERNATION=22),
    (3, "MAP"): dict(QUANTITY=122, ALLOCATION=126, ALTERNATION=517),
}


def num(s):
    return pd.to_numeric(pd.Series(s).astype(str).str.replace(",", ""), errors="coerce")


def ler_s3() -> pd.DataFrame:
    """Tabela S3 em formato longo: DATASET (REF0...), FROM, TO, AREA_HA."""
    with open(REF / "tabela_S3_bruta.csv", encoding="utf-8") as f:
        bruto = list(csv.reader(f))  # linhas com larguras diferentes
    destinos = [NOMES_S[c] for c in bruto[1][1:7]]
    linhas, origem = [], None
    for r in bruto[2:26]:
        origem = NOMES_S[r[1]] if r[1] else origem
        for d, v in zip(destinos, r[3:9]):
            linhas.append((r[2], origem, d, float(v)))
    return pd.DataFrame(linhas, columns=["DATASET", "FROM", "TO", "AREA_HA"])


def ler_matriz(out, nivel, nome, sfx) -> pd.DataFrame:
    m = pd.read_csv(out / f"matriz_L{nivel}_{nome}{sfx}.csv", index_col=0)
    m.index = [COD_NOME[i] for i in m.index]
    m.columns = [COD_NOME[c] for c in m.columns]
    return m


def comparar_s3(out) -> pd.DataFrame:
    s3 = ler_s3()
    calc = []
    for ds, (nome, sfx) in {"REF0": ("REFERENCE", "0"), "REF1": ("REFERENCE", "1"),
                            "MAP0": ("MAP", "0"), "MAP1": ("MAP", "1")}.items():
        m = ler_matriz(out, 1, nome, sfx)
        for (i, j), v in m.stack().items():
            calc.append((ds, i, j, v))
    calc = pd.DataFrame(calc, columns=["DATASET", "FROM", "TO", "CALCULADO_HA"])
    v = s3.merge(calc, how="outer", on=["DATASET", "FROM", "TO"]).fillna(0.0)
    v["DIF_HA"] = v.CALCULADO_HA - v.AREA_HA
    return v.rename(columns={"AREA_HA": "ARTIGO_HA"})


def comparar_s4(out) -> pd.DataFrame:
    s4 = pd.read_csv(REF / "tabela_S4_bruta.csv", header=None, skiprows=2, dtype=str)
    s4 = pd.DataFrame({
        "FROM": s4[0].map(NOMES_S), "TO": s4[1].map(NOMES_S),
        "REF0_ARTIGO": num(s4[2]), "REF_ALT_ARTIGO": num(s4[3]),
        "MAP0_ARTIGO": num(s4[4]), "MAP_ALT_ARTIGO": num(s4[5]),
    })
    calc = {}
    for nome, pre in (("REFERENCE", "REF"), ("MAP", "MAP")):
        m0, m1 = ler_matriz(out, 3, nome, "0"), ler_matriz(out, 3, nome, "1")
        calc[f"{pre}0_CALC"] = m0.stack()
        calc[f"{pre}_ALT_CALC"] = (m1 - m0).stack()
    calc = pd.DataFrame(calc).rename_axis(["FROM", "TO"]).reset_index()
    return s4.merge(calc, how="left", on=["FROM", "TO"]).fillna(0.0)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--colecao", default="c9")
    args = ap.parse_args()
    out = C.DIR_RESULTADOS / f"{args.colecao}_na_classe"
    pd.set_option("display.width", 200)

    # --- S3 -------------------------------------------------------------------
    s3 = comparar_s3(out)
    s3.to_csv(out / "validacao_S3.csv", index=False)
    print("Tabela S3 (nível 1, Mha): total por matriz e maior diferença de célula")
    print(s3.groupby("DATASET").agg(
        ARTIGO=("ARTIGO_HA", lambda x: x.sum() / 1e6), CALCULADO=("CALCULADO_HA", lambda x: x.sum() / 1e6),
        MAIOR_DIF_CELULA=("DIF_HA", lambda x: x.abs().max() / 1e6)).round(3).to_string())

    # --- S4 -------------------------------------------------------------------
    s4 = comparar_s4(out)
    s4.to_csv(out / "validacao_S4.csv", index=False)
    print("\nTabela S4 (nível 3, Mha): somas")
    print((s4.filter(like="_").sum() / 1e6).round(2).to_string())

    # --- S1 e S2 --------------------------------------------------------------
    s1 = pd.read_csv(REF / "tabela_S1_bruta.csv", index_col=0)
    s1.columns = [1, 2, 3]
    s1.index = s1.index.str.replace(" ", "_")
    med = pd.read_csv(out / "componentes_anuais_media.csv").set_index("LEVEL").T
    v1 = pd.concat({"ARTIGO": s1.stack(), "CALCULADO": med.stack()}, axis=1).dropna()
    v1["DIF"] = v1.CALCULADO - v1.ARTIGO
    v1.to_csv(out / "validacao_S1.csv")
    print("\nTabela S1 (média anual, % do Brasil)")
    print(v1.round(2).to_string())

    s2 = pd.read_csv(REF / "tabela_S2_bruta.csv", index_col=0)
    s2.index = s2.index.str.replace(" ", "_")
    an = pd.read_csv(out / "componentes_anuais_L3.csv")
    an.index = an.START.astype(str) + "-" + an.END.astype(str)
    dif = (an[s2.index].T - s2[an.index]).abs()
    dif.to_csv(out / "validacao_S2_dif_absoluta.csv")
    print(f"\nTabela S2 (nível 3, por par de anos): maior diferença absoluta = {dif.to_numpy().max():.2f} pp")

    # --- Fig. 8 ---------------------------------------------------------------
    res = pd.read_csv(out / "componentes_mudanca.csv").set_index(["LEVEL", "DATASET"])
    linhas = [(f"L{n} {ds}", c, a, res.loc[(n, ds), c]) for (n, ds), d in FIG8.items() for c, a in d.items()]
    for (n, ds) in FIG8:
        linhas.append((f"L{n} {ds}", "ALTERNATION_TOTAL_SEM_ULTIMO_PAR (diagnóstico)",
                       FIG8[(n, ds)]["ALTERNATION"] + FIG8[(n, ds)].get("NA_ALTERNATION", 0),
                       res.loc[(n, ds), "ALTERNATION_TOTAL_SEM_ULTIMO_PAR"]))
    v8 = pd.DataFrame(linhas, columns=["SERIE", "COMPONENTE", "ARTIGO", "CALCULADO"])
    v8["DIF"] = v8.CALCULADO - v8.ARTIGO
    v8.to_csv(out / "validacao_fig8.csv", index=False)
    print("\nFig. 8 (Mha)")
    print(v8.round(1).to_string(index=False))
    print(f"\nArquivos validacao_*.csv em {out}")


if __name__ == "__main__":
    main()
