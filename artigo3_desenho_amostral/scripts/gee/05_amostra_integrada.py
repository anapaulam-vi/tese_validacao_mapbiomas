"""
Amostra integrada (Artigo 3, desenho de amostragem): extrai do Earth Engine o que falta para reunir, numa única tabela,
os 85.152 pontos, os pontos das lagoas (melhoria A3) e os pontos da amostra de classes raras (melhoria A4).

Etapas (cada uma com checkpoint; se der timeout, rode de novo e ele continua):
  --etapa raras     pixels sorteados da amostra de classes raras: pixel no quadro da classe com número aleatório
                    permanente menor que o limiar da supercarta (output/raras_limiares.json, saída do 02 --etapa uso).
                    Saída: output/integrada_raras.csv (lon, lat, supercarta, key, pi2, classe de declividade NASADEM,
                    bioma 2025 e uma coluna 0/1 por classe rara do quadro).
  --etapa pontos    para os 85.152 pontos: número aleatório (key), pi2 (maior limiar entre as classes raras cujo quadro
                    contém o ponto) e sel_rara (1 se o ponto também seria sorteado na amostra de classes raras).
                    Saída: output/integrada_pontos85k.csv
  --etapa lagoas    pontos das lagoas (Patos, Mirim lado brasileiro, Mangueira): em cada lagoa x supercarta, os n_L pixels
                    de água com os menores números aleatórios permanentes (mesma semente), isto é, um sorteio aleatório
                    simples reprodutível e ampliável. Água = classe 33 da Coleção 10 em 2015, a mesma usada no cálculo de
                    n_L (lagoas_pontos_por_estrato.csv). Saída: output/integrada_lagoas.csv

Depois: python 06_monta_amostra_integrada.py  (local, sem Earth Engine)

Uso:
    python 05_amostra_integrada.py --etapa raras
    python 05_amostra_integrada.py --etapa pontos
    python 05_amostra_integrada.py --etapa lagoas
"""
from __future__ import annotations

import argparse
import json
import math
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import ee
import pandas as pd

import config as C

CL = list(C.RARAS)
VALS = list(C.RARAS.values())
BITS = [2 ** i for i in range(len(CL))]
WORKERS = 6
DIV = 4
ASSET_PONTOS = "projects/mapbiomas-workspace/VALIDACAO/mapbiomas_85k_col5_points_w_edge_and_edited_v4"
ID = "TARGETID"
DEM = "NASA/NASADEM_HGT/001"
LAGOAS_CSV = Path(r"./resultados/lagoas_pontos_por_estrato.csv")
AGUA_IMG = C.B + "collection10/mapbiomas_brazil_collection10_integration_v2"
POL = {  # mesmos polígonos de lagoa_patos2.py / lagoa_patos3.py
    "Lagoa dos Patos": [[-51.40, -30.15], [-50.95, -30.25], [-50.55, -30.75], [-50.70, -31.10], [-51.20, -31.55],
                        [-51.70, -31.95], [-52.05, -32.12], [-52.20, -32.05], [-52.30, -31.80], [-51.95, -31.35],
                        [-51.55, -31.00], [-51.30, -30.70], [-51.45, -30.35]],
    "Lagoa Mirim (lado brasileiro)": [[-52.75, -32.15], [-52.45, -32.25], [-52.80, -32.80], [-53.20, -33.20],
                                      [-53.55, -33.75], [-53.75, -33.55], [-53.45, -32.95], [-53.10, -32.45]],
    "Lagoa Mangueira": [[-52.95, -32.95], [-52.75, -33.05], [-53.15, -33.55], [-53.45, -33.70], [-53.55, -33.55],
                        [-53.25, -33.15]],
}
CK = C.OUT / "checkpoints_integrada"
PROJ = None


def alocacao_lagoas(tab: pd.DataFrame) -> pd.DataFrame:
    """n_L por lagoa: arredondamento por estrato (soma dos n exatos do estrato), repartido entre as lagoas pelo maior resto.
    Reproduz os 164 pontos dos Resultados (SI-22-V_D01: 131; SH-22-Z_D01: 33)."""
    tab = tab.copy()
    tab["n_aloc"] = tab["n_lagoa_exato"].astype(float).apply(math.floor)
    for _, g in tab.groupby("estrato"):
        falta = int(round(g["n_lagoa_exato"].sum())) - int(g["n_aloc"].sum())
        resto = (g["n_lagoa_exato"] - g["n_aloc"]).sort_values(ascending=False)
        for idx in resto.index[:max(falta, 0)]:
            tab.loc[idx, "n_aloc"] += 1
    tab["n_aloc"] = tab["n_aloc"].astype(int)
    return tab


