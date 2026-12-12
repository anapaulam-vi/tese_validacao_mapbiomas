"""
Totais por estrato (supercarta x classe de declividade D1-D6) em cada colecao MapBiomas (c3.1 a c10.1),
usando como limite a area MAPEADA da colecao em 2015 (classification_2015 > 0).

Mesmo DEM (NASADEM 30 m), mesmas classes e mesma chave de estrato (`code[:7]` = CARTA_2 = codigo da planilha)
de totais_estratos_nasadem.py. Unidade: pixel de 900 m2 (area / 900). Inclui, como referencia, o limite
de biomas IBGE 2025 (Colecao 11), igual ao totais_estratos_nasadem.csv.

Calculo LOCAL (um reduceRegion por supercarta com as 12 mascaras juntas, getInfo, checkpoint), sem Drive.
Uso (na pasta declividade_85k):
    python totais_estratos_colecoes.py            # todas
    python totais_estratos_colecoes.py --teste    # so uma supercarta, para medir o tempo
Saida: output/totais_estratos_colecoes.csv (formato longo: codigo, colecao, D1..D6, total)
       output/totais_colecoes_por_supercarta.csv (total por supercarta, uma coluna por colecao)
"""
from __future__ import annotations

import argparse
import math
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import ee
import pandas as pd

EE_PROJECT = "mapbiomas-brazil"
DEM = "NASA/NASADEM_HGT/001"
ANO = 2015
LIMITE_2025 = "projects/mapbiomas-workspace/AUXILIAR/bioma25_uf24_30m"
SUPERCARTAS = "projects/ee-anapaulam/assets/acuracia/super_cartas"   # chave = code[:7]
WORKERS = 4

P = "projects/mapbiomas-public/assets/brazil/lulc/"
COLS = {
    "c31": P + "collection3_1/mapbiomas_collection31_integration_v1",
    "c4": P + "collection4/mapbiomas_collection40_integration_v1",
    "c41": P + "collection4_1/mapbiomas_collection41_integration_v1",
    "c5": P + "collection5/mapbiomas_collection50_integration_v1",
    "c6": P + "collection6/mapbiomas_collection60_integration_v1",
    "c7": P + "collection7/mapbiomas_collection70_integration_v2",
    "c71": P + "collection7_1/mapbiomas_collection71_integration_v1",
    "c8": P + "collection8/mapbiomas_collection80_integration_v1",
    "c9": P + "collection9/mapbiomas_collection90_integration_v1",
    "c10": P + "collection10/mapbiomas_brazil_collection10_integration_v2",
    "c101": P + "collection10_1/mapbiomas_brazil_collection10_1_coverage_v1",
}
NOMES = list(COLS) + ["bioma2025"]

OUT = Path(__file__).resolve().parent / "output"
CKPT = OUT / "checkpoints_colecoes"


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
    area = ee.Image.pixelArea().divide(900)
    mascaras = [ee.Image(a).select(f"classification_{ANO}").gt(0) for a in COLS.values()]
    mascaras.append(ee.Image(LIMITE_2025).gt(0))
    # uma banda por colecao: area/900 onde a colecao mapeou, 0 fora (unmask para nao cortar as outras)
    bandas = [area.updateMask(m).unmask(0).rename(n) for m, n in zip(mascaras, NOMES)]
    return ee.Image.cat(bandas).addBands(classe).updateMask(classe.gt(0))


def run_one(code: str, sc: ee.FeatureCollection, img: ee.Image) -> str:
    codigo = code[:7]
    f = CKPT / f"{codigo}.csv"
    if f.exists():
        return codigo
    geom = ee.Feature(sc.filter(ee.Filter.eq("code", code)).first()).geometry()
    red = img.reduceRegion(
        reducer=ee.Reducer.sum().repeat(len(NOMES)).group(groupField=len(NOMES), groupName="classe"),
        geometry=geom, scale=30, maxPixels=1e11, tileScale=16)
    for t in range(5):
        try:
            groups = red.get("groups").getInfo()
            break
        except Exception as e:  # noqa: BLE001
            print(f"{codigo}: erro {e!s:.150}; tentativa {t + 1}")
            time.sleep(15 * (t + 1))
    else:
        raise RuntimeError(f"{codigo} falhou")
    rows = {n: {"codigo": codigo, "colecao": n, **{f"D{k}": 0.0 for k in range(1, 7)}} for n in NOMES}
    for g in groups:
        for n, v in zip(NOMES, g["sum"]):
            rows[n][f"D{int(g['classe'])}"] = v
    pd.DataFrame(rows.values()).to_csv(f, index=False)
    return codigo


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--teste", action="store_true")
    args = ap.parse_args()
    ee.Initialize(project=EE_PROJECT, opt_url="https://earthengine-highvolume.googleapis.com")
    CKPT.mkdir(parents=True, exist_ok=True)
    sc = ee.FeatureCollection(SUPERCARTAS)
    codes = sc.aggregate_array("code").getInfo()
    assert len({c[:7] for c in codes}) == len(codes), "codigo de 7 caracteres repetido"
    img = build_image()
    if args.teste:
        t0 = time.time()
        c = run_one(codes[0], sc, img)
        print(f"teste {c}: {time.time() - t0:.0f} s")
        print(pd.read_csv(CKPT / f"{c}.csv").round(0).to_string())
        return
    print(f"{len(codes)} supercartas x {len(NOMES)} limites (ano {ANO})")
    with ThreadPoolExecutor(WORKERS) as ex:
        futs = [ex.submit(run_one, c, sc, img) for c in codes]
        for k, fu in enumerate(as_completed(futs), 1):
            print(f"{fu.result()} ok ({k}/{len(codes)})")
    df = pd.concat([pd.read_csv(p) for p in sorted(CKPT.glob("*.csv"))], ignore_index=True)
    df["total"] = df[[f"D{k}" for k in range(1, 7)]].sum(axis=1)
    df["colecao"] = pd.Categorical(df["colecao"], NOMES, ordered=True)
    df = df.sort_values(["codigo", "colecao"]).reset_index(drop=True)
    df.to_csv(OUT / "totais_estratos_colecoes.csv", index=False)
    wide = df.pivot(index="codigo", columns="colecao", values="total")
    wide.to_csv(OUT / "totais_colecoes_por_supercarta.csv")
    print(f"\n{df['codigo'].nunique()} supercartas -> {OUT / 'totais_estratos_colecoes.csv'}")
    print("total de pixels de 900 m2 por colecao (planilha original: 9.455.849.183):")
    print(wide.sum().map("{:,.0f}".format).to_string())


if __name__ == "__main__":
    main()
