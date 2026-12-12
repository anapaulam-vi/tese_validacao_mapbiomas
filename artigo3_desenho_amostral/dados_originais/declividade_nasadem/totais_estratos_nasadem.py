"""
Totais populacionais ATUAIS por estrato (supercarta x classe de declividade) para o reajuste dos pesos
(melhoria 1 do desenho amostral, Artigo 3).

Para cada uma das 127 supercartas, soma a area de cada classe de declividade Embrapa (D1-D6) calculada com o
NASADEM 30 m, dentro do limite atual do Brasil (raster de biomas IBGE 2025 usado na Colecao 11), em unidades de
pixel de 900 m2 (area / 900), a mesma unidade da planilha original
(estratificacao_mapbiomas_161_cenas_100mil_final_30m.ods: total de 9.455.849.183 pixels = 8.510.264 km2).

Calculo LOCAL (getInfo por supercarta, com checkpoint), sem Google Drive. Mesmas classes e mesmo DEM de
declividade_85k.py, para que a classe de cada ponto e os totais dos estratos sejam coerentes.

Uso (no terminal do VS Code, na pasta declividade_85k):
    python totais_estratos_nasadem.py
Saida: output/totais_estratos_nasadem.csv  (codigo, code, new_code, D1..D6, total)
Se alguma supercarta der timeout, rode de novo: as ja calculadas ficam em output/checkpoints_estratos/.
"""
from __future__ import annotations

import math
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import ee
import pandas as pd

EE_PROJECT = "mapbiomas-brazil"
DEM = "NASA/NASADEM_HGT/001"
LIMITE = "projects/mapbiomas-workspace/AUXILIAR/bioma25_uf24_30m"   # biomas IBGE 2025 (Colecao 11)
SUPERCARTAS = "projects/ee-anapaulam/assets/acuracia/super_cartas"
# chave do estrato = 7 primeiros caracteres de `code` (= CARTA_2 dos pontos = codigo da planilha original).
# NAO usar `new_code`: diverge em 18 supercartas e repete SH-21-Z e SF-24-V.
WORKERS = 4

OUT = Path(__file__).resolve().parent / "output"
CKPT = OUT / "checkpoints_estratos"
OUT_CSV = OUT / "totais_estratos_nasadem.csv"


def build_image() -> ee.Image:
    dem = ee.Image(DEM).select("elevation")
    slope_pct = ee.Terrain.slope(dem).multiply(math.pi / 180).tan().multiply(100)
    classe = (ee.Image(0)
              .where(slope_pct.gte(0).And(slope_pct.lte(3)), 1)
              .where(slope_pct.gt(3).And(slope_pct.lte(8)), 2)
              .where(slope_pct.gt(8).And(slope_pct.lte(20)), 3)
              .where(slope_pct.gt(20).And(slope_pct.lte(45)), 4)
              .where(slope_pct.gt(45).And(slope_pct.lte(75)), 5)
              .where(slope_pct.gt(75), 6)
              .rename("classe"))
    limite = ee.Image(LIMITE).gt(0)
    area = ee.Image.pixelArea().divide(900).rename("px900")
    # banda 0 = valor somado (area/900); banda 1 = grupo (classe de declividade)
    return area.addBands(classe).updateMask(limite).updateMask(classe.gt(0))


def run_one(code: str, new_code: str, sc: ee.FeatureCollection, img: ee.Image) -> str:
    codigo = code[:7]
    f = CKPT / f"{codigo}.csv"
    if f.exists():
        return code
    geom = ee.Feature(sc.filter(ee.Filter.eq("code", code)).first()).geometry()
    red = img.reduceRegion(
        reducer=ee.Reducer.sum().group(groupField=1, groupName="classe"),
        geometry=geom, scale=30, maxPixels=1e11, tileScale=16)
    for t in range(5):
        try:
            groups = red.get("groups").getInfo()
            break
        except Exception as e:  # noqa: BLE001
            print(f"{code}: erro {e!s:.120}; tentativa {t + 1}")
            time.sleep(10 * (t + 1))
    else:
        raise RuntimeError(f"{code} falhou")
    row = {"codigo": codigo, "code": code, "new_code": new_code, **{f"D{k}": 0.0 for k in range(1, 7)}}
    for g in groups:
        row[f"D{int(g['classe'])}"] = g["sum"]
    pd.DataFrame([row]).to_csv(f, index=False)
    return codigo


def main() -> None:
    ee.Initialize(project=EE_PROJECT, opt_url="https://earthengine-highvolume.googleapis.com")
    CKPT.mkdir(parents=True, exist_ok=True)
    sc = ee.FeatureCollection(SUPERCARTAS)
    codes = sc.aggregate_array("code").getInfo()
    new_codes = sc.aggregate_array("new_code").getInfo()
    assert len({c[:7] for c in codes}) == len(codes), "codigo de 7 caracteres repetido"
    img = build_image()
    print(f"{len(codes)} supercartas")
    with ThreadPoolExecutor(WORKERS) as ex:
        futs = [ex.submit(run_one, c, n, sc, img) for c, n in zip(codes, new_codes)]
        for k, fu in enumerate(as_completed(futs), 1):
            print(f"{fu.result()} ok ({k}/{len(codes)})")
    df = pd.concat([pd.read_csv(p) for p in sorted(CKPT.glob("*.csv"))], ignore_index=True)
    df = df.sort_values("codigo").reset_index(drop=True)
    df["total"] = df[[f"D{k}" for k in range(1, 7)]].sum(axis=1)
    df.to_csv(OUT_CSV, index=False)
    print(f"\n{len(df)} supercartas -> {OUT_CSV}")
    print(f"total de pixels de 900 m2: {df['total'].sum():,.0f}  (planilha original: 9.455.849.183)")


if __name__ == "__main__":
    main()
