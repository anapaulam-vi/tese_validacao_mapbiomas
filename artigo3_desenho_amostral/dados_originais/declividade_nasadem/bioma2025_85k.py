"""
Bioma de cada um dos 85k pontos pelo limite de biomas IBGE 2025 usado na Colecao 11
(raster projects/mapbiomas-workspace/AUXILIAR/bioma25_uf24_30m; bioma = valor // 100; UF = valor % 100).

Para que serve (Artigo 3): comparar com BIOMA_250K (limite de 2019) e listar os pontos que mudaram de bioma, e identificar
os pontos que ficam FORA do limite atual (sem valor no raster).

Calculo LOCAL (getInfo em lotes com checkpoint), sem Google Drive -- mesmo esquema de declividade_85k.py.
Uso:  python bioma2025_85k.py
Saida: output/bioma2025_85k_pontos.csv  (TARGETID, BIOMA_250K, bioma_2025, uf_2025, fora_do_limite, mudou_bioma)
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
RASTER = "projects/mapbiomas-workspace/AUXILIAR/bioma25_uf24_30m"
ID_FIELD = "TARGETID"
KEEP = [ID_FIELD, "BIOMA_250K"]
BATCH = 4000
WORKERS = 4
BIOMAS = {1: "AMAZÔNIA", 2: "CAATINGA", 3: "CERRADO", 4: "MATA ATLÂNTICA", 5: "PAMPA", 6: "PANTANAL"}

OUT = Path(__file__).resolve().parent / "output"
CKPT = OUT / "checkpoints_bioma2025"
OUT_CSV = OUT / "bioma2025_85k_pontos.csv"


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
    rows = [{**{k: ft["properties"].get(k) for k in KEEP}, "valor": ft["properties"].get("first")} for ft in feats]
    pd.DataFrame(rows).to_csv(f, index=False)
    return i


def main() -> None:
    ee.Initialize(project=EE_PROJECT, opt_url="https://earthengine-highvolume.googleapis.com")
    CKPT.mkdir(parents=True, exist_ok=True)
    fc = ee.FeatureCollection(ASSET_SAMPLES).sort(ID_FIELD)
    n = fc.size().getInfo()
    fc_list = fc.toList(n)
    img = ee.Image(RASTER).rename("valor")
    nb = math.ceil(n / BATCH)
    print(f"{n} pontos, {nb} lotes")
    with ThreadPoolExecutor(WORKERS) as ex:
        futs = [ex.submit(run_batch, i, fc_list, img) for i in range(nb)]
        for k, fu in enumerate(as_completed(futs), 1):
            print(f"lote {fu.result():03d} ok ({k}/{nb})")
    df = pd.concat([pd.read_csv(p) for p in sorted(CKPT.glob("lote_*.csv"))], ignore_index=True).drop_duplicates(ID_FIELD)
    v = pd.to_numeric(df["valor"], errors="coerce")
    df["bioma_2025"] = (v // 100).map(BIOMAS)
    df["uf_2025"] = (v % 100).astype("Int64")
    df["fora_do_limite"] = v.isna()
    df["mudou_bioma"] = df["bioma_2025"].notna() & (df["bioma_2025"] != df["BIOMA_250K"].astype(str).str.upper().str.strip())
    df.drop(columns="valor").to_csv(OUT_CSV, index=False)
    print(f"\n{len(df)} pontos -> {OUT_CSV}")
    print("fora do limite atual:", int(df["fora_do_limite"].sum()), "| mudaram de bioma (2019 -> 2025):", int(df["mudou_bioma"].sum()))


if __name__ == "__main__":
    main()
