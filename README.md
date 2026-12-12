# Validação do MapBiomas Brasil: análise temporal, desenho de resposta e desenho amostral

Scripts e dados das versões finais da tese de doutorado de Ana Paula Matos e Silva (Programa de Pós-Graduação em
Ciências Ambientais, CIAMB/UFG; LAPIG/UFG), organizada em três artigos:

| Pasta | Artigo | Conteúdo |
|---|---|---|
| [`artigo1_alternacao/`](artigo1_alternacao/) | Artigo 1: Alternação como componente de erro de séries temporais | Código replicável em Python do artigo publicado (Matos et al., 2025a), pontos da Coleção 9 e tabelas de resultados |
| [`artigo2_desenho_resposta/`](artigo2_desenho_resposta/) | Artigo 2: interpretação visual sob quatro cenários de informação | 2.000 pontos interpretados por cinco intérpretes (I1 a I5), auditoria das divergências, modelo linear generalizado misto e figuras |
| [`artigo3_desenho_amostral/`](artigo3_desenho_amostral/) | Artigo 3: melhorias no desenho amostral, no desenho de resposta e na estimação da acurácia do MapBiomas | Rótulos de referência por ponto, ano e intérprete (Coleção 11), cálculo do procedimento atual e do novo cálculo para as Coleções 3.1 a 11, decomposição da incerteza, área e Alternação |
| [`painel/`](painel/) | Painel interativo do Artigo 3 | Acurácia, erros por classe, incerteza, área e Alternação por coleção, nível, bioma e opção de borda |

Cada pasta tem um `LEIAME.md` (ou `README.md`) com a relação entre os arquivos e as figuras e tabelas da tese.

## Como usar

1. Instale Python 3.11+ (`pandas`, `numpy`, `matplotlib`, `geopandas`, `scipy`) e R 4.3+ (`lme4`, `emmeans`, `data.table`, `survey`).
2. Descompacte os arquivos grandes: `python descompacta.py` (cria os `.csv` ao lado dos `.csv.gz`).
3. Rode os scripts **a partir da pasta do artigo** (por exemplo, `cd artigo3_desenho_amostral` e `python scripts/calculo/calculadora.py`):
   os caminhos nos scripts são relativos a essa pasta.

O painel é uma página estática: abra `painel/index.html` por um servidor local (`python -m http.server` dentro de `painel/`)
ou publique a pasta no GitHub Pages.

## Intérpretes anônimos

Os nomes e e-mails dos intérpretes foram substituídos por códigos: I1 a I5 no Artigo 2 (os mesmos do texto) e INT001 a INT999
no Artigo 3, atribuídos por sorteio. A correspondência entre nomes e códigos não faz parte do repositório. Os valores
"DESCONHECIDO" e "CLASSIFICAÇÃO AUTOMÁTICA" (réplica da classe da coleção anterior) foram mantidos.

## Dados de terceiros

- Pontos de referência e estimativas oficiais de acurácia: Projeto MapBiomas (https://brasil.mapbiomas.org).
- Limites dos biomas (IBGE, 1:250.000) e ESA WorldCover 2021 não estão incluídos; os scripts indicam onde colocá-los (`dados_externos/`).

## Licença

Código: MIT. Dados e resultados: CC BY 4.0, com citação da tese e dos artigos. Veja [`LICENSE`](LICENSE).
