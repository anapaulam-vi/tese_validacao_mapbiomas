# Alternação — código replicável do Artigo 1

Matos, A. P.; Hunter, M.; Pontius Jr., R. G.; Baumann, L. R.; Parente, L. L.; Ferreira Jr., L. G. (2025).
*Accounting for alternation in temporal quality analysis in MapBiomas Brazil.*
International Journal of Digital Earth, 18(1), 2528604. https://doi.org/10.1080/17538947.2025.2528604

Esta pasta reimplementa em Python o método do artigo (seção 2.3, passo a passo 2.4, Fig. 3, 4, 6, 7, 8 e 9).
Ela substitui o script exploratório em R (`legado/alternation_col7_2023.R`), que **não é a versão do
artigo** (veja a seção "Script antigo").

## Como rodar

Instale `requirements.txt` (`earthengine-api`, `pandas`, `numpy`).

```bash
python tests/test_alternation.py                 # testes com os exemplos das figuras
python 01_extrair_pontos.py --colecao c9         # GEE -> dados/pontos_c9.csv.gz (local, getInfo em lotes)
python 02_calcular.py --colecao c9               # métricas -> resultados/c9/ (anos 27 desconsiderados)
python 02_calcular.py --colecao c9 --na classe   # 27 como classe, como no artigo -> resultados/c9_na_classe/
python 03_validar_artigo.py --colecao c9         # compara c9_na_classe com os números publicados
bash rodar_colecoes.sh c101 c10 c9 c8 ...        # extrai + calcula várias coleções em sequência
python 02_calcular.py --colecao c11 --ano-final 2017   # período comum -> resultados/c11_ate2017/
python 04_resumo_colecoes.py                     # tabela de todas as coleções (csv + xlsx)
```

Para outra coleção, troque `--colecao` (c31, c4, c41, c5, c6, c7, c71, c8, c9, c10, c101).
O período fica em `config.py` (`ANO_INICIAL`, `ANO_FINAL`; artigo: 1985–2022).
Para testar rápido: `01_extrair_pontos.py --teste 200` e depois `02_calcular.py --teste`.

## Arquivos

| Arquivo | O que faz |
|---|---|
| `config.py` | Anos, assets, rótulos da referência → código, legenda nos níveis 1–3 (Tabela 1), classe NA = 27 |
| `alternation.py` | Funções do método (sem leitura de arquivo): transições, alternação, quantidade/alocação, componentes anuais (Fig. 3) e por classe (Fig. 4), transições de→para (Fig. 9) |
| `01_extrair_pontos.py` | Rótulo da referência e classe do mapa por ponto e ano (85.152 pontos) |
| `02_calcular.py` | Gera as tabelas de cada figura nos níveis 1, 2 e 3 |
| `04_resumo_colecoes.py` | Junta todas as coleções (série completa e 1985–2017) em `resultados/resumo_colecoes.csv/.xlsx` |
| `rodar_colecoes.sh` | Roda 01 + 02 para uma lista de coleções (a c9 vai até 2023 em `pontos_c9_2023`) |
| `03_validar_artigo.py` | Compara com as Tabelas S1–S4 e a Fig. 8 (`resultados/<colecao>/validacao_*.csv`) |
| `referencia_artigo/` | Material suplementar (docx) e tabelas S1–S4 extraídas |
| `tests/test_alternation.py` | Exemplo da Fig. 6 (Alternation ref = 3, mapa = 2), identidade A.13, casos com NA, matrizes S3/S4 |
| `legado/alternation_col7_2023.R` | Cópia do script antigo, só para registro |

## Definições usadas (Apêndice A do material suplementar)

O suplementar está em `referencia_artigo/tjde_a_2528604_sm9621.docx`; as tabelas S1–S4 foram extraídas para
`referencia_artigo/tabela_S*_bruta.csv`.

Para cada ponto *s* (peso *W_s*) e cada série (referência X ou mapa Y), no nível de legenda escolhido:

- **Transição**: classe do ano *t*−1 ≠ classe do ano *t*.
- **Componentes anuais** (eq. A.1–A.6, Fig. 3): Correct Stable, Wrong Stable, Correct Hit, Wrong Hit,
  False Alarm, Miss, mais No Data (par de anos com 27). Percentual sobre a área total (como na Tabela S1,
  que soma 100% com o No Data).
- **Not Alternation** (eq. A.9) = 1 se Y₁₉₈₅ ≠ Y₂₀₂₂. Apesar do nome, é a mudança entre o primeiro e o último
  ano (o "gain | loss" da Fig. 6).
