"""
Monta a amostra integrada (local, sem Earth Engine): 85.152 pontos + pontos das lagoas (A3) + amostra de classes raras (A4)
numa única tabela, com probabilidade de inclusão combinada e peso de desenho, pronta para um único cálculo de acurácia.

Entradas
  texto3/resultados/pesos_pos_estratificados_nasadem.csv   TARGETID, CARTA_2 (supercarta), k0 (declividade original),
                                                           k1 (declividade NASADEM), d (peso do desenho original)
  texto3/resultados/desenho_original_estratos.csv           N_h e n_h dos 762 estratos originais
  texto3/resultados/lagoas_pontos_por_estrato.csv           N_L e n_L por lagoa x supercarta (estrato plano)
  texto3/dados_originais/mapbiomas_85k_..._v3.csv           AMOSTRAS (10.000 pontos de treinamento da Amazônia)
  Workspace/declividade_85k/output/declividade_85k_pontos.csv   lon, lat, bioma dos 85k
  output/integrada_pontos85k.csv, integrada_lagoas.csv, integrada_raras.csv   (05_amostra_integrada.py)

Probabilidades
  pi1  conjunto principal: n_h / N_h do estrato original (supercarta x declividade). Nos estratos planos que recebem
       pontos das lagoas, o total passa a N_h + N_L e o número de pontos a n_h + n_L.
       Para pixels das amostras complementares, o estrato original é aproximado pela declividade NASADEM
       (a declividade original só existe nos 85k pontos); se o estrato não existir, usa-se n/N da supercarta.
  pi2  amostra de classes raras: maior limiar t entre as classes cujo quadro contém o pixel (0 fora dos quadros).
  pi   = 1 - (1 - pi1)(1 - pi2);   d = 1 / pi.
Um pixel dos 85k que também seria sorteado na amostra de classes raras aparece uma única vez (origem 'principal',
tambem_rara = 1).

Saída: ./resultados/amostra_integrada.csv e amostra_integrada_resumo.csv

Uso:  python 06_monta_amostra_integrada.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

import config as C

T = Path(__file__).resolve().parents[2]  # pasta do artigo (no original, texto3/)
R = T / "resultados"
DECL85 = Path(__file__).resolve().parents[1] / "declividade_85k" / "output" / "declividade_85k_pontos.csv"
V3 = T / "dados_originais" / "mapbiomas_85k_col5_points_w_edge_and_edited_v3.csv"
CL = list(C.RARAS)
PX = abs(C.CRS_TRANSFORM[0])


def le(p, **kw):
    return pd.read_csv(p, encoding="utf-8-sig", **kw)


def chave_pixel(lon, lat):
    """Índice (coluna, linha) do pixel na grade dos mapas."""
    col = np.floor((lon - C.CRS_TRANSFORM[2]) / C.CRS_TRANSFORM[0]).astype("int64")
    lin = np.floor((lat - C.CRS_TRANSFORM[5]) / C.CRS_TRANSFORM[4]).astype("int64")
    return col * 10_000_000 + lin


def main() -> None:
    for f in ["integrada_pontos85k.csv", "integrada_lagoas.csv", "integrada_raras.csv"]:
        if not (C.OUT / f).exists():
            raise SystemExit(f"falta output/{f}: rode antes  python 05_amostra_integrada.py --etapa ...")

    est = le(R / "desenho_original_estratos.csv")
    lag = le(R / "lagoas_pontos_por_estrato.csv", comment="#").dropna(subset=["lagoa"])
    lag["n_lagoa"] = lag.groupby("estrato")["n_lagoa_exato"].transform("sum").round() * lag["n_lagoa_exato"] / lag.groupby("estrato")["n_lagoa_exato"].transform("sum")  # soma por estrato = n arredondado do estrato
    # estratos planos ampliados pelas lagoas
    add = lag.groupby("estrato")[["N_lagoa_900m2", "n_lagoa"]].sum()
    est = est.set_index("estrato")
    est["N_aj"] = est["N_h"] + add["N_lagoa_900m2"].reindex(est.index).fillna(0)
    est["n_aj"] = est["n_h"] + add["n_lagoa"].reindex(est.index).fillna(0)
    est["pi1"] = est["n_aj"] / est["N_aj"]
    sc_pi = est.groupby("supercarta")[["n_aj", "N_aj"]].sum().eval("n_aj / N_aj")

    def pi1_de(sc, k):
        e = sc + "_D0" + k.astype(int).astype(str)
        return e.map(est["pi1"]).fillna(sc.map(sc_pi)).fillna(0.0)

    # ---------------- conjunto principal
    pw = le(R / "pesos_pos_estratificados_nasadem.csv")
    xy = le(DECL85)[["TARGETID", "BIOMA_250K", "lon", "lat"]]
    tr = pd.read_csv(V3, low_memory=False, usecols=["TARGETID", "AMOSTRAS"])
    g85 = le(C.OUT / "integrada_pontos85k.csv")
    p = (pw[["TARGETID", "CARTA_2", "k0", "k1"]].rename(columns={"CARTA_2": "supercarta", "k0": "decl_original",
                                                                 "k1": "decl_nasadem"})
         .merge(xy, on="TARGETID", how="left").merge(g85[["TARGETID", "key", "pi2", "sel_rara"]], on="TARGETID", how="left")
         .merge(tr, on="TARGETID", how="left"))
    p["origem"] = "principal"
    p["estrato_original"] = p["supercarta"] + "_D0" + p["decl_original"].astype(int).astype(str)
    p["pi1"] = p["estrato_original"].map(est["pi1"])
    p["treino_amazonia"] = p.pop("AMOSTRAS").notna().astype(int)
    p["tambem_rara"] = p.pop("sel_rara").fillna(0).astype(int)
    p["lagoa"] = ""
    assert p["pi1"].notna().all(), "ponto sem estrato original"

    # ---------------- lagoas
    lg = le(C.OUT / "integrada_lagoas.csv")
    lg["origem"] = "lagoa"
    lg["decl_original"] = 1
    lg["decl_nasadem"] = 1
    lg["estrato_original"] = lg["supercarta"] + "_D01"
    lg["pi1"] = lg["estrato_original"].map(est["pi1"])

    # ---------------- classes raras
    rr = le(C.OUT / "integrada_raras.csv")
    rr["origem"] = "rara"
    rr["decl_original"] = np.nan
    rr["estrato_original"] = ""
    rr["pi1"] = pi1_de(rr["supercarta"], rr["decl_nasadem"])
    q = [c for c in rr.columns if c.startswith("q_")]
    rr["quadro_classes"] = rr[q].apply(lambda r: ";".join(c[2:] for c in q if r[c] == 1), axis=1)
    # pixels já presentes nos 85k (tambem_rara = 1) não entram de novo
    k85 = set(chave_pixel(p.loc[p.tambem_rara == 1, "lon"].to_numpy(), p.loc[p.tambem_rara == 1, "lat"].to_numpy()))
    dup = pd.Series(chave_pixel(rr["lon"].to_numpy(), rr["lat"].to_numpy())).isin(k85).to_numpy()
    rr = rr[~dup]

    cols = ["origem", "TARGETID", "lagoa", "lon", "lat", "supercarta", "estrato_original", "decl_original",
            "decl_nasadem", "BIOMA_250K", "bioma25", "quadro_classes", "key", "pi1", "pi2", "treino_amazonia",
            "tambem_rara"]
    out = pd.concat([x.reindex(columns=cols) for x in (p, lg, rr)], ignore_index=True)
    out["pi2"] = out["pi2"].fillna(0.0)
    out["pi"] = 1 - (1 - out["pi1"]) * (1 - out["pi2"])
    out["d"] = 1 / out["pi"]
    out[["treino_amazonia", "tambem_rara"]] = out[["treino_amazonia", "tambem_rara"]].fillna(0).astype(int)
    out.insert(0, "id_integrado", np.arange(1, len(out) + 1))
    out.to_csv(R / "amostra_integrada.csv", index=False, encoding="utf-8-sig")

    res = out.groupby("origem").agg(pontos=("d", "size"), soma_d=("d", "sum"), treino=("treino_amazonia", "sum"),
                                    tambem_rara=("tambem_rara", "sum"))
    res.loc["total"] = res.sum()
    res.to_csv(R / "amostra_integrada_resumo.csv", encoding="utf-8-sig")
    print(res)
    print("pixels raros que coincidem com os 85k (não duplicados):", int(dup.sum()))
    print("->", R / "amostra_integrada.csv")


if __name__ == "__main__":
    main()
