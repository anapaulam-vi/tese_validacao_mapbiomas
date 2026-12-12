"""
Melhoria (2) do desenho amostral: pixels por supercarta x classe do mapa, em cada coleção e ano, para a pós-estratificação
dos pesos pelas classes do mapa avaliado.

Para cada supercarta, um único reduceRegion com frequencyHistogram em todas as bandas (anos) da coleção, dentro do limite atual.
As contagens são reescaladas para pixels de 900 m2 pelo total da supercarta (totais_estratos_nasadem.csv), a mesma unidade dos
totais do desenho (a área do pixel varia pouco dentro de uma supercarta de 3 x 2 graus).

Uso:
    python 01_pixels_classe_mapa.py --colecoes c11            # uma coleção
    python 01_pixels_classe_mapa.py                           # todas
Saída: output/pixels_classe_mapa_<colecao>.csv  (colecao, codigo, ano, classe, contagem, pixels_900m2)
Rode de novo se der timeout: as supercartas prontas ficam em output/checkpoints_classe/<colecao>/.
"""
from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import ee
import pandas as pd

import config as C


def run_one(col: str, code: str, sc: ee.FeatureCollection, img: ee.Image) -> str:
    f = C.OUT / "checkpoints_classe" / col / f"{code}.json"
    if f.exists():
        return code
    geom = ee.Feature(sc.filter(ee.Filter.stringStartsWith("code", code)).first()).geometry()
    red = img.reduceRegion(reducer=ee.Reducer.frequencyHistogram(), geometry=geom, crs=C.CRS, crsTransform=C.CRS_TRANSFORM, maxPixels=1e11, tileScale=16)
    for t in range(5):
        try:
            res = red.getInfo()
            break
        except Exception as e:  # noqa: BLE001
            print(f"{col} {code}: erro {e!s:.120}; tentativa {t + 1}")
            time.sleep(10 * (t + 1))
    else:
        raise RuntimeError(f"{col} {code} falhou")
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(res))
    return code


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--colecoes", nargs="*", default=list(C.COLECOES))
    a = ap.parse_args()
    ee.Initialize(project=C.EE_PROJECT, opt_url=C.HIGHVOLUME)
    sc = ee.FeatureCollection(C.SUPERCARTAS)
    codes = sorted({c[:7] for c in sc.aggregate_array("code").getInfo()})
    tot = pd.read_csv(C.TOTAIS_NASADEM).set_index("codigo")["total"]
    limite = ee.Image(C.LIMITE).gt(0)
    for col in a.colecoes:
        img = ee.Image(C.COLECOES[col]).updateMask(limite)
        print(f"{col}: {len(codes)} supercartas")
        with ThreadPoolExecutor(C.WORKERS) as ex:
            futs = [ex.submit(run_one, col, c, sc, img) for c in codes]
            for k, fu in enumerate(as_completed(futs), 1):
                print(f"{col} {fu.result()} ok ({k}/{len(codes)})")
        linhas = []
        for code in codes:
            res = json.loads((C.OUT / "checkpoints_classe" / col / f"{code}.json").read_text())
            for banda, hist in res.items():
                if not hist or not banda.startswith("classification_"):
                    continue
                ano = int(banda[-4:])
                n = sum(hist.values())
                for classe, cont in hist.items():
                    linhas.append({"colecao": col, "codigo": code, "ano": ano, "classe": int(float(classe)), "contagem": cont,
                                   "pixels_900m2": tot[code] * cont / n})
        out = C.OUT / f"pixels_classe_mapa_{col}.csv"
        pd.DataFrame(linhas).to_csv(out, index=False)
        print(f"-> {out}")


if __name__ == "__main__":
    main()