- **Quantity** (eq. A.10) = Σₖ max(0, Gₖ − Lₖ), com ganhos e perdas entre o primeiro e o último ano.
  **Allocation** (eq. A.11) = Not Alternation − Quantity. Calculadas sobre a matriz 1985×2022 sem o 27.
- **Alternation** (eq. A.12) = Σ transições − Not Alternation. Logo (eq. A.13):
  Σ transições = Quantity + Allocation + Alternation.
- **Por transição** (Tabela S4, Fig. 9): "Est Alternation" = área da transição *i→j* somada nos pares anuais
  (REF1) − área de *i→j* entre 1985 e 2022 (REF0). Pode dar negativo numa transição isolada.
- **Matrizes** (Tabela S3): REF0/MAP0 = 1985×2022; REF1/MAP1 = soma de todos os pares anuais (com diagonal),
  com o 27 como classe.
- **Por classe** (Fig. 4): presença estável, perda, ganho e ausência estável de cada classe.
- **Área**: cada ponto vale `PESO_AMOS × 0,09 ha`. Pela Tabela S3, o total deve dar **850,65 Mha**.

**Anos sem dado (27, "Not observed")** — regra padrão (`TRATAMENTO_NA = "preencher"` em `config.py`):
o ano é desconsiderado e a série compara a classe de antes com a de depois (F→27→P conta uma transição F→P;
F→27→F não conta nenhuma). No início ou no fim da série, usa a primeira ou a última classe observada.
Pontos sem nenhum ano observado ficam fora. O mesmo vale para pixel do mapa sem dado.
No asset `..._edited_v3` ainda há 7.834 ponto-anos "NÃO OBSERVADO" em 1985–2022 (4.258 só em 1985;
contagem de 11/11/2026).

Com `--na classe`, o 27 é mantido como classe, como no artigo, e aparecem os **componentes NA** (o Apêndice A
não os define; usados na Fig. 8):
- NA Allocation = área com Not Alternation em que o primeiro ou o último ano é 27.
- NA Alternation = alternação total − alternação válida, onde alternação válida =
  max(transições sem 27 − Not Alternation sem 27, 0) por ponto.

## Validação (`03_validar_artigo.py`)

Alvos, do mais exato ao menos exato: **S3** (célula a célula, ha), **S4** (por transição, ha), **S1** e
**S2** (%), e por último a **Fig. 8** (Mha arredondado).

O próprio artigo tem inconsistências entre texto, figura e suplementar:
- Correct Stable L1: 86,77% no texto × 88,10% na S1; Wrong Stable L1: 10,76% × 9,77%; False Alarm L3: 2,18% × 2,16%.
  Os valores do texto do nível 1 nem somam 100%.
- Fig. 8 × S3 (nível 1, Mha):

  | | Fig. 8 | pela S3 |
  |---|---|---|
  | Mapa: Quantity / Allocation / Alternation | 105 / 68 / 245 | 104,9 / 57,3 / 256,4 |
  | Mapa: soma (= Σ transições) | 418 | 418,6 |
  | Ref: Q + A + NA Alloc | 182 | 182,9 |
  | Ref: Alternation + NA Alternation | 63 + 22 = 85 | 71,6 + 19,0 = 90,6 |

  No nível 1, a Alternation da Fig. 8 é menor que a da S3 por cerca de um ano de mudança (11 Mha no mapa,
  6 Mha na referência). Isso é compatível com o bug do R antigo (último par de anos omitido), com a Allocation
  calculada como resíduo. Para testar, o `02_calcular.py` grava `ALTERNATION_TOTAL_SEM_ULTIMO_PAR`. No nível 3,
  porém, a diferença entre a S4 e a Fig. 8 é maior (mapa: 551,6 × 517 Mha), então a hipótese não explica tudo.

## Decisões a confirmar

1. **Divisão Alternation × NA Alternation** (só com `--na classe`): não está no Apêndice A; conferir a regra acima.
2. **Rótulos sem classe** (`ERRO`, `DESMATAMENTO`, `REGENERAÇÃO`, `NÃO CONSOLIDADO`, vazio) viram 27.
3. **Vegetação urbana** → 25 (Other Non Vegetated), como no script oficial de acurácia. Na compatibilização de
   legenda do Artigo 3 (rev144) ela foi para 24 (Urban); escolher uma regra e trocar em `config.py`.
