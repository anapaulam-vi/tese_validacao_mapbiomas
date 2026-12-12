

# ============================================================
# DIAGNÓSTICO DA PARTICIPAÇÃO DOS INTÉRPRETES
# MAPBIOMAS: 1985-2024
# ============================================================

# ------------------------------------------------------------
# 1. PACOTES
# ------------------------------------------------------------

library(data.table)
library(tidyverse)

# ------------------------------------------------------------
# 2. DIRETÓRIO
# ------------------------------------------------------------

setwd(
  "./modelagem/dados_originais/colecoes_c11"  # tabelas por ponto e ano (no original, pasta "harmonizado")
)

# Diretório de saída
saida <- "diagnostico_interpretes"

dir.create(
  saida,
  showWarnings = FALSE
)

# Anos disponíveis
anos <- 1985:2024

# Variáveis obrigatórias
variaveis <- c(
  "TARGETID",
  "user_1",
  "user_2",
  "user_3"
)

# ------------------------------------------------------------
# 3. FUNÇÃO DE LEITURA E DIAGNÓSTICO POR ANO
# ------------------------------------------------------------

processar_ano <- function(ano) {
  
  arquivo <- paste0(
    "tabela_",
    ano,
    ".csv"
  )
  
  message(
    "\nProcessando ano: ",
    ano
  )
  
  # ----------------------------------------------------------
  # 3.1. VERIFICAR ARQUIVO
  # ----------------------------------------------------------
  
  if (!file.exists(arquivo)) {
    stop(
      "Arquivo não encontrado: ",
      arquivo
    )
  }
  
  # Ler cabeçalho
  cabecalho <- names(
    fread(
      arquivo,
      nrows = 0,
      showProgress = FALSE
    )
  )
  
  # Verificar variáveis obrigatórias
  faltantes <- setdiff(
    variaveis,
    cabecalho
  )
  
  if (length(faltantes) > 0) {
    stop(
      "Variáveis ausentes em ",
      arquivo,
      ": ",
      paste(faltantes, collapse = ", ")
    )
  }
  
  # Incluir id, caso esteja disponível
  colunas_leitura <- intersect(
    c("id", variaveis),
    cabecalho
  )
  
  # ----------------------------------------------------------
  # 3.2. LER SOMENTE AS VARIÁVEIS NECESSÁRIAS
  # ----------------------------------------------------------
  
  dados <- fread(
    arquivo,
    select = colunas_leitura,
    colClasses = "character",
    showProgress = FALSE
  ) |>
    as_tibble()
  
  # Criar id caso não exista
  if (!"id" %in% names(dados)) {
    dados$id <- NA_character_
  }
  
  # Identificador da linha original
  dados <- dados |>
    mutate(
      registro_arquivo = row_number()
    )
  
  # Limpar identificadores
  dados <- dados |>
    mutate(
      across(
        all_of(c("user_1", "user_2", "user_3")),
        ~ na_if(trimws(.x), "")
      ),
      TARGETID = trimws(TARGETID),
      id = trimws(id),
      ano = ano
    )
  
  # ----------------------------------------------------------
  # 3.3. TRANSFORMAR AVALIAÇÕES PARA FORMATO LONGO
  # ----------------------------------------------------------
  
  avaliacoes <- dados |>
    pivot_longer(
      cols = all_of(c(
        "user_1",
        "user_2",
        "user_3"
      )),
      names_to = "avaliacao",
      values_to = "interprete_uid"
    ) |>
    filter(
      !is.na(TARGETID),
      !is.na(interprete_uid)
    )
  
  # ----------------------------------------------------------
  # 3.4. PARTICIPAÇÃO DOS INTÉRPRETES NO ANO
  # ----------------------------------------------------------
  
  participacao <- avaliacoes |>
    distinct(
      ano,
      TARGETID,
      interprete_uid
    ) |>
    count(
      ano,
      interprete_uid,
      name = "n_pontos"
    )
  
  # ----------------------------------------------------------
  # 3.5. NÚMERO DE INTÉRPRETES POR PONTO
  # ----------------------------------------------------------
  
  interpretes_por_ponto <- avaliacoes |>
    group_by(
      ano,
      TARGETID
    ) |>
    summarise(
      
      id = paste(
        sort(unique(na.omit(id))),
        collapse = " | "
      ),
      
      n_avaliacoes = n(),
      
      n_interpretes = n_distinct(
        interprete_uid
      ),
      
      interpretes_identificados = paste(
        sort(unique(interprete_uid)),
        collapse = " | "
      ),
      
      n_registros = n_distinct(
        registro_arquivo
      ),
      
      .groups = "drop"
      
    )
  
  # ----------------------------------------------------------
  # 3.6. TABELA DOS PONTOS COM MENOS DE 3 INTÉRPRETES
  # ----------------------------------------------------------
  
  pontos_menos_3 <- interpretes_por_ponto |>
    filter(
      n_interpretes < 3
    ) |>
    mutate(
      
      avaliacoes_duplicadas =
        n_avaliacoes > n_interpretes,
      
      situacao = case_when(
        n_interpretes == 1 ~
          "Apenas 1 interprete",
        
        n_interpretes == 2 ~
          "Apenas 2 interpretes",
        
        TRUE ~
          "Verificar"
      )
      
    ) |>
    select(
      ano,
      id,
      TARGETID,
      n_registros,
      n_avaliacoes,
      n_interpretes,
      interpretes_identificados,
      avaliacoes_duplicadas,
      situacao
    ) |>
    arrange(
      ano,
      TARGETID
    )
  
  # ----------------------------------------------------------
  # 3.7. DIAGNÓSTICO DE DUPLICAÇÃO DE INTÉRPRETES
  # ----------------------------------------------------------
  
  diagnostico_pontos <- interpretes_por_ponto |>
    summarise(
      
      n_pontos = n(),
      
      pontos_1_interprete =
        sum(n_interpretes == 1),
      
      pontos_2_interpretes =
        sum(n_interpretes == 2),
      
      pontos_3_interpretes =
        sum(n_interpretes == 3),
      
      pontos_mais_3_interpretes =
        sum(n_interpretes > 3),
      
      pontos_menos_3_interpretes =
        sum(n_interpretes < 3),
      
      pontos_com_3_avaliacoes =
        sum(n_avaliacoes == 3),
      
      pontos_com_avaliacoes_duplicadas =
        sum(n_avaliacoes > n_interpretes)
      
    ) |>
    mutate(
      ano = ano
    )
  
  # ----------------------------------------------------------
  # 3.8. DIAGNÓSTICO GERAL DO ANO
  # ----------------------------------------------------------
  
  diagnostico_ano <- tibble(
    
    ano = ano,
    
    n_registros = nrow(dados),
    
    n_pontos_unicos =
      n_distinct(dados$TARGETID),
    
    n_interpretes =
      n_distinct(avaliacoes$interprete_uid),
    
    n_avaliacoes_registradas =
      nrow(avaliacoes),
    
    n_combinacoes_ponto_interprete =
      nrow(
        distinct(
          avaliacoes,
          TARGETID,
          interprete_uid
        )
      ),
    
    n_TARGETID_duplicados =
      sum(duplicated(dados$TARGETID))
    
  )
  
  # ----------------------------------------------------------
  # 3.9. LIMPEZA DE MEMÓRIA
  # ----------------------------------------------------------
  
  rm(
    dados,
    avaliacoes,
    interpretes_por_ponto
  )
  
  gc(verbose = FALSE)
  
  # Retornar resultados
  list(
    
    participacao = participacao,
    
    pontos_menos_3 = pontos_menos_3,
    
    diagnostico_pontos = diagnostico_pontos,
    
    diagnostico_ano = diagnostico_ano
    
  )
}

