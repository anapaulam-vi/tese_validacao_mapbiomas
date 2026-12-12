# Artigo 3: desenho amostral, desenho de resposta e estimação da acurácia do MapBiomas

Mesmos 85.152 pontos de referência, avaliados para as Coleções 3.1 a 11 com o procedimento atual (reprodução do cálculo
oficial) e com o novo cálculo (pesos reajustados e pós-estratificados pela classe do mapa de cada coleção e ano, sem
ponderação pelos votos, com a incerteza dos intérpretes). Rode os scripts a partir desta pasta, depois de
`python ../descompacta.py`.

## Dados

| Pasta ou arquivo | Conteúdo |
|---|---|
| `dados_originais/mapbiomas_85k_col5_points_w_edge_and_edited_v3.csv` | Base de pontos (supercarta, declividade, peso amostral, biomas, pontos de treinamento) |
| `dados_originais/acuracia_oficial_c11/` | Estimativas oficiais da Coleção 11 (Tabela 4.4) |
| `dados_originais/declividade_nasadem/` | Declividade NASADEM nos pontos e totais dos estratos (Tabela 4.5) |
| `dados_originais/super_cartas.geojson`, `estratificacao_*.ods` | Supercartas e planilha do desenho original |
| `modelagem/dados_originais/colecoes_c11/tabela_<ano>.csv` | Rótulos por ponto e ano, 1985–2024: nove posições de intérprete (`user_k`, `class_<ano>_k`, `border_<ano>_k`; 1–3 = primeira coleção de pontos, 4–6 = segunda, 7–9 = terceira), classe final (`CLASS_<ano>`), borda e votos. Intérpretes como INT### |
| `modelagem/dados_originais/` (demais) | Totais dos estratos, contagens de pixels por supercarta, ano e classe, tabelas do desenho original |
| `modelagem/metodos_incerteza_final{,_L2}/analise_amostragem_interpretes/` | Decomposição da variância por intérprete (Níveis 1 e 2), concentração e perfis (anônimos) |
| `resultados/` | Saídas finais: estimativas por coleção, ano, nível e bioma, margens de erro, área, Alternação, tabelas das figuras |
| `resultados/mapa_pontos/` | Classe do mapa de cada coleção nos pontos (extraída no Google Earth Engine) |

## Ordem do cálculo (`scripts/calculo/`)

1. `monta_votos_colecoes.py` e `monta_votos_todas.py`: tabelas de votos a partir de `colecoes_c11/`.
2. `roda_rev303.sh`: cadeia completa com as regras de harmonização da estimativa oficial (inclusive as duas do Pantanal):
   `calculadora.py` (procedimento atual e novo cálculo), `calculadora3` a `calculadora6` (efeito de cada melhoria, com e sem borda),
   `calculadora7*.py` (margem de erro: `_direto` com os intérpretes, `_todas` e `_anos` com todas as interpretações),
   `calculadora8*` (por classe), `calculadora9_painel.py` e `calculadora10_area.py` (área).
3. Margem de erro da diferença e sensibilidade da margem (rodar depois do passo 2):
   `calculadora11_diferenca_pareada.py` (diferença entre cada melhoria e a reprodução do procedimento atual, Coleção 11,
   com o ponto como conglomerado nos estratos do sorteio original; saída `resultados/diferenca_pareada_c11.csv`),
   `calculadora11b_pareada_colecoes.py` (diferença entre coleções no novo cálculo, 1985–2017;
   `resultados/diferenca_pareada_colecoes.csv`) e `calculadora7_consenso.py` (margem com a classe final refeita por
   maioria ponderada em cada réplica; sufixo `_consenso`, comparar com `_direto`).
4. `exporta_painel.py`, `exporta_area.py`, `exporta_variancia.py`, `exporta_alternacao.py` (`BORDA=1` para a versão com borda): dados do painel.

A decomposição da incerteza entre amostragem e intérpretes (Figuras 4.9 e 4.10) vem de `scripts/modelagem/`
(`Preparacao_bases_C11_v4.R`, `V8_completo_2024_c11_v4*.R`, `rodar_metodos_final*.sh`, `acuracia_incerteza_direta.R`).
As estimativas oficiais das Coleções 3.1 a 11 vêm de `scripts/acuracia_oficial/`.

## Figuras e tabelas da tese

| Tese | Script |
|---|---|
| Figura 4.1 (fluxograma) | `scripts/figuras/fluxograma_autora_melhorias.py` (desenho da autora com as melhorias) |
| Figura 4.2 (desenho amostral) | `scripts/figuras/fig42_traducao.py` (tradução da figura original do MapBiomas) |
| Figura 4.3 (sorteio das classes raras) | `scripts/figuras/fig4_3_sorteio_raras_rev274.py` |
| Figura 4.4 (bootstrap cruzado) | `scripts/figuras/figs_grade_acuracia_rev205.py` |
| Figura 4.5 (alterações nos pontos) | `scripts/figuras/figuras_artigo3_rev261.py` |
| Figura 4.6 (pontos para revisão, Nível 2) | `scripts/figuras/fig4_6_r1_mapa_dispersao_rev291.py` |
| Figura 4.7 (efeito de cada melhoria, com a margem de erro da diferença) | `scripts/figuras/fig_efeitos_melhorias_rev319.py` (a versão anterior, `_rev307`, usava a margem de uma estimativa) |
| Figura 4.8 (coleções, 1985–2017) | `scripts/figuras/fig4_8_colecoes_rev307.py` |
| Figura 4.9 (proporção de acerto e componentes) | `scripts/figuras/figuras_artigo3_rev261.py` |
| Figura 4.10 (concentração e perfis dos intérpretes) | `scripts/figuras/fig4_10_concentracao_perfis_rev311.py` |
| Figura 4.11 (Alternação) | `scripts/figuras/fig4_11_alternacao_rev279.py` |
| Tabela 4.1 (classes por coleção) | `resultados/pixels_classe_mapa_<coleção>.csv` |
| Tabela 4.4 (estimativa oficial da Coleção 11) | `dados_originais/acuracia_oficial_c11/acc_c11_85k_col5_v3_info.csv` |
| Tabela 4.5 (pixels por declividade) | `dados_originais/declividade_nasadem/totais_estratos_nasadem.csv` |
