"""
Passo 4 — Junta os resultados de todas as coleções numa tabela única.

Lê resultados/<colecao>/componentes_mudanca.csv (série completa de cada coleção)
e resultados/<colecao>_ate2017/ (período comum 1985–2017) e grava:
    resultados/resumo_colecoes.csv        formato longo (todas as colunas)
    resultados/resumo_colecoes.xlsx       uma aba por período, formato largo

Uso:
    python 04_resumo_colecoes.py
"""

from __future__ import annotations

import pandas as pd

import config as C

COLECOES = ["c31", "c4", "c41", "c5", "c6", "c7", "c71", "c8", "c9_2023", "c10", "c101", "c11"]
NOMES = {"c31": "3.1", "c4": "4", "c41": "4.1", "c5": "5", "c6": "6", "c7": "7", "c71": "7.1",
         "c8": "8", "c9_2023": "9", "c10": "10", "c101": "10.1", "c11": "11"}
COMP = ["QUANTITY", "ALLOCATION", "ALTERNATION"]


def anos_da_pasta(pasta) -> str:
    log = (pasta / "log_conversao.txt").read_text(encoding="utf-8").splitlines()[0]
    return log.split("anos ")[1].split(" (")[0]


def main() -> None:
    linhas = []
    for periodo, sfx in (("serie_completa", ""), ("1985-2017", "_ate2017")):
        for col in COLECOES:
            pasta = C.DIR_RESULTADOS / f"{col}{sfx}"
            if not (pasta / "componentes_mudanca.csv").exists():
                print(f"faltando: {pasta.name}")
                continue
            d = pd.read_csv(pasta / "componentes_mudanca.csv")
            d.insert(0, "PERIODO", periodo)
            d.insert(1, "COLECAO", NOMES[col])
            d.insert(2, "ANOS", anos_da_pasta(pasta))
            linhas.append(d)
    res = pd.concat(linhas, ignore_index=True)
    res.to_csv(C.DIR_RESULTADOS / "resumo_colecoes.csv", index=False)

    with pd.ExcelWriter(C.DIR_RESULTADOS / "resumo_colecoes.xlsx") as xl:
        for periodo, g in res.groupby("PERIODO", sort=False):
            larga = g.pivot_table(index=["COLECAO", "ANOS"], columns=["LEVEL", "DATASET"],
                                  values=COMP, sort=False).round(1)
            larga = larga.reorder_levels([1, 2, 0], axis=1).sort_index(axis=1, level=[0, 1], sort_remaining=False)
            ordem = [NOMES[c] for c in COLECOES if NOMES[c] in larga.index.get_level_values(0)]
            larga = larga.reindex(ordem, level=0)
            # razão mapa/referência da alternação
            for n in C.NIVEIS:
                larga[(n, "RAZAO", "ALT_MAP/REF")] = (larga[(n, "MAP", "ALTERNATION")]
                                                      / larga[(n, "REFERENCE", "ALTERNATION")]).round(2)
            larga = larga.sort_index(axis=1, level=0, sort_remaining=False)
            larga.to_excel(xl, sheet_name=periodo)

    for periodo, g in res.groupby("PERIODO", sort=False):
        print(f"\n=== {periodo} (Mha) ===")
        t = g[g.LEVEL.isin([1, 3])].pivot_table(index=["COLECAO", "ANOS"], columns=["LEVEL", "DATASET"],
                                                values="ALTERNATION", sort=False).round(1)
        t = t.reindex([NOMES[c] for c in COLECOES], level=0)
        for n in (1, 3):
            t[(n, "MAP/REF")] = (t[(n, "MAP")] / t[(n, "REFERENCE")]).round(1)
        print(t.sort_index(axis=1, level=0, sort_remaining=False).to_string())
    print(f"\nSalvo: {C.DIR_RESULTADOS / 'resumo_colecoes.csv'} e .xlsx")


if __name__ == "__main__":
    main()