# ============================================================
# 4. PROCESSAMENTO DOS 40 ARQUIVOS
# ============================================================

resultados <- vector(
  "list",
  length(anos)
)

names(resultados) <- anos

for (i in seq_along(anos)) {
  
  resultados[[i]] <- processar_ano(
    anos[i]
  )
  
  gc(verbose = FALSE)
}

# ============================================================
# 5. CONSOLIDAR OS RESULTADOS
# ============================================================

participacao_interpretes <- map_dfr(
  resultados,
  "participacao"
)

# Tabela completa dos pontos com menos de 3 intérpretes
pontos_menos_3_interpretes <- map_dfr(
  resultados,
  "pontos_menos_3"
)

diagnostico_pontos <- map_dfr(
  resultados,
  "diagnostico_pontos"
)

diagnostico_ano <- map_dfr(
  resultados,
  "diagnostico_ano"
)

# ============================================================
# 6. RESUMO DA PARTICIPAÇÃO DOS INTÉRPRETES
# ============================================================

resumo_interpretes <- participacao_interpretes |>
  group_by(interprete_uid) |>
  summarise(
    
    n_anos = n_distinct(ano),
    
    n_ponto_ano = sum(n_pontos),
    
    primeiro_ano = min(ano),
    
    ultimo_ano = max(ano),
    
    media_pontos_ano = mean(n_pontos),
    
    mediana_pontos_ano = median(n_pontos),
    
    minimo_pontos_ano = min(n_pontos),
    
    maximo_pontos_ano = max(n_pontos),
    
    .groups = "drop"
    
  ) |>
  arrange(
    desc(n_anos),
    desc(n_ponto_ano)
  )

