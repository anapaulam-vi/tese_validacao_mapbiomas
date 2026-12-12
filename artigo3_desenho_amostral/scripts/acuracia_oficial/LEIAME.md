# Scripts das estimativas oficiais de acurácia (copiados em 26/11/2026)

Cópias (sem alteração) dos scripts R da autora usados nas estimativas oficiais. O prefixo indica a coleção (c31 \= 3.1 … c110 \= 11); o resto do nome é o original.

| Arquivo | Coleção | Origem no Drive | Saída principal |
| :---- | :---- | :---- | :---- |
| `c110_final_col11 com regras.R` | 11 (oficial, com regras) | `2.ACURACIA_2026/final_col11/` | `acc_c11_85k_col5_v3_info.csv` (= `dados_originais/acuracia_oficial_c11/`); exclui os pontos de treinamento (`AMOSTRAS`) |
| `c100_c101_algoritmo_alternativo_baumann_v4_col10_1.R` | 10 e 10.1 (oficiais, base v3; confirmado pela autora em 26/11/2026). O script da 10.1 na base col5 v4 (`ACC_c101_col5_v4_no_EDGE_github/`) não é o oficial e não foi copiado | `ACC_c10_v3_no_EDGE_github/` | `tabela_mapbiomas_metrics_col100_*.xlsx`, `acc_c101_info.csv` |
| `variantes/c100_..._col10.R` e `variantes/c100_..._col10_semregras.R` | 10, versões NÃO oficiais (anterior e sem regras) | `ACC_c10_v3_no_EDGE_github/` | — |
| `c90_…`, `c80_…`, `c71_…`, `c60_…`, `c50_…`, `c41_…`, `c40_…`, `c31_…` | 9 a 3.1 (da C7 só a 7.1, por decisão da autora) | `ACC_c<col>_v3_no_EDGE_github/` | `tabela_mapbiomas_metrics_col<col>_*.xlsx` |

Observações:

- c40, c41, c50 e c31 têm o nome original `..._col31.R`, mas cada um foi ajustado para a sua coleção (a saída xlsx confirma: col40, col41, col50, col31). O `setwd` do c41 aponta para a pasta da C5 (detalhe do original, não corrigido).  
- Os scripts usam `points_strata.csv` e `strata.csv` de `Meu Drive/dados_mapbiomas_2024/dados_mapbiomas_2024/` e os CSVs exportados do GEE em cada pasta `ACC_*`.