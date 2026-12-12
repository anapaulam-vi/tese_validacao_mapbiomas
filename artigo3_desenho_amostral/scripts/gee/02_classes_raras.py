"""
Melhoria (4) do desenho amostral: teste da amostra complementar de classes raras (amostra mestra com número aleatório permanente).

Etapa 1 (--etapa contagem): pixels (900 m2) de cada classe rara por supercarta, na máscara acumulada de todos os anos de cada
coleção e no quadro (união das coleções em config.QUADRO). Saída: output/raras_contagem.csv
Etapa 2 (--etapa uso): com a alocação calculada da etapa 1 (N_POR_CLASSE por classe, proporcional à área do quadro, mínimo
MINIMO_SUPERCARTA onde a classe existe), conta por supercarta e coleção:
  P_<classe>    pontos do conjunto fixo que caem na classe no mapa da coleção (reaproveitáveis);
  gap_<classe>  pixels da classe fora do quadro (área sem pontos possíveis);
  novo_<classe> pontos novos que o mesmo limiar sortearia nessa área.
Saída: output/raras_uso.csv. O pixel entra no conjunto fixo se o número aleatório permanente (ee.Image.random(SEMENTE)) for
menor que o limiar t = n/N do estrato supercarta x classe; a probabilidade de inclusão é t.

Uso:
    python 02_classes_raras.py --etapa contagem
    python 02_classes_raras.py --etapa uso
"""
from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import ee
import pandas as pd

import config as C

CL = list(C.RARAS)
WORKERS = 8


DIV = 4          # cada supercarta é dividida em DIV x DIV pedaços (uma requisição por pedaço)
TILE_SCALE = 2   # tileScale=16 deixava cada requisição ~10x mais lenta; volta para 16 só se faltar memória
VALS = list(C.RARAS.values())
BITS = [2 ** i for i in range(len(CL))]


def bits(col: str) -> ee.Image:
    """Uma banda: bit i ligado se o pixel foi da classe rara i em algum ano da coleção."""
    img = ee.Image(C.COLECOES[col])
    ims = ee.ImageCollection.fromImages(img.bandNames().map(lambda b: img.select([b]).remap(VALS, BITS, 0).rename("b")))
    return ims.reduce(ee.Reducer.bitwiseOr()).rename("b")


def desempacota(bm: ee.Image) -> ee.Image:
    return ee.Image.cat([bm.bitwiseAnd(2 ** i).neq(0).rename(k) for i, k in enumerate(CL)]).unmask(0)


def mascaras(col: str) -> ee.Image:
    return desempacota(bits(col))


def quadro() -> ee.Image:
    return desempacota(ee.ImageCollection([bits(c) for c in C.QUADRO]).reduce(ee.Reducer.bitwiseOr()))


def pedacos(geom: dict) -> list:
    """Retângulos DIV x DIV que particionam o retângulo envolvente da supercarta (coordenadas no cliente)."""
    xs = [p[0] for p in geom["coordinates"][0]]
    ys = [p[1] for p in geom["coordinates"][0]]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    dx, dy = (x1 - x0) / DIV, (y1 - y0) / DIV
    return [[x0 + i * dx, y0 + j * dy, x0 + (i + 1) * dx, y0 + (j + 1) * dy] for j in range(DIV) for i in range(DIV)]


def reduz(img, regiao, rotulo):
    for t in range(6):
        ts = TILE_SCALE if t < 3 else 16
        try:
            return img.reduceRegion(ee.Reducer.sum(), regiao, crs=C.CRS, crsTransform=C.CRS_TRANSFORM, maxPixels=1e11,
                                    tileScale=ts).getInfo()
        except Exception as e:  # noqa: BLE001
            print(f"{rotulo}: erro {e!s:.120}; tentativa {t + 1} (tileScale {ts})")
            time.sleep(10 * (t + 1))
    raise RuntimeError(f"{rotulo} falhou")