# ============================================================
# 7. MATRIZ DE PARTICIPAÇÃO DOS INTÉRPRETES
# ============================================================

matriz_participacao <- participacao_interpretes |>
  pivot_wider(
    names_from = ano,
    values_from = n_pontos,
    values_fill = 0
  ) |>
  arrange(interprete_uid)

# Matriz binária de presença
matriz_presenca <- matriz_participacao |>
  mutate(
    across(
      all_of(as.character(anos)),
      ~ as.integer(.x > 0)
    )
  )

# ============================================================
# 8. NÚMERO DE INTÉRPRETES POR ANO
# ============================================================

interpretes_por_ano <- participacao_interpretes |>
  group_by(ano) |>
  summarise(
    
    n_interpretes =
      n_distinct(interprete_uid),
    
    n_ponto_ano =
      sum(n_pontos),
    
    .groups = "drop"
    
  ) |>
  arrange(ano)

# ============================================================
# 9. DISTRIBUIÇÃO DA PARTICIPAÇÃO LONGITUDINAL
# ============================================================

distribuicao_anos <- resumo_interpretes |>
  count(
    n_anos,
    name = "n_interpretes"
  ) |>
  arrange(n_anos)

# ============================================================
# 10. INTÉRPRETES RECORRENTES
# ============================================================

interpretes_recorrentes <- resumo_interpretes |>
  filter(n_anos >= 2) |>
  arrange(
    desc(n_anos),
    desc(n_ponto_ano)
  )

# ============================================================
# 11. DIAGNÓSTICO DE COBERTURA DAS AVALIAÇÕES
# ============================================================

diagnostico_pontos_consolidado <- diagnostico_pontos |>
  arrange(ano)

diagnostico_cobertura <- diagnostico_pontos |>
  pivot_longer(
    cols = -ano,
    names_to = "indicador",
    values_to = "n"
  )

# ============================================================
# 12. RESUMO DOS PONTOS COM MENOS DE 3 INTÉRPRETES
# ============================================================

resumo_pontos_menos_3 <- pontos_menos_3_interpretes |>
  count(
    ano,
    n_interpretes,
    situacao,
    name = "n_pontos"
  ) |>
  arrange(
    ano,
    n_interpretes
  )

# Quantidade de pontos por ano
total_pontos_menos_3_ano <- pontos_menos_3_interpretes |>
  count(
    ano,
    name = "n_pontos_menos_3"
  )

# Incorporar anos sem ocorrências
total_pontos_menos_3_ano <- tibble(
  ano = anos
) |>
  left_join(
    total_pontos_menos_3_ano,
    by = "ano"
  ) |>
  mutate(
    n_pontos_menos_3 =
      replace_na(n_pontos_menos_3, 0L)
  )

# ============================================================
# 13. CONECTIVIDADE ENTRE ANOS
# ============================================================

# Criar lista de intérpretes por ano
lista_interpretes_ano <- participacao_interpretes |>
  group_by(ano) |>
  summarise(
    interpretes = list(
      unique(interprete_uid)
    ),
    .groups = "drop"
  )

# Número de intérpretes compartilhados entre pares de anos
anos_compartilhados <- expand_grid(
  ano_1 = anos,
  ano_2 = anos
) |>
  left_join(
    lista_interpretes_ano |>
      rename(
        ano_1 = ano,
        interpretes_1 = interpretes
      ),
    by = "ano_1"
  ) |>
  left_join(
    lista_interpretes_ano |>
      rename(
        ano_2 = ano,
        interpretes_2 = interpretes
      ),
    by = "ano_2"
  ) |>
  mutate(
    n_interpretes_compartilhados = map2_int(
      interpretes_1,
      interpretes_2,
      ~ length(intersect(.x, .y))
    )
  ) |>
  select(
    ano_1,
    ano_2,
    n_interpretes_compartilhados
  )

# Matriz de intérpretes compartilhados
matriz_anos_compartilhados <- anos_compartilhados |>
  pivot_wider(
    names_from = ano_2,
    values_from = n_interpretes_compartilhados
  ) |>
  arrange(ano_1)