4. **Pontos de borda**: todos os 85.152 entram (o artigo cita 85.152). O script antigo (pasta `..._no_EDGE`)
   tirava os de borda.
5. **Pixel do mapa sem dado** recebe a mesma regra do 27 da referência.
6. **Qual fonte reproduzir** se S3/S1 e Fig. 8 continuarem diferentes com os dados completos.

## Script antigo (`legado/alternation_col7_2023.R`)

Encontrado em `Downloads` e em `G:\Meu Drive\ACC_COL7_Beta_v17_v9_2_no_EDGE` (cópias idênticas, jul/2023).

- É da **Coleção 7, 1985–2018, 85.116 pontos** (2.893.944 linhas = 85.116 × 34 anos). O artigo usa a
  Coleção 9, 1985–2022 e 85.152 pontos.
- Linhas e colunas fixas no código (`i = 1:2808828`, `j = 85117:2893944`, colunas 13, 14, 20–24, 30). Depende
  de a tabela estar empilhada por ano em ordem exata.
- Não roda do início ao fim: usa `dataset`, `dataset_alternation` e `dataset_alternation2`, que são criados
  em outra sessão, e lê `transi1[, 13]` e `transi1[, 14]`, que não existem (`transi1` tem 12 colunas).
- A soma das transições usa `j = seq(1, 2723712, 85116)`: são 32 pares de anos, mas existem 33. O último par
  (2017→2018) fica de fora.
- Bloco `if … if … if … if … else`: o `else` só vale para o último `if`, então o caso geral sobrescreve os
  dois primeiros casos especiais. No 4º `if`, `NA_ALTER` subtrai `transi2[i,1]` (coluna da alternação válida)
  em vez da coluna NA.
- Só calcula a alternação do nível 1 da referência (`transi2` preenche só as colunas 1 e 7).
- Expressões como `a != b & a == 27 | b == 27` são lidas pelo R como `(a != b & a == 27) | b == 27`.
  O resultado final acaba certo por causa da linha seguinte, mas por acaso.
- Os 27 são tratados como NA só no nível 3 (`transi1` colunas 5–6), e não nos níveis 1 e 2.

## Situação (11/11/2026)

- Testes unitários: 10/10 passam. Extração completa da C9 feita (`dados/pontos_c9.csv.gz`, 85.152 pontos × 38 anos).
- **Mapa reproduz o artigo exatamente**: matrizes MAP0/MAP1 da S3 iguais célula a célula (só 0,39 Mha de pixel
  sem dado); área total 850,65 Mha; Quantity L1 = 104,9. Os pesos, a legenda e a extração estão certos.
- **Fig. 8 do mapa = alternação sem o último par de anos**: 245,0 Mha (L1) e 518,8 (L3) contra 245 e 517 na
  figura. A Allocation da figura (68 e 126) é o resíduo que absorveu esse par. Pelo método do Apêndice A, o
  correto é Allocation 57,3 / Alternation 255,8 (L1) e 105,8 / 536,9 (L3).
- **Referência não reproduz**: REF0 difere até 14 Mha numa célula; mudança 1985–2022 de 173,9 Mha (artigo:
  182,9); Wrong Hit L1 0,01% (S1: 0,27%). O asset `..._edited_v3` foi reeditado depois do artigo, que usou a
  base de referência v2.1 (site do MapBiomas). Para reproduzir a referência é preciso essa versão.
- Resultados: `resultados/c9/` (regra de antes/depois para o 27; 37 pontos nunca observados ficam fora) e
  `resultados/c9_na_classe/` (27 como classe, com `validacao_*.csv`).

### Todas as coleções (12/11/2026)

- Coleções 3.1 a 11 extraídas (C11 = asset público `mapbiomas_brazil_collection11_coverage_v3`; v1 e v2
  sem acesso). Cada uma até o último ano que tem (máximo 2024; c9 até 2023) e também em 1985–2017.
- Códigos novos da C11 pela tabela oficial (13/08/2026): 7 → Floresta; 77 e 84 → Vegetação herbácea e
  arbustiva; 75 e 91 → Área não vegetada (no nível 1); nos níveis 2 e 3 ficam como classes próprias.
- Alternação do mapa ÷ referência, 1985–2017, nível 1: C3.1 18,8; C4 25,9; C4.1 8,1; C5 10,5; C6 8,5;
  C7 6,1; C7.1 5,8; C8 5,9; C9 5,3; C10 3,7; C10.1 3,9; C11 4,6.

