"""
Teste da separação de campo alagado e formação campestre no Pantanal pela hidrologia (desenho de resposta, melhoria 3).

Para cada ponto de validação do Pantanal e cada ano, conta os meses com água e os meses observados na série mensal de superfície
de água do JRC (Global Surface Water, MonthlyHistory: 0 = sem dado, 1 = sem água, 2 = água; 1984–2021). A frequência de água
(meses com água / meses observados) é o critério hidrológico usado para decidir entre campo alagado e formação campestre na
referência, onde o intérprete indicou vegetação herbácea.

Uso:
    python 03_agua_pantanal.py
Saída: output/agua_pantanal_pontos.csv  (TARGETID, ano, meses_agua, meses_obs)
Checkpoint por ano em output/checkpoints_agua/. Se der timeout, rode de novo.
Para incluir outros biomas, troque BIOMAS abaixo (nomes como no campo BIOMA_250K do asset dos pontos).
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import ee
import pandas as pd

import config as C

PONTOS = "projects/mapbiomas-workspace/VALIDACAO/mapbiomas_85k_col5_points_w_edge_and_edited_v3"
BIOMAS = ["PANTANAL"]
JRC = "JRC/GSW1_4/MonthlyHistory"
ANOS = list(range(1985, 2022))   # o JRC mensal vai até 2021; 2022–2024 ficam sem o critério hidrológico


def run_ano(ano: int, pts: ee.FeatureCollection) -> int:
    f = C.OUT / "checkpoints_agua" / f"{ano}.csv"
    if f.exists():
        return ano
    m = ee.ImageCollection(JRC).filter(ee.Filter.eq("year", ano)).select("water")
    img = ee.Image.cat([m.map(lambda i: i.eq(2)).sum().rename("meses_agua"),
                        m.map(lambda i: i.gt(0)).sum().rename("meses_obs")])
    red = img.reduceRegions(collection=pts, reducer=ee.Reducer.first(), crs=C.CRS, crsTransform=C.CRS_TRANSFORM)
    for t in range(5):
        try:
            feats = red.getInfo()["features"]
            break
        except Exception as e:  # noqa: BLE001
            print(f"{ano}: erro {e!s:.120}; tentativa {t + 1}")
            time.sleep(10 * (t + 1))
    else:
        raise RuntimeError(f"{ano} falhou")
    rows = [{"TARGETID": ft["properties"]["TARGETID"], "ano": ano, "meses_agua": ft["properties"].get("meses_agua"),
             "meses_obs": ft["properties"].get("meses_obs")} for ft in feats]
    f.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(f, index=False)
    return ano


def main() -> None:
    ee.Initialize(project=C.EE_PROJECT, opt_url=C.HIGHVOLUME)
    pts = ee.FeatureCollection(PONTOS).filter(ee.Filter.inList("BIOMA_250K", BIOMAS)).select(["TARGETID"])
    print("pontos:", pts.size().getInfo())
    with ThreadPoolExecutor(C.WORKERS) as ex:
        futs = [ex.submit(run_ano, a, pts) for a in ANOS]
        for k, fu in enumerate(as_completed(futs), 1):
            print(f"{fu.result()} ok ({k}/{len(ANOS)})")
    df = pd.concat([pd.read_csv(C.OUT / "checkpoints_agua" / f"{a}.csv") for a in ANOS], ignore_index=True)
    out = C.OUT / "agua_pantanal_pontos.csv"
    df.to_csv(out, index=False)
    print("->", out)


if __name__ == "__main__":
    main()
