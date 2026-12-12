"""Configuração comum dos scripts do Artigo 3 (GEE, cálculo local com getInfo e checkpoint)."""
from pathlib import Path

EE_PROJECT = "mapbiomas-brazil"
HIGHVOLUME = "https://earthengine-highvolume.googleapis.com"
WORKERS = 4

# Grade nativa da Coleção 11: todas as coleções e o limite estão alinhados a ela (deslocamentos inteiros de pixel),
# então os reduceRegion usam essa grade sem reamostrar e o ee.Image.random(SEMENTE) fica fixo pixel a pixel.
CRS = "EPSG:4326"
CRS_TRANSFORM = [0.00026949458523585647, 0, -74.02073025380652, 0, -0.00026949458523585647, 5.405791885246045]

# Supercartas: use o campo 'code'[:7] (o 'new_code' do asset está errado em 18 supercartas)
SUPERCARTAS = "projects/ee-anapaulam/assets/acuracia/super_cartas"
# Limite atual do Brasil (biomas IBGE 2025 usado na Coleção 11): pixels com valor > 0
LIMITE = "projects/mapbiomas-workspace/AUXILIAR/bioma25_uf24_30m"
# Totais por supercarta em pixels de 900 m2 (saída de declividade_85k/totais_estratos_nasadem.py)
TOTAIS_NASADEM = Path(__file__).resolve().parents[1] / "declividade_85k" / "output" / "totais_estratos_nasadem.csv"

B = "projects/mapbiomas-public/assets/brazil/lulc/"
COLECOES = {  # CONFERIR o asset da Coleção 11 (versão usada na acurácia oficial)
    "c31": B + "collection3_1/mapbiomas_collection31_integration_v1",
    "c4": B + "collection4/mapbiomas_collection40_integration_v1",
    "c41": B + "collection4_1/mapbiomas_collection41_integration_v1",
    "c5": B + "collection5/mapbiomas_collection50_integration_v1",
    "c6": B + "collection6/mapbiomas_collection60_integration_v1",
    "c7": B + "collection7/mapbiomas_collection70_integration_v2",
    "c71": B + "collection7_1/mapbiomas_collection71_integration_v1",
    "c8": B + "collection8/mapbiomas_collection80_integration_v1",
    "c9": B + "collection9/mapbiomas_collection90_integration_v1",
    "c10": B + "collection10/mapbiomas_brazil_collection10_integration_v2",
    "c101": B + "collection10_1/mapbiomas_brazil_collection10_1_coverage_v1",
    "c11": B + "collection11/mapbiomas_brazil_collection11_coverage_v3",
}

# Classes raras (código do mapa). Classes novas entram aqui a qualquer momento.
RARAS = {"mangue": 5, "apicum": 32, "praia_duna": 23, "aquicultura": 31, "mineracao": 30,
         "afloramento": 29, "urbano": 24, "fotovoltaica": 75, "eolico": 91}   # 91 = Parque Eólico (tabela oficial C11, 13/08/2026)
QUADRO = ["c41", "c5", "c6", "c7", "c71", "c8", "c9", "c10"]     # coleções que formam o quadro; a c11 faz o papel de coleção nova
N_POR_CLASSE, MINIMO_SUPERCARTA, SEMENTE = 450, 2, 2019

OUT = Path(__file__).resolve().parent / "output"
