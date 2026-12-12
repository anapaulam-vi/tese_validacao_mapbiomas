# Artigo 2: desenho de resposta (quatro cenários de informação)

2.000 pontos nos seis biomas, interpretados por cinco intérpretes (I1 a I5) nos cenários Landsat, Sentinel-2, imagens de
altíssima resolução (VHR, Geo-Wiki) e integração multifonte, com auditoria coletiva das divergências. Rode os scripts a
partir desta pasta.

## Dados

| Arquivo | Conteúdo |
|---|---|
| `Region_Brazil_IIASA_auditado_biomes.csv` | Base ponto a ponto: classe de cada cenário, intérprete (código), referência consensual (`true class`), padrão de concordância, causa da divergência (`reason`) e bioma |
| `pontos_brasil_2000.csv`, `worldcover_pontos_brasil_2000.csv` | Coordenadas e estrato ESA WorldCover 2021 dos pontos |
| `WorldCover_pixels_por_bioma_estimado.csv` | Pixels do WorldCover por bioma (pesos) |
| `results/` | Tabelas de resultados (proporções, acurácias ponderadas, concordância, causas, acerto por intérprete) |
| `glmm/tabelas/` | Base longa do modelo misto (`00_base_longa_analise_principal.csv`), comparação de modelos (AIC, BIC, LRT) e coeficientes |
| `figuras/rev298/` | Probabilidades previstas pelo modelo misto (emmeans) usadas na Figura 3.10 |

## Figuras e tabelas da tese

| Tese | Script | Entrada |
|---|---|---|
| Figura 3.1 (etapas do estudo) | `scripts/figuras/fluxograma_artigo2.py` | — |
| Figura 3.2 (pontos por bioma e estrato) | `scripts/figuras/fig3_2_mapa_pontos_rev298.py` | `worldcover_pontos_brasil_2000.csv`; limites dos biomas do IBGE 1:250.000 em `dados_externos/` (não incluídos) |
| Figura 3.3 (ponto no Geo-Wiki) | captura de tela, sem script | — |
| Figura 3.4 (exemplos das causas) | `scripts/figuras/figura_causas_exemplos.py` | recortes de imagens da auditoria (não incluídos) |
| Figuras 3.5 a 3.9 | `scripts/figuras/figuras_artigo2_rev245.py` (a Figura 3.5 é o painel de concordância por bioma; a Figura 3.7 final, com pontos e intervalos de confiança de 95%, vem de `scripts/figuras/artigo2_fig3_7_rev318.py`) | `results/20_estimativas_ponderadas.csv`, `22_padroes_concordancia_ponderado.csv`, `10_reason_decomposition_by_source_rowlevel.csv`, `13_interpreter_accuracy_by_class.csv` |
| Figura 3.10 (modelo misto) | `scripts/glmm/glmm_emmeans_fig_rev298.R` e depois `scripts/figuras/artigo2_fig_glmm_rev312.py` | `glmm/tabelas/00_base_longa_analise_principal.csv` |
| Tabela 3.1 (interpretações por intérprete e cenário) | contagem em `Region_Brazil_IIASA_auditado_biomes.csv` | — |

## Scripts de análise

- `scripts/analise/`: concordância (`agreement.py`), matrizes (`confusion.py`), causas das divergências (`reason_cat.py`,
  `decompose_*.py`), acerto por intérprete (`interpreter_*.py`), tabelas finais (`export_final_tables.py`) e extração do
  WorldCover no Google Earth Engine (`extrair_worldcover_pontos.js`).
- `scripts/glmm/`: modelos adicionais e testes a partir dos modelos ajustados (`glmm_novas.R`, `glmm_extra.R`,
  `glmm_notsure_pairs.R`). Os objetos `.rds` dos modelos não foram incluídos, porque guardam a base com os nomes dos
  intérpretes; refaça o ajuste com a base longa anônima.