def soma(code, sc, img, f, area=True):
    if f.exists():
        return code
    feat = ee.Feature(sc.filter(ee.Filter.stringStartsWith("code", code)).first())
    geom = feat.geometry()
    img = img.multiply(ee.Image.pixelArea().divide(900)) if area else img
    caixa = geom.bounds().getInfo()
    tot = {}
    for k, r in enumerate(pedacos(caixa)):
        fp = f.parent / f.stem / f"{k:02d}.json"
        if fp.exists():
            res = json.loads(fp.read_text())
        else:
            regiao = ee.Geometry.Rectangle(r, None, False).intersection(geom, 1)
            res = reduz(img, regiao, f"{f.parent.name} {code} pedaço {k}")
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(json.dumps(res))
        for b, v in res.items():
            tot[b] = tot.get(b, 0) + (v or 0)
    f.write_text(json.dumps(tot))
    return code


def rodar(nome, img, codes, sc, area=True):
    with ThreadPoolExecutor(WORKERS) as ex:
        futs = [ex.submit(soma, c, sc, img, C.OUT / "checkpoints_raras" / nome / f"{c}.json", area) for c in codes]
        for k, fu in enumerate(as_completed(futs), 1):
            print(f"{nome} {fu.result()} ok ({k}/{len(codes)})")
    return [{"alvo": nome, "codigo": c, **json.loads((C.OUT / "checkpoints_raras" / nome / f"{c}.json").read_text())} for c in codes]


def alocacao(cont: pd.DataFrame) -> dict:
    q = cont[cont.alvo == "quadro"].set_index("codigo")[CL]
    t = {}
    for k in CL:
        tot = q[k].sum()
        for code, v in q[k].items():
            n = 0 if v <= 0 else min(v, max(C.MINIMO_SUPERCARTA, round(C.N_POR_CLASSE * v / tot)))
            t.setdefault(code, {})[k] = n / v if v > 0 else 0.0
    return t


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--etapa", choices=["contagem", "uso"], required=True)
    a = ap.parse_args()
    ee.Initialize(project=C.EE_PROJECT, opt_url=C.HIGHVOLUME)
    sc = ee.FeatureCollection(C.SUPERCARTAS)
    codes = sorted({c[:7] for c in sc.aggregate_array("code").getInfo()})
    limite = ee.Image(C.LIMITE).gt(0)
    if a.etapa == "contagem":
        linhas = rodar("quadro", quadro().updateMask(limite), codes, sc)
        for col in C.COLECOES:
            linhas += rodar(col, mascaras(col).updateMask(limite), codes, sc)
        pd.DataFrame(linhas).to_csv(C.OUT / "raras_contagem.csv", index=False)
        print("->", C.OUT / "raras_contagem.csv")
        return
    cont = pd.read_csv(C.OUT / "raras_contagem.csv")
    t = alocacao(cont)
    (C.OUT / "raras_limiares.json").write_text(json.dumps(t))
    fc = sc.map(lambda f: f.set(ee.Dictionary(ee.Dictionary(t).get(ee.String(f.get("code")).slice(0, 7), {k: 0 for k in CL}))))
    T = ee.Image.cat([fc.reduceToImage([k], ee.Reducer.first()).rename(k) for k in CL]).unmask(0)
    key = ee.Image.random(C.SEMENTE)
    F = quadro()
    P = F.And(key.lt(T)).reduce(ee.Reducer.max())
    linhas = []
    for col in C.COLECOES:
        M = mascaras(col)
        area = ee.Image.pixelArea().divide(900)
        # P e novo: contagem de pontos (pixels sorteados); gap: área em pixels de 900 m2
        img = ee.Image.cat([M.And(P).rename(["P_" + k for k in CL]),
                            M.And(F.Not()).multiply(area).rename(["gap_" + k for k in CL]),
                            M.And(F.Not()).And(key.lt(T)).rename(["novo_" + k for k in CL])]).updateMask(limite)
        for r in rodar("uso_" + col, img, codes, sc, area=False):
            r["colecao"] = col
            linhas.append(r)
    pd.DataFrame(linhas).to_csv(C.OUT / "raras_uso.csv", index=False)
    print("->", C.OUT / "raras_uso.csv")


if __name__ == "__main__":
    main()
