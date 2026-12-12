"""
Passo 2 — Calcula as métricas do artigo a partir de dados/pontos_<colecao>.csv.gz.

Saídas em resultados/<colecao>/ (áreas em Mha, % = do total de área dos pontos):
    componentes_mudanca.csv        Fig. 8: Quantity, Allocation, NA Allocation,
                                   Alternation, NA Alternation (ref e mapa, L1–L3)
    componentes_anuais_L{n}.csv    Fig. 7b: componentes por par de anos
    componentes_anuais_media.csv   Fig. 7a e %s do texto: média anual por nível
    componentes_classe_L{n}.csv    Fig. 4: componentes por classe e par de anos
    transicoes_de_para_L{n}.csv    Fig. 9 / Tabela S4: soma anual, Not Alternation e
                                   Alternation de cada transição (de -> para)
    matriz_L{n}_{REFERENCE|MAP}{0|1}.csv  Tabela S3 (ha): 0 = 1985×2022; 1 = soma dos pares
    pontos_L{n}.csv.gz             transições/alternação por ponto (ref e mapa)
    log_conversao.txt              rótulos não reconhecidos, pixels sem dado etc.

Uso:
    python 02_calcular.py --colecao c9               # 27 desconsiderado -> resultados/c9/
    python 02_calcular.py --colecao c11 --ano-final 2017   # período comum -> resultados/c11_ate2017/
    python 02_calcular.py --colecao c9 --na classe   # 27 como classe, como no artigo
                                                     #   -> resultados/c9_na_classe/
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

import alternation as A
import config as C


def para_nivel(L3: np.ndarray, nivel: int) -> np.ndarray:
    if nivel == 3:
        return L3
    L2 = np.vectorize(lambda c: C.L3_PARA_L2.get(c, c))(L3)
    if nivel == 2:
        return L2
    return np.vectorize(lambda c: C.L2_PARA_L1.get(c, -1))(L2)


def carregar(colecao: str, sufixo: str, log: list[str], tratamento_na: str, ano_final: int | None = None):
    df = pd.read_csv(C.DIR_DADOS / f"pontos_{colecao}{sufixo}.csv.gz", dtype={"TARGETID": int})
    anos = [a for a in C.ANOS if f"REF_{a}" in df and f"MAP_{a}" in df]
    if ano_final:
        if anos[-1] < ano_final:
            raise SystemExit(f"{colecao} só vai até {anos[-1]}; não dá para usar --ano-final {ano_final}")
        anos = [a for a in anos if a <= ano_final]
    log.append(f"{len(df)} pontos; anos {anos[0]}–{anos[-1]} ({len(anos)})")

    # Referência: rótulo -> L3
    ref_cols = [f"REF_{a}" for a in anos]
    rotulos = pd.unique(df[ref_cols].to_numpy().ravel())
    conv = {r: C.rotulo_ref_para_l3(r) for r in rotulos}
    desconhecidos = sorted(str(r) for r, v in conv.items() if v is None)
    if desconhecidos:
        raise SystemExit(f"Rótulos da referência sem correspondência em config.py: {desconhecidos}")
    R = df[ref_cols].apply(lambda s: s.map(conv)).to_numpy(dtype=int)

    # Mapa: código bruto -> L3; pixel sem dado (vazio ou 0) -> 27
    M = df[[f"MAP_{a}" for a in anos]].to_numpy(dtype=float)
    sem = np.isnan(M) | (M == 0)
    log.append(f"Mapa: {int(sem.sum())} ponto-anos sem pixel ({int(sem.any(1).sum())} pontos) -> tratados como 27")
    M = np.where(sem, C.NA, M).astype(int)
    M = np.vectorize(lambda c: C.MAPA_PARA_L3.get(c, c))(M)

    log.append(f"Referência: {int((R == C.NA).sum())} ponto-anos 'Not observed' "
               f"({int((R == C.NA).any(1).sum())} pontos)")
    if tratamento_na == "preencher":
        R, M = A.preencher_na(R), A.preencher_na(M)
        vazio = (R == C.NA).all(1) | (M == C.NA).all(1)
        log.append(f"Tratamento do 27: anos desconsiderados (classe antes/depois); "
                   f"{int(vazio.sum())} pontos sem nenhum ano observado ficam fora")
        df, R, M = df[~vazio].reset_index(drop=True), R[~vazio], M[~vazio]
    else:
        log.append("Tratamento do 27: mantido como classe (componentes NA)")

    w = (df["PESO_AMOS"] * C.HA_POR_PIXEL).to_numpy()
    log.append(f"Área total dos pontos: {w.sum() / 1e6:.1f} Mha")
    return df, R, M, w, anos


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--colecao", default="c9")
    ap.add_argument("--teste", action="store_true", help="usa pontos_<colecao>_teste")
    ap.add_argument("--ano-final", type=int, default=None,
                    help="corta a série neste ano (ex.: 2017, período comum a todas as coleções)")
    ap.add_argument("--na", choices=["preencher", "classe"], default=C.TRATAMENTO_NA,
                    help="anos 27: 'preencher' (padrão; classe antes/depois) ou 'classe' (como no artigo)")
    args = ap.parse_args()
    sufixo = "_teste" if args.teste else ""

    out = C.DIR_RESULTADOS / (f"{args.colecao}{sufixo}{'_na_classe' if args.na == 'classe' else ''}"
                              f"{f'_ate{args.ano_final}' if args.ano_final else ''}")
    out.mkdir(parents=True, exist_ok=True)
    log: list[str] = []
    df, R3, M3, w, anos = carregar(args.colecao, sufixo, log, args.na, args.ano_final)
    total = w.sum()
    mha = 1e6

    resumo, medias = [], []
    for n in C.NIVEIS:
        R, M = para_nivel(R3, n), para_nivel(M3, n)
        for X, nome in ((R, "REF"), (M, "MAP")):
            if (X == -1).any():
                cods = sorted(set(para_nivel(R3 if nome == "REF" else M3, 2)[X == -1]))
                raise SystemExit(f"{nome}: códigos sem nível 1 em config.L2_PARA_L1: {cods}")

        # Fig. 8 + diagnóstico do script R antigo (último par de anos omitido)
        classes = sorted(set(np.unique(R)) | set(np.unique(M)))
        for X, nome in ((R, "REFERENCE"), (M, "MAP")):
            r = A.resumo_componentes(X, w)
            p_leg = A.componentes_por_ponto(X)
            trans_sem_ultimo = (X[:, :-2] != X[:, 1:-1]).sum(1)
            r["ALTERNATION_TOTAL_SEM_ULTIMO_PAR"] = float(((trans_sem_ultimo - p_leg.NOT_ALTERNATION) * w).sum())
            resumo.append({"LEVEL": n, "DATASET": nome, **{k: v / mha for k, v in r.items()}})

            # Tabela S3 (ha), com o 27 como classe
            m0, m1 = A.matrizes(X, w, classes)
            for m, sfx in ((m0, "0"), (m1, "1")):
                m.index.name = "FROM"
                m.rename(index=C.NOMES_CLASSES, columns=C.NOMES_CLASSES) \
                 .to_csv(out / f"matriz_L{n}_{nome}{sfx}.csv")

        # Fig. 7
        anual = A.componentes_anuais(R, M, w, anos)
        anual_pct = anual.copy()
        anual_pct[A.COMPONENTES] = anual[A.COMPONENTES] / total * 100
        anual_pct.to_csv(out / f"componentes_anuais_L{n}.csv", index=False)
        medias.append({"LEVEL": n, **anual_pct[A.COMPONENTES].mean().to_dict()})

        # Fig. 4
        cl =A.componentes_anuais_classe(R, M, w, anos, classes)
        cl.insert(3, "CLASS_NAME", cl.CLASS.map(C.NOMES_CLASSES))
        num = cl.columns[4:]
        cl[num] = cl[num] / mha
        cl.to_csv(out / f"componentes_classe_L{n}.csv", index=False)

        # Fig. 9
        tr = []
        for X, nome in ((R, "REFERENCE"), (M, "MAP")):
            t = A.transicoes_de_para(X, w)
            t.insert(0, "DATASET", nome)
            tr.append(t)
        tr = pd.concat(tr)
        tr[["SUM_TRANSITIONS", "NOT_ALTERNATION", "ALTERNATION"]] /= mha
        tr["FROM_NAME"] = tr.FROM.map(C.NOMES_CLASSES)
        tr["TO_NAME"] = tr.TO.map(C.NOMES_CLASSES)
        tr.to_csv(out / f"transicoes_de_para_L{n}.csv", index=False)

        # Por ponto
        pr = A.componentes_por_ponto(R).add_prefix("REF_")
        pm = A.componentes_por_ponto(M).add_prefix("MAP_")
        pd.concat([df[C.PROPS_PONTO].reset_index(drop=True), pr, pm], axis=1) \
          .assign(AREA_HA=w).to_csv(out / f"pontos_L{n}.csv.gz", index=False)

    resumo = pd.DataFrame(resumo)
    resumo.to_csv(out / "componentes_mudanca.csv", index=False)
    pd.DataFrame(medias).to_csv(out / "componentes_anuais_media.csv", index=False)
    (out / "log_conversao.txt").write_text("\n".join(log), encoding="utf-8")

    print("\n".join(log))
    print("\nFig. 8 (Mha):")
    print(resumo[["LEVEL", "DATASET", "QUANTITY", "ALLOCATION", "NA_ALLOCATION",
                  "ALTERNATION", "NA_ALTERNATION"]].round(1).to_string(index=False))
    print("\nMédia anual (% da área):")
    print(pd.DataFrame(medias).round(2).to_string(index=False))
    print(f"\nResultados em {out}")


if __name__ == "__main__":
    main()
