"""
Teste da separação de campo alagado e formação campestre no Pantanal com índices de umidade calculados diretamente do Landsat
(Coleção 2, nível 2; L5, L7, L8, L9), 1985–2025, independente de produtos do MapBiomas.

Para cada ponto de validação do Pantanal e cada ano, a partir de todas as imagens sem nuvem (QA_PIXEL):
  n_obs           número de observações válidas
  n_mndwi_pos     observações com MNDWI > 0 (água ou superfície encharcada)
  n_mndwi_m02     observações com MNDWI > -0,2 (umidade alta, inclusive água sob vegetação rala) — limiar exploratório
  mndwi_p90       percentil 90 do MNDWI no ano (pico de umidade)
  mndwi_med       mediana do MNDWI
  ndmi_med        mediana do NDMI (umidade da vegetação)
MNDWI = (verde - SWIR1) / (verde + SWIR1); NDMI = (NIR - SWIR1) / (NIR + SWIR1).

Uso:
    python 04_umidade_landsat_pantanal.py
Saída: output/umidade_landsat_pantanal.csv. Checkpoint por ano em output/checkpoints_umidade/ (e por lote de 200 pontos em
output/checkpoints_umidade/lotes/). Se algum lote falhar, rode de novo: só o que falta é refeito.
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import ee
import pandas as pd

import config as C

PONTOS = "projects/mapbiomas-workspace/VALIDACAO/mapbiomas_85k_col5_points_w_edge_and_edited_v3"
BIOMAS = ["PANTANAL"]
ANOS = list(range(1985, 2026))
SENSORES = {  # coleção: (verde, NIR, SWIR1)
    "LANDSAT/LT05/C02/T1_L2": ("SR_B2", "SR_B4", "SR_B5"),
    "LANDSAT/LE07/C02/T1_L2": ("SR_B2", "SR_B4", "SR_B5"),
    "LANDSAT/LC08/C02/T1_L2": ("SR_B3", "SR_B5", "SR_B6"),
    "LANDSAT/LC09/C02/T1_L2": ("SR_B3", "SR_B5", "SR_B6"),
}


def indices(colecao: str, bandas: tuple, regiao, ano: int) -> ee.ImageCollection:
    g, n, s = bandas

    def f(img):
        qa = img.select("QA_PIXEL")
        limpo = qa.bitwiseAnd(0b11110).eq(0)          # sem nuvem dilatada, cirrus, nuvem e sombra
        sr = img.select([g, n, s]).multiply(0.0000275).add(-0.2).rename(["g", "n", "s"])
        mndwi = sr.normalizedDifference(["g", "s"]).rename("mndwi")
        ndmi = sr.normalizedDifference(["n", "s"]).rename("ndmi")
        return mndwi.addBands(ndmi).updateMask(limpo)

    return (ee.ImageCollection(colecao).filterBounds(regiao)
            .filterDate(f"{ano}-01-01", f"{ano + 1}-01-01").map(f))


LOTE = 200   # pontos por requisição; cada lote filtra as cenas só pela sua própria área


def run_lote(ano: int, k: int, ids: list, todos: ee.FeatureCollection) -> tuple:
    arq = C.OUT / "checkpoints_umidade" / "lotes" / f"{ano}_{k:02d}.csv"
    if arq.exists():
        return ano, k
    pts = todos.filter(ee.Filter.inList("TARGETID", ids))
    regiao = pts.geometry().bounds().buffer(100)
    col = ee.ImageCollection([])
    for c, b in SENSORES.items():
        col = col.merge(indices(c, b, regiao, ano))
    m = col.select("mndwi")
    img = ee.Image.cat([
        m.count().rename("n_obs"),
        m.map(lambda i: i.gt(0)).sum().rename("n_mndwi_pos"),
        m.map(lambda i: i.gt(-0.2)).sum().rename("n_mndwi_m02"),
        m.reduce(ee.Reducer.percentile([90])).rename("mndwi_p90"),
        m.median().rename("mndwi_med"),
        col.select("ndmi").median().rename("ndmi_med"),
    ])
    red = img.reduceRegions(collection=pts, reducer=ee.Reducer.first(), crs=C.CRS, crsTransform=C.CRS_TRANSFORM,
                            tileScale=16)
    for t in range(5):
        try:
            feats = red.getInfo()["features"]
            break
        except Exception as e:  # noqa: BLE001
            print(f"{ano} lote {k}: erro {e!s:.120}; tentativa {t + 1}")
            time.sleep(15 * (t + 1))
    else:
        raise RuntimeError(f"{ano} lote {k} falhou")
    cols = ["n_obs", "n_mndwi_pos", "n_mndwi_m02", "mndwi_p90", "mndwi_med", "ndmi_med"]
    rows = [{"TARGETID": ft["properties"]["TARGETID"], "ano": ano, **{c: ft["properties"].get(c) for c in cols}} for ft in feats]
    arq.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(arq, index=False)
    return ano, k


def main() -> None:
    ee.Initialize(project=C.EE_PROJECT, opt_url=C.HIGHVOLUME)
    todos = ee.FeatureCollection(PONTOS).filter(ee.Filter.inList("BIOMA_250K", BIOMAS)).select(["TARGETID"])
    info = todos.map(lambda f: f.set("lon", f.geometry().coordinates().get(0), "lat", f.geometry().coordinates().get(1)))                 .reduceColumns(ee.Reducer.toList(3), ["TARGETID", "lon", "lat"]).get("list").getInfo()
    pt = pd.DataFrame(info, columns=["TARGETID", "lon", "lat"])
    print("pontos:", len(pt))
    # lotes espacialmente compactos: faixas de latitude e, dentro delas, ordenação por longitude
    pt = pt.assign(faixa=(pt.lat // 1)).sort_values(["faixa", "lon"])
    lotes = [pt.TARGETID.iloc[i:i + LOTE].tolist() for i in range(0, len(pt), LOTE)]
    pendentes = [a for a in ANOS if not (C.OUT / "checkpoints_umidade" / f"{a}.csv").exists()]
    print(f"{len(lotes)} lotes; anos pendentes: {pendentes}")
    falhas = []
    with ThreadPoolExecutor(C.WORKERS) as ex:
        futs = {ex.submit(run_lote, a, k, ids, todos): (a, k) for a in pendentes for k, ids in enumerate(lotes)}
        for n, fu in enumerate(as_completed(futs), 1):
            try:
                a, k = fu.result()
                print(f"{a} lote {k} ok ({n}/{len(futs)})")
            except Exception as e:  # noqa: BLE001
                falhas.append(futs[fu])
                print(e)
    for a in pendentes:
        fs = [C.OUT / "checkpoints_umidade" / "lotes" / f"{a}_{k:02d}.csv" for k in range(len(lotes))]
        if all(f.exists() for f in fs):
            pd.concat([pd.read_csv(f) for f in fs], ignore_index=True).to_csv(C.OUT / "checkpoints_umidade" / f"{a}.csv", index=False)
    if falhas:
        print("lotes com falha (rode de novo):", falhas)
        return
    df = pd.concat([pd.read_csv(C.OUT / "checkpoints_umidade" / f"{a}.csv") for a in ANOS], ignore_index=True)
    out = C.OUT / "umidade_landsat_pantanal.csv"
    df.to_csv(out, index=False)
    print("->", out)


if __name__ == "__main__":
    main()
