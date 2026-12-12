"""
Configuração do cálculo de Alternação (Matos et al., 2025, IJDE 18:1, 2528604).

Tudo o que é escolha metodológica fica aqui, para que os scripts não tenham
números "mágicos" (colunas, linhas, anos) espalhados pelo código.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

# -----------------------------------------------------------------------------
# Pastas
# -----------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
DIR_DADOS = ROOT / "dados"
DIR_RESULTADOS = ROOT / "resultados"

# -----------------------------------------------------------------------------
# Período e dados do artigo
# -----------------------------------------------------------------------------
# Artigo: Coleção 9, 1985–2022, 85.152 pontos (base de referência v2.1).
# Referência atual (asset abaixo, reeditada depois do artigo) vai até 2024.
ANO_INICIAL = 1985
ANO_FINAL_ARTIGO = 2022   # usado para a c9 (reprodução do artigo)
ANO_FINAL = 2024          # demais coleções (cada uma usa os anos que tiver)


def anos_padrao(colecao: str) -> list[int]:
    fim = ANO_FINAL_ARTIGO if colecao == "c9" else ANO_FINAL
    return list(range(ANO_INICIAL, fim + 1))


ANOS = list(range(ANO_INICIAL, ANO_FINAL + 1))  # todos os anos possíveis

GEE_PROJECT_PADRAO = "steel-ace-464818-n7"

ASSET_AMOSTRAS = (
    "projects/mapbiomas-workspace/VALIDACAO/"
    "mapbiomas_85k_col5_points_w_edge_and_edited_v3"
)

# Mesmos assets usados em Workspace/mapbiomas_accuracy_local_vscode.
ASSETS_COLECOES = {
    "c31": "projects/mapbiomas-public/assets/brazil/lulc/collection3_1/mapbiomas_collection31_integration_v1",
    "c4": "projects/mapbiomas-public/assets/brazil/lulc/collection4/mapbiomas_collection40_integration_v1",
    "c41": "projects/mapbiomas-public/assets/brazil/lulc/collection4_1/mapbiomas_collection41_integration_v1",
    "c5": "projects/mapbiomas-public/assets/brazil/lulc/collection5/mapbiomas_collection50_integration_v1",
    "c6": "projects/mapbiomas-public/assets/brazil/lulc/collection6/mapbiomas_collection60_integration_v1",
    "c7": "projects/mapbiomas-public/assets/brazil/lulc/collection7/mapbiomas_collection70_integration_v2",
    "c71": "projects/mapbiomas-public/assets/brazil/lulc/collection7_1/mapbiomas_collection71_integration_v1",
    "c8": "projects/mapbiomas-public/assets/brazil/lulc/collection8/mapbiomas_collection80_integration_v1",
    "c9": "projects/mapbiomas-public/assets/brazil/lulc/collection9/mapbiomas_collection90_integration_v1",
    "c10": "projects/mapbiomas-public/assets/brazil/lulc/collection10/mapbiomas_brazil_collection10_integration_v2",
    "c101": "projects/mapbiomas-public/assets/brazil/lulc/collection10_1/mapbiomas_brazil_collection10_1_coverage_v1",
    # C11 pública (v1 e v2 sem acesso em 11/11/2026; v3 = 1985–2025)
    "c11": "projects/mapbiomas-public/assets/brazil/lulc/collection11/mapbiomas_brazil_collection11_coverage_v3",
}

# Propriedades dos pontos levadas para a tabela local.
PROPS_PONTO = ["TARGETID", "PESO_AMOS", "BIOMA_500K", "CARTA_2", "DECLIVIDAD", "LAT", "LON"]

# Área de um pixel Landsat (ha). Área do ponto = PESO_AMOS × 0,09 ha.
HA_POR_PIXEL = 0.09

# -----------------------------------------------------------------------------
# Classe "Not observed" (sem dado na referência)
# -----------------------------------------------------------------------------
NA = 27

# Como tratar os anos sem dado (27) na referência e no mapa:
#   "preencher": o ano é desconsiderado e a série compara a classe de antes com
#                a de depois (F→27→P vira F→F→P: uma transição; F→27→F: nenhuma).
#                No início/fim da série, usa a primeira/última classe observada.
#                Ponto sem nenhum ano observado fica fora do cálculo.  (PADRÃO)
#   "classe":    27 é mantido como classe, gerando os componentes NA
#                (NA Allocation, NA Alternation), como na Fig. 8 do artigo.
TRATAMENTO_NA = "preencher"

# -----------------------------------------------------------------------------
# Referência: rótulo do TVI -> código nível 3 (Tabela 1 do artigo)
# -----------------------------------------------------------------------------
# Mesma correspondência do script oficial de acurácia.
REF_ROTULO_PARA_L3 = {
    "FORMAÇÃO FLORESTAL": 3,
    "FORMAÇÃO SAVÂNICA": 4,
    "MANGUE": 5,
    "FLORESTA INUNDÁVEL": 6,
    "CAMPO ALAGADO E ÁREA PANTANOSA": 11,
    "FORMAÇÃO CAMPESTRE": 12,
    "APICUM": 32,
    "AFLORAMENTO ROCHOSO": 29,
    "RESTINGA HERBÁCEA": 50,
    "PASTAGEM": 15,
    "LAVOURA TEMPORÁRIA": 19,
    "CANA": 20,
    "LAVOURA PERENE": 36,
    "FLORESTA PLANTADA": 9,
    "PRAIA E DUNA": 23,
    "INFRAESTRUTURA URBANA": 24,
    "VEGETAÇÃO URBANA": 25,  # como no script oficial de acurácia — CONFIRMAR
    "MINERAÇÃO": 30,
    "OUTRA ÁREA NÃO VEGETADA": 25,
    "RIO, LAGO E OCEANO": 33,
    "AQUICULTURA": 31,
    "NÃO OBSERVADO": NA,
}

# Rótulos que não são classe de cobertura: tratados como "Not observed".
REF_ROTULOS_SEM_CLASSE = {
    "ERRO", "DESMATAMENTO", "REGENERAÇÃO", "NÃO CONSOLIDADO", "",
}


def esqueleto(rotulo: str) -> str:
    """Chave ASCII tolerante à codificação quebrada do asset.

    No asset, 'FORMAÇÃO' pode vir como 'FORMA��O' ou 'FORMAÇ??O'. Removendo
    tudo o que não for A–Z, 0–9, espaço ou vírgula, as três formas viram
    'FORMAO', e o rótulo é reconhecido do mesmo jeito.
    """
    s = unicodedata.normalize("NFC", str(rotulo)).upper().strip()
    return re.sub(r"[^A-Z0-9 ,]", "", s)


_REF_ESQ = {esqueleto(k): v for k, v in REF_ROTULO_PARA_L3.items()}
_SEM_CLASSE_ESQ = {esqueleto(k) for k in REF_ROTULOS_SEM_CLASSE}
assert len(_REF_ESQ) == len({esqueleto(k) for k in REF_ROTULO_PARA_L3}), "esqueletos ambíguos"


def rotulo_ref_para_l3(rotulo) -> int | None:
    """Converte o rótulo da referência em código nível 3 (None = desconhecido)."""
    if rotulo is None or (isinstance(rotulo, float) and rotulo != rotulo):
        return NA
    e = esqueleto(rotulo)
    if e in _REF_ESQ:
        return _REF_ESQ[e]
    if e in _SEM_CLASSE_ESQ:
        return NA
    return None


# -----------------------------------------------------------------------------
# Mapa: código da coleção -> nível 3 (Tabela 1 do artigo)
# -----------------------------------------------------------------------------
# Subclasses agrícolas da legenda são agregadas ao nível 3 do artigo.
MAPA_PARA_L3 = {
    39: 19, 40: 19, 41: 19, 62: 19,   # soja, arroz, outras temporárias, algodão -> lavoura temporária
    46: 36, 47: 36, 35: 36, 48: 36,   # café, citrus, dendê, outras perenes -> lavoura perene
}

# -----------------------------------------------------------------------------
# Hierarquia: nível 3 -> nível 2 -> nível 1
# -----------------------------------------------------------------------------
L3_PARA_L2 = {19: 18, 20: 18, 36: 18}  # demais: mesmo código

# Classes do mapa sem correspondente na referência (21, 49 e as novas da C11:
# 7, 77, 84, 75, 91) ficam como classes próprias nos níveis 2 e 3, como no
# Artigo 3, e entram no grupo do nível 1 pela tabela oficial de códigos da C11
# (MapBiomas, 13/08/2026; Workspace/chave_interpretacao/revisao/MapBiomas_Codigos_Colecao11.pdf).
L2_PARA_L1 = {
    # Forest
    3: 1, 4: 1, 5: 1, 6: 1, 49: 1, 7: 1,
    # Non Forest Natural Formation (Herbaceous or Shrubby Vegetation na C11)
    11: 10, 12: 10, 32: 10, 29: 10, 50: 10, 13: 10, 77: 10, 84: 10,
    # Farming
    15: 14, 18: 14, 9: 14, 21: 14,
    # Non Vegetated Area
    23: 22, 24: 22, 30: 22, 25: 22, 75: 22, 91: 22,
    # Water
    33: 26, 31: 26,
    # Not observed
    NA: NA,
}

NIVEIS = (1, 2, 3)

NOMES_CLASSES = {
    1: "Forest", 3: "Forest Formation", 4: "Savanna Formation", 5: "Mangrove",
    6: "Floodable Forest", 49: "Wooded Sandbank Veg",
    10: "Non Forest Natural Formation", 11: "Wetland", 12: "Grassland",
    13: "Other Non Forest Formation", 32: "Hypersaline Tidal Flat", 29: "Rocky Outcrop",
    50: "Herbaceous Sandbank Veg",
    14: "Farming", 15: "Pasture", 18: "Agriculture", 19: "Temporary Crop", 20: "Sugar Cane",
    36: "Perennial Crop", 9: "Forest Plantation", 21: "Mosaic of Uses",
    22: "Non Vegetated Area", 23: "Beach", 24: "Urban Area", 30: "Mining",
    25: "Other Non Vegetated Areas",
    26: "Water", 33: "River, Lake and Ocean", 31: "Aquaculture",
    7: "Flooded Savanna", 77: "Herbaceous and Shrub Formation", 84: "Salt Marsh",
    75: "Photovoltaic Power Plant", 91: "Wind Farm",
    NA: "Not observed",
}
