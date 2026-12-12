"""
Passo 1 — Extrai, para os 85.152 pontos, o rótulo da referência e a classe do
mapa em cada ano. Roda localmente (getInfo em lotes), sem exportar para o Drive.

Saída: dados/pontos_<colecao>.csv.gz, uma linha por ponto:
    TARGETID, PESO_AMOS, BIOMA_500K, ..., REF_<ano> (rótulo do TVI),
    MAP_<ano> (código bruto da coleção; vazio = pixel sem dado)

Uso:
    python 01_extrair_pontos.py --colecao c9                  # 1985–2022 (artigo)
    python 01_extrair_pontos.py --colecao c11                 # C11 pública (coverage_v3), 1985–2024
    python 01_extrair_pontos.py --colecao c9 --ano-final 2023 # -> pontos_c9_2023 (não sobrescreve)
    python 01_extrair_pontos.py --colecao c9 --teste 200      # só 200 pontos
Os lotes ficam em dados/cache_<colecao>/ e a extração continua de onde parou.
"""

from __future__ import annotations

import argparse
import time

import ee
import pandas as pd

import config as C

TAMANHO_LOTE = 2000
TENTATIVAS = 5


def com_tentativas(fn, *a, **k):
    for i in range(TENTATIVAS):
        try:
            return fn(*a, **k)
        except Exception as exc:  # cota, timeout, instabilidade
            if i == TENTATIVAS - 1:
                raise
            espera = 2 ** (i + 1)
            print(f"  falha ({exc}); nova tentativa em {espera}s")
            time.sleep(espera)


def imagem_colecao(colecao: str, anos: list[int]) -> tuple[ee.Image, list[int]]:
    img = ee.Image(C.ASSETS_COLECOES[colecao])
    bandas = img.bandNames().getInfo()
    anos_ok = [a for a in anos if f"classification_{a}" in bandas]
    faltam = sorted(set(anos) - set(anos_ok))
    if faltam:
        print(f"Aviso: {colecao} não tem os anos {faltam}; eles ficam de fora.")
    sel = [f"classification_{a}" for a in anos_ok]
    return img.select(sel, [f"MAP_{a}" for a in anos_ok]), anos_ok


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--colecao", default="c9", choices=sorted(C.ASSETS_COLECOES))
    ap.add_argument("--ano-final", type=int, default=None,
                    help="último ano (padrão: 2022 na c9, como no artigo; 2024 nas demais)")
    ap.add_argument("--project", default=C.GEE_PROJECT_PADRAO)
    ap.add_argument("--teste", type=int, default=0, help="extrai só N pontos (teste)")
    args = ap.parse_args()

    ee.Initialize(project=args.project, opt_url="https://earthengine-highvolume.googleapis.com")

    anos_pedidos = C.anos_padrao(args.colecao)
    if args.ano_final:
        anos_pedidos = list(range(C.ANO_INICIAL, args.ano_final + 1))
    img, anos = imagem_colecao(args.colecao, anos_pedidos)
    if not anos:
        raise SystemExit("Nenhuma banda classification_YYYY encontrada")
    rot = args.colecao
    if args.ano_final and args.ano_final != C.anos_padrao(args.colecao)[-1]:
        rot = f"{args.colecao}_{args.ano_final}"  # ex.: c9_2023, sem sobrescrever a c9 do artigo
    print(f"{rot}: {anos[0]}–{anos[-1]}")
    props = C.PROPS_PONTO + [f"CLASS_{a}" for a in anos]
    pontos = ee.FeatureCollection(C.ASSET_AMOSTRAS).select(props)

    ids = sorted(com_tentativas(pontos.aggregate_array("TARGETID").getInfo))
    print(f"{len(ids)} pontos no asset")
    if args.teste:
        ids = ids[: args.teste]

    cache = C.DIR_DADOS / f"cache_{rot}{'_teste' if args.teste else ''}"
    cache.mkdir(parents=True, exist_ok=True)

    lotes = [ids[i: i + TAMANHO_LOTE] for i in range(0, len(ids), TAMANHO_LOTE)]
    for n, lote in enumerate(lotes, 1):
        arq = cache / f"lote_{n:03d}.csv"
        if arq.exists():
            continue
        fc = pontos.filter(ee.Filter.inList("TARGETID", lote))
        # reduceRegions (e não sampleRegions) para manter pontos sem pixel.
        amostra = img.reduceRegions(collection=fc, reducer=ee.Reducer.first(), scale=30, tileScale=4)
        feats = com_tentativas(amostra.getInfo)["features"]
        pd.DataFrame([f["properties"] for f in feats]).to_csv(arq, index=False)
        print(f"lote {n}/{len(lotes)}: {len(feats)} pontos")

    df = pd.concat([pd.read_csv(f, dtype=str) for f in sorted(cache.glob("lote_*.csv"))])
    df = df.rename(columns={f"CLASS_{a}": f"REF_{a}" for a in anos})
    for a in anos:  # reduceRegions nomeia a saída pela banda; garante a coluna
        if f"MAP_{a}" not in df:
            df[f"MAP_{a}"] = pd.NA
    df["PESO_AMOS"] = df["PESO_AMOS"].str.replace(",", ".").astype(float)
    df["TARGETID"] = df["TARGETID"].astype(float).astype(int)
    colunas = C.PROPS_PONTO + [f"REF_{a}" for a in anos] + [f"MAP_{a}" for a in anos]
    df = df[colunas].sort_values("TARGETID")
    assert df.TARGETID.is_unique, "TARGETID repetido"

    sufixo = "_teste" if args.teste else ""
    saida = C.DIR_DADOS / f"pontos_{rot}{sufixo}.csv.gz"
    df.to_csv(saida, index=False)
    print(f"Salvo: {saida} ({len(df)} pontos, {len(anos)} anos)")


if __name__ == "__main__":
    main()
