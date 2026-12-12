"""Testes com os exemplos das figuras do artigo. Rodar: python -m pytest tests -q"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from alternation import (  # noqa: E402
    classificar_par, componentes_anuais_classe, componentes_por_ponto,
    matrizes, preencher_na, quantidade_alocacao, resumo_componentes, transicoes_de_para,
)
from config import NA, esqueleto, rotulo_ref_para_l3  # noqa: E402

F, P, A, U = 3, 15, 19, 24  # forest, pasture, agriculture, urban


def test_figura6():
    """Fig. 6: Alternation da referência = 3, do mapa = 2."""
    ref = [F, F, P, P, A, A, F, F]
    mapa = [F, F, F, P, A, A, U, U]
    p = componentes_por_ponto(np.array([ref, mapa]))
    assert p.ALTERNATION.tolist() == [3, 2]
    assert p.NOT_ALTERNATION.tolist() == [0, 1]
    assert p.N_TRANS.tolist() == [3, 3]


def test_identidade_pontius():
    """Σ transições = extensão + alternação, em séries aleatórias com 27."""
    rng = np.random.default_rng(0)
    X = rng.choice([3, 15, 19, NA], size=(5000, 38), p=[.5, .3, .15, .05])
    p = componentes_por_ponto(X)
    assert (p.N_TRANS == p.NOT_ALTERNATION + p.ALTERNATION).all()
    assert (p.ALTERNATION == p.ALTERNATION_VALID + p.ALTERNATION_NA).all()
    assert (p.ALTERNATION_NA >= 0).all()


def test_na_no_meio():
    """F→27→F: duas transições criadas só pelo 27 = NA alternation 2."""
    p = componentes_por_ponto(np.array([[F, NA, F]]))
    assert p.ALTERNATION_VALID[0] == 0 and p.ALTERNATION_NA[0] == 2
    # F→27→P: uma mudança real escondida pelo 27 -> alternação 1, toda NA
    p = componentes_por_ponto(np.array([[F, NA, P]]))
    assert p.NOT_ALTERNATION[0] == 1 and p.NOT_ALTERNATION_NA[0] == 0
    assert p.ALTERNATION_VALID[0] == 0 and p.ALTERNATION_NA[0] == 1


def test_quantidade_alocacao():
    # 2 pontos trocam F<->P (alocação 2), 1 ponto F->A (quantidade 1)
    ini = np.array([F, P, F, F])
    fim = np.array([P, F, A, F])
    qa = quantidade_alocacao(ini, fim, np.ones(4))
    assert qa == {"QUANTITY": 1.0, "ALLOCATION": 2.0}


def test_componentes_figura3():
    r0, r1 = np.array([F, F, F, F, F, F]), np.array([F, P, F, P, P, F])
    m0, m1 = np.array([F, F, F, F, F, U]), np.array([F, F, P, P, A, U])
    assert classificar_par(r0, r1, m0, m1).tolist() == [
        "CORRECT_STABLE", "MISS", "FALSE_ALARM", "CORRECT_HIT", "WRONG_HIT", "WRONG_STABLE"]
    assert classificar_par([NA], [F], [F], [F]).tolist() == ["NO_DATA"]


def test_componentes_classe_figura4():
    R = np.array([[F, P], [F, F], [P, F]])
    M = np.array([[F, P], [F, P], [P, P]])
    d = componentes_anuais_classe(R, M, np.ones(3), [2000, 2001], [F])
    linha = d.iloc[0]
    # ponto1: L/L = correct hit; ponto2: SP/L = false alarm; ponto3: G/SA = miss
    assert (linha.CORRECT_HIT, linha.FALSE_ALARM, linha.MISS) == (1, 1, 1)


def test_resumo_soma():
    X = np.array([[F, P, F], [F, F, P], [NA, F, F]])
    r = resumo_componentes(X, np.array([1.0, 2.0, 4.0]))
    assert r["NA_ALLOCATION"] == 4.0
    assert r["ALTERNATION"] == 2.0  # ponto 1: F→P→F


def test_rotulos_codificacao_quebrada():
    assert rotulo_ref_para_l3("FORMAÇÃO FLORESTAL") == 3
    assert rotulo_ref_para_l3("FORMA��O FLORESTAL") == 3
    assert rotulo_ref_para_l3("FORMAÇ??O FLORESTAL") == 3
    assert rotulo_ref_para_l3("N�O OBSERVADO") == NA
    assert rotulo_ref_para_l3("OUTRA �REA N�O VEGETADA") == 25
    assert rotulo_ref_para_l3("CLASSE INVENTADA") is None
    assert esqueleto("Formação Savânica") == "FORMAO SAVNICA"


def test_matrizes_e_transicoes():
    """M1 − M0 fora da diagonal = alternação por transição (Tabela S4)."""
    X = np.array([[F, P, F, P], [F, F, P, P]])
    w = np.array([1.0, 2.0])
    m0, m1 = matrizes(X, w, [F, P])
    assert m0.loc[F, P] == 3.0 and m1.loc[F, P] == 4.0 and m1.loc[P, F] == 1.0
    assert m1.to_numpy().sum() == w.sum() * 3
    tr = transicoes_de_para(X, w).set_index(["FROM", "TO"])
    assert tr.loc[(F, P), "ALTERNATION"] == 1.0
    assert tr.loc[(P, F), "ALTERNATION"] == 1.0


def test_preencher_na():
    X = np.array([[F, NA, P], [F, NA, F], [NA, NA, F, P], [F, P, NA, NA], [NA, NA, NA, NA]], dtype=object)
    lin = [preencher_na(np.array([r])) [0].tolist() for r in X]
    assert lin[0] == [F, F, P]            # F→27→P: uma transição F→P
    assert lin[1] == [F, F, F]            # F→27→F: nenhuma
    assert lin[2] == [F, F, F, P]         # início sem dado: primeira classe observada
    assert lin[3] == [F, P, P, P]         # fim sem dado: última classe observada
    assert lin[4] == [NA] * 4             # nunca observado: fica 27 (excluído no 02)
    p = componentes_por_ponto(preencher_na(np.array([[F, NA, P], [F, NA, F]])))
    assert p.N_TRANS.tolist() == [1, 0] and p.ALTERNATION.tolist() == [0, 0]


if __name__ == "__main__":  # roda sem pytest: python tests/test_alternation.py
    testes = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for t in testes:
        t()
        print("ok ", t.__name__)
    print(f"{len(testes)} testes passaram")
