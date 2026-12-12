# Artigo 3 — scripts do Earth Engine (rodar no VS Code)

Mesmo esquema de `declividade_85k`: cálculo local com `getInfo`, uma supercarta por vez, com checkpoint (se der timeout,
rode de novo e ele continua). Projeto `mapbiomas-brazil`. Supercartas pelo `code[:7]` (o `new_code` do asset está errado em 18).

| Script | Para quê | Saída |
|---|---|---|
| `01_pixels_classe_mapa.py` | Melhoria (2): pixels por supercarta × classe do mapa, por coleção e ano (pós-estratificação pelas classes do mapa) | `output/pixels_classe_mapa_<colecao>.csv` |
| `02_classes_raras.py --etapa contagem` | Melhoria (4): área de cada classe rara por supercarta, na máscara acumulada de cada coleção e no quadro (união das coleções) | `output/raras_contagem.csv` |
| `03_agua_pantanal.py` | Desenho de resposta (3): meses com água por ponto e ano no Pantanal (JRC mensal, 1985–2021), para separar campo alagado e formação campestre na referência | `output/agua_pantanal_pontos.csv` |
| `04_umidade_landsat_pantanal.py` | Desenho de resposta (3): índices de umidade (MNDWI, NDMI) calculados do Landsat C2 por ponto e ano no Pantanal, 1985–2025, independentes do MapBiomas | `output/umidade_landsat_pantanal.csv` |
| `05_amostra_integrada.py --etapa raras/pontos/lagoas` | Amostra integrada: pixels sorteados da amostra de classes raras, π₂ dos 85k pontos e pontos das lagoas (n_L menores números aleatórios na água) | `output/integrada_raras.csv`, `integrada_pontos85k.csv`, `integrada_lagoas.csv` |
| `06_monta_amostra_integrada.py` (local) | Junta 85k + lagoas + classes raras com π = 1 − (1 − π₁)(1 − π₂) e d = 1/π | `texto3/resultados/amostra_integrada.csv` e `_resumo.csv` |
| `02_classes_raras.py --etapa uso` | Melhoria (4): pontos do conjunto fixo reaproveitados por coleção, área fora do quadro e pontos novos | `output/raras_uso.csv`, `output/raras_limiares.json` |

```bash
python 01_pixels_classe_mapa.py --colecoes c11
python 01_pixels_classe_mapa.py
python 02_classes_raras.py --etapa contagem
python 02_classes_raras.py --etapa uso
python 05_amostra_integrada.py --etapa raras
python 05_amostra_integrada.py --etapa pontos
python 05_amostra_integrada.py --etapa lagoas
python 06_monta_amostra_integrada.py
```

Antes de rodar, conferir em `config.py`: o asset da Coleção 11 (versão usada na acurácia oficial) e o código do parque eólico
(incluir em `RARAS` quando confirmado). O 01 precisa de `declividade_85k/output/totais_estratos_nasadem.csv`.