def proj():
    global PROJ
    if PROJ is None:
        PROJ = ee.Projection(C.CRS, C.CRS_TRANSFORM)
    return PROJ


def bits(col: str) -> ee.Image:
    img = ee.Image(C.COLECOES[col])
    ims = ee.ImageCollection.fromImages(img.bandNames().map(lambda b: img.select([b]).remap(VALS, BITS, 0).rename("b")))
    return ims.reduce(ee.Reducer.bitwiseOr()).rename("b")


def quadro() -> ee.Image:
    bm = ee.ImageCollection([bits(c) for c in C.QUADRO]).reduce(ee.Reducer.bitwiseOr())
    return ee.Image.cat([bm.bitwiseAnd(2 ** i).neq(0).rename(k) for i, k in enumerate(CL)]).unmask(0)


def declividade() -> ee.Image:
    dem = ee.Image(DEM).select("elevation")
    s = ee.Terrain.slope(dem).multiply(math.pi / 180).tan().multiply(100)
    return (ee.Image(0).where(s.gte(0).And(s.lte(3)), 1).where(s.gt(3).And(s.lte(8)), 2)
            .where(s.gt(8).And(s.lte(20)), 3).where(s.gt(20).And(s.lte(45)), 4)
            .where(s.gt(45).And(s.lte(75)), 5).where(s.gt(75), 6).rename("decl_nasadem"))


def imagens(sc):
    """key (número aleatório permanente), T por classe, quadro F por classe, pi2 e seleção."""
    t = json.loads((C.OUT / "raras_limiares.json").read_text())
    fc = sc.map(lambda f: f.set(ee.Dictionary(ee.Dictionary(t).get(ee.String(f.get("code")).slice(0, 7),
                                                                     {k: 0 for k in CL}))))
    T = ee.Image.cat([fc.reduceToImage([k], ee.Reducer.first()).rename(k) for k in CL]).unmask(0)
    key = ee.Image.random(C.SEMENTE).rename("key")
    F = quadro()
    pi2 = F.multiply(T).reduce(ee.Reducer.max()).rename("pi2")
    sel = F.And(key.lt(T)).reduce(ee.Reducer.max()).rename("sel_rara")
    return key, T, F, pi2, sel


def pedacos(geom: dict) -> list:
    xs = [p[0] for p in geom["coordinates"][0]]
    ys = [p[1] for p in geom["coordinates"][0]]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    dx, dy = (x1 - x0) / DIV, (y1 - y0) / DIV
    return [[x0 + i * dx, y0 + j * dy, x0 + (i + 1) * dx, y0 + (j + 1) * dy] for j in range(DIV) for i in range(DIV)]


def tenta(fn, rotulo):
    for t in range(6):
        try:
            return fn(4 if t < 3 else 16)
        except Exception as e:  # noqa: BLE001
            print(f"{rotulo}: erro {e!s:.120}; tentativa {t + 1}")
            time.sleep(10 * (t + 1))
    raise RuntimeError(f"{rotulo} falhou")


def feats(fc_info: dict, extra: dict) -> list:
    out = []
    for f in fc_info["features"]:
        lon, lat = f["geometry"]["coordinates"]
        out.append({**extra, "lon": lon, "lat": lat, **f["properties"]})
    return out


# ------------------------------------------------------------------ raras
def raras_supercarta(code, sc, img, limite):
    f = CK / "raras" / f"{code}.json"
    if f.exists():
        return code
    geom = ee.Feature(sc.filter(ee.Filter.stringStartsWith("code", code)).first()).geometry()
    linhas = []
    for k, r in enumerate(pedacos(geom.bounds().getInfo())):
        fp = CK / "raras" / code / f"{k:02d}.json"
        if fp.exists():
            linhas += json.loads(fp.read_text())
            continue
        regiao = ee.Geometry.Rectangle(r, None, False).intersection(geom, 1)
        res = tenta(lambda ts: img.updateMask(limite).sample(region=regiao, projection=proj(), geometries=True,
                                                             dropNulls=True, tileScale=ts).getInfo(),
                    f"raras {code} pedaço {k}")
        lk = feats(res, {"supercarta": code})
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(json.dumps(lk))
        linhas += lk
    f.write_text(json.dumps(linhas))
    return code


def etapa_raras(sc, codes):
    key, T, F, pi2, sel = imagens(sc)
    limite = ee.Image(C.LIMITE)
    img = (ee.Image.cat([key, pi2, F.rename(["q_" + k for k in CL]), declividade(), limite.rename("bioma25")])
           .updateMask(sel))
    with ThreadPoolExecutor(WORKERS) as ex:
        futs = [ex.submit(raras_supercarta, c, sc, img, limite.gt(0)) for c in codes]
        for k, fu in enumerate(as_completed(futs), 1):
            print(f"raras {fu.result()} ok ({k}/{len(codes)})")
    linhas = []
    for c in codes:
        linhas += json.loads((CK / "raras" / f"{c}.json").read_text())
    df = pd.DataFrame(linhas)
    df.to_csv(C.OUT / "integrada_raras.csv", index=False)
    print("->", C.OUT / "integrada_raras.csv", len(df), "pixels sorteados")


