"""
Declividade (%) e classe de relevo D1-D6 para os 85k pontos de validacao MapBiomas.
Calculo LOCAL (getInfo em lotes com checkpoint), sem Google Drive.

DEM: NASA/NASADEM_HGT/001 (reprocessamento do SRTM 1", 30 m, 2020) -- versao mais
atual do SRTM. Declividade via ee.Terrain.slope (graus) -> % = tan(graus) * 100.

Classes (Embrapa):
  D1 plano               0  - 3 %
  D2 suave ondulado      >3 - 8 %
  D3 ondulado            >8 - 20 %
  D4 forte ondulado      >20 - 45 %
  D5 montanhoso          >45 - 75 %
  D6 forte montanhoso    >75 %
"""
from __future__ import annotations

import math
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import ee
import pandas as pd

EE_PROJECT = "mapbiomas-brazil"
ASSET_SAMPLES = "projects/mapbiomas-workspace/VALIDACAO/mapbiomas_85k_col5_points_w_edge_and_edited_v4"
ID_FIELD = "TARGETID"
KEEP = [ID_FIELD, "BIOMA_250K"]
DEM = "NASA/NASADEM_HGT/001"

OUT = Path(__file__).resolve().parent / "output"
CKPT = OUT / "checkpoints"
OUT_CSV = OUT / "declividade_85k_pontos.csv"
BATCH = 4000
WORKERS = 4

CLASSES = {1: "D1_plano", 2: "D2_suave_ondulado", 3: "D3_ondulado",
           4: "D4_forte_ondulado", 5: "D5_montanhoso", 6: "D6_forte_montanhoso"}


def build_image() -> ee.Image:
    dem = ee.Image(DEM).select("elevation")
    slope_deg = ee.Terrain.slope(dem)
    slope_pct = slope_deg.multiply(math.pi / 180).tan().multiply(100).rename("slope_pct")
    classe = (ee.Image(0)
              .where(slope_pct.gte(0).And(slope_pct.lte(3)), 1)
              .where(slope_pct.gt(3).And(slope_pct.lte(8)), 2)
              .where(slope_pct.gt(8).And(slope_pct.lte(20)), 3)
              .where(slope_pct.gt(20).And(slope_pct.lte(45)), 4)
              .where(slope_pct.gt(45).And(slope_pct.lte(75)), 5)
              .where(slope_pct.gt(75), 6)
              .selfMask().rename("classe_decliv"))
    return dem.rename("elev_m").addBands(slope_pct).addBands(classe)


def run_batch(i: int, fc_list: ee.List, img: ee.Image) -> int:
    f = CKPT / f"lote_{i:03d}.csv"
    if f.exists():
        return i
    sub = ee.FeatureCollection(fc_list.slice(i * BATCH, (i + 1) * BATCH)).select(KEEP)
    red = img.reduceRegions(collection=sub, reducer=ee.Reducer.first(), scale=30)
    for t in range(5):
        try:
            feats = red.getInfo()["features"]
            break
        except Exception as e:  # noqa: BLE001
            print(f"lote {i}: erro {e!s:.120}; tentativa {t + 1}")
            time.sleep(5 * (t + 1))
    else:
        raise RuntimeError(f"lote {i} falhou")
    rows = []
    for ft in feats:
        p = ft["properties"]
        lon, lat = ft["geometry"]["coordinates"]
        rows.append({**{k: p.get(k) for k in KEEP}, "lon": lon, "lat": lat,
                     "elev_m": p.get("elev_m"), "slope_pct": p.get("slope_pct"),
                     "classe_decliv": p.get("classe_decliv")})
    pd.DataFrame(rows).to_csv(f, index=False)
    return i


def main() -> None:
    ee.Initialize(project=EE_PROJECT, opt_url="https://earthengine-highvolume.googleapis.com")
    CKPT.mkdir(parents=True, exist_ok=True)
    fc = ee.FeatureCollection(ASSET_SAMPLES).sort(ID_FIELD)
    n = fc.size().getInfo()
    fc_list = fc.toList(n)
    img = build_image()
    nb = math.ceil(n / BATCH)
    print(f"{n} pontos, {nb} lotes")
    with ThreadPoolExecutor(WORKERS) as ex:
        futs = [ex.submit(run_batch, i, fc_list, img) for i in range(nb)]
        for k, fu in enumerate(as_completed(futs), 1):
            print(f"lote {fu.result():03d} ok ({k}/{nb})")

    df = pd.concat([pd.read_csv(p) for p in sorted(CKPT.glob("lote_*.csv"))], ignore_index=True)
    df = df.drop_duplicates(ID_FIELD)
    df["classe_decliv"] = df["classe_decliv"].astype("Int64")
    df["classe_D"] = df["classe_decliv"].map(lambda v: f"D{v}" if pd.notna(v) else pd.NA)
    df["classe_nome"] = df["classe_decliv"].map(CLASSES)
    df.to_csv(OUT_CSV, index=False)
    print(f"\n{len(df)} pontos -> {OUT_CSV}")
    print(df["classe_D"].value_counts(dropna=False).sort_index())
    tab = pd.crosstab(df["BIOMA_250K"], df["classe_D"], margins=True)
    tab.to_csv(OUT / "resumo_classe_por_bioma.csv")
    print(tab)


if __name__ == "__main__":
    main()