# ============================================================
# 14. INDICADORES GERAIS
# ============================================================

indicadores_gerais <- tibble(
  
  n_anos = length(anos),
  
  n_interpretes_total =
    n_distinct(
      participacao_interpretes$interprete_uid
    ),
  
  n_ponto_ano =
    sum(participacao_interpretes$n_pontos),
  
  n_interpretes_recorrentes =
    sum(resumo_interpretes$n_anos > 1),
  
  n_interpretes_ano_unico =
    sum(resumo_interpretes$n_anos == 1),
  
  media_interpretes_por_ano =
    mean(interpretes_por_ano$n_interpretes),
  
  media_pontos_por_interprete_ano =
    mean(participacao_interpretes$n_pontos),
  
  total_pontos_menos_3_interpretes =
    nrow(pontos_menos_3_interpretes)
  
)

# ============================================================
# 15. EXPORTAR RESULTADOS
# ============================================================

# Participação
write_csv(
  participacao_interpretes,
  file.path(saida, "participacao_interpretes.csv")
)

# Resumo dos intérpretes
write_csv(
  resumo_interpretes,
  file.path(saida, "resumo_interpretes.csv")
)

# Matriz de participação
write_csv(
  matriz_participacao,
  file.path(saida, "matriz_participacao.csv")
)

# Matriz binária
write_csv(
  matriz_presenca,
  file.path(saida, "matriz_presenca.csv")
)

# Intérpretes por ano
write_csv(
  interpretes_por_ano,
  file.path(saida, "interpretes_por_ano.csv")
)

# Distribuição longitudinal
write_csv(
  distribuicao_anos,
  file.path(saida, "distribuicao_anos.csv")
)

# Intérpretes recorrentes
write_csv(
  interpretes_recorrentes,
  file.path(saida, "interpretes_recorrentes.csv")
)

# Diagnóstico anual
write_csv(
  diagnostico_ano,
  file.path(saida, "diagnostico_ano.csv")
)

# Diagnóstico dos pontos
write_csv(
  diagnostico_pontos_consolidado,
  file.path(saida, "diagnostico_pontos.csv")
)

# Diagnóstico de cobertura
write_csv(
  diagnostico_cobertura,
  file.path(saida, "diagnostico_cobertura.csv")
)

# Matriz de anos compartilhados
write_csv(
  matriz_anos_compartilhados,
  file.path(saida, "matriz_anos_compartilhados.csv")
)

# Indicadores gerais
write_csv(
  indicadores_gerais,
  file.path(saida, "indicadores_gerais.csv")
)

# NOVO: relação completa dos pontos com menos de 3 intérpretes
write_csv(
  pontos_menos_3_interpretes,
  file.path(
    saida,
    "pontos_menos_de_3_interpretes.csv"
  )
)

# NOVO: resumo anual dos pontos com menos de 3 intérpretes
write_csv(
  resumo_pontos_menos_3,
  file.path(
    saida,
    "resumo_pontos_menos_de_3_interpretes.csv"
  )
)

# NOVO: total de pontos com menos de 3 intérpretes por ano
write_csv(
  total_pontos_menos_3_ano,
  file.path(
    saida,
    "total_pontos_menos_de_3_por_ano.csv"
  )
)

# ============================================================
# 16. APRESENTAR RESULTADOS
# ============================================================

cat("\n============================================\n")
cat("DIAGNÓSTICO DOS INTÉRPRETES: 1985-2024\n")
cat("============================================\n")

cat("\nINDICADORES GERAIS:\n")
print(indicadores_gerais)

cat("\nINTÉRPRETES POR ANO:\n")
print(interpretes_por_ano)

cat("\nDISTRIBUIÇÃO DO NÚMERO DE ANOS:\n")
print(distribuicao_anos)

cat("\nDIAGNÓSTICO DOS PONTOS:\n")
print(diagnostico_pontos_consolidado)

cat("\nINTÉRPRETES RECORRENTES:\n")
print(interpretes_recorrentes)

cat("\nPONTOS COM MENOS DE 3 INTÉRPRETES POR ANO:\n")
print(total_pontos_menos_3_ano)

cat("\nRELAÇÃO DOS PONTOS COM MENOS DE 3 INTÉRPRETES:\n")
print(
  pontos_menos_3_interpretes,
  n = 30
)

cat("\n============================================\n")
cat("PROCESSAMENTO CONCLUÍDO\n")
cat("Resultados salvos em:", saida, "\n")
cat("============================================\n")