# ------------------------------------------------------------------ 85k pontos
def etapa_pontos(sc):
    key, T, F, pi2, sel = imagens(sc)
    img = ee.Image.cat([key, pi2, sel])
    pts = ee.FeatureCollection(ASSET_PONTOS).sort(ID).select([ID])
    n = pts.size().getInfo()
    lista = pts.toList(n)
    lote = 3000
    (CK / "pontos").mkdir(parents=True, exist_ok=True)

    def um(i):
        f = CK / "pontos" / f"{i:03d}.json"
        if f.exists():
            return i
        sub = ee.FeatureCollection(lista.slice(i * lote, (i + 1) * lote))
        res = tenta(lambda ts: img.reduceRegions(sub, ee.Reducer.first(), crs=C.CRS, crsTransform=C.CRS_TRANSFORM,
                                                 tileScale=ts).getInfo(), f"pontos lote {i}")
        f.write_text(json.dumps([x["properties"] for x in res["features"]]))
        return i

    nl = math.ceil(n / lote)
    with ThreadPoolExecutor(WORKERS) as ex:
        for k, fu in enumerate(as_completed([ex.submit(um, i) for i in range(nl)]), 1):
            print(f"pontos lote {fu.result()} ok ({k}/{nl})")
    linhas = []
    for i in range(nl):
        linhas += json.loads((CK / "pontos" / f"{i:03d}.json").read_text())
    df = pd.DataFrame(linhas)
    df.to_csv(C.OUT / "integrada_pontos85k.csv", index=False)
    print("->", C.OUT / "integrada_pontos85k.csv", len(df), "pontos")


# ------------------------------------------------------------------ lagoas
def etapa_lagoas(sc):
    key, T, F, pi2, sel = imagens(sc)
    agua = ee.Image(AGUA_IMG).select("classification_2015").eq(33)
    tab = alocacao_lagoas(pd.read_csv(LAGOAS_CSV, encoding="utf-8-sig", comment="#").dropna(subset=["lagoa"]))
    (CK / "lagoas").mkdir(parents=True, exist_ok=True)
    saida = []
    for _, r in tab.iterrows():
        n, NL = int(r["n_aloc"]), float(r["N_lagoa_900m2"])
        f = CK / "lagoas" / f"{r['lagoa'][:12]}_{r['supercarta']}.json".replace(" ", "_")
        if not f.exists():
            g = ee.Feature(sc.filter(ee.Filter.stringStartsWith("code", r["supercarta"])).first()).geometry()
            regiao = g.intersection(ee.Geometry.Polygon([POL[r["lagoa"]]]), ee.ErrorMargin(30))
            fator = 3.0
            while True:
                lim = min(1.0, fator * n / NL)
                img = ee.Image.cat([key, pi2]).updateMask(agua.And(key.lt(lim)))
                res = tenta(lambda ts: img.sample(region=regiao, projection=proj(), geometries=True, dropNulls=True,
                                                  tileScale=ts).getInfo(), f"lagoa {r['lagoa']} {r['supercarta']}")
                lk = feats(res, {"lagoa": r["lagoa"], "supercarta": r["supercarta"]})
                if len(lk) >= n or lim >= 1.0:
                    break
                fator *= 2
            lk = sorted(lk, key=lambda x: x["key"])[:n]
            f.write_text(json.dumps(lk))
        lk = json.loads(f.read_text())
        print(r["lagoa"], r["supercarta"], len(lk), "de", n)
        saida += lk
    df = pd.DataFrame(saida)
    df.to_csv(C.OUT / "integrada_lagoas.csv", index=False)
    print("->", C.OUT / "integrada_lagoas.csv", len(df), "pontos")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--etapa", choices=["raras", "pontos", "lagoas"], required=True)
    a = ap.parse_args()
    ee.Initialize(project=C.EE_PROJECT, opt_url=C.HIGHVOLUME)
    sc = ee.FeatureCollection(C.SUPERCARTAS)
    if a.etapa == "raras":
        codes = sorted({c[:7] for c in sc.aggregate_array("code").getInfo()})
        etapa_raras(sc, codes)
    elif a.etapa == "pontos":
        etapa_pontos(sc)
    else:
        etapa_lagoas(sc)


if __name__ == "__main__":
    main()
