# VERSAO C11 v4_sem_borda (01/12/2026): bases bases_com_pesos_ajustados_c11_v4_sem_borda (acerto contra o mapa C11, pos-estratificacao C11 por CARTA_2); saida M1_GLMM_L1_normalizacao_anual_c11_v4_sem_borda.
# Copia local de algoritmos/M1_GLMM_L1_normalizacao_anual.R (Luis Baumann). Alteracoes (01/12/2026, operacionais):
# diretorio local; saida em M1_GLMM_L1_normalizacao_anual; 2024 ajustado primeiro.
# ============================================================
# MODELOS M1 ANUAIS: GLMM BINOMIAL DE CONCORDANCIA (L1)
# Periodo: 1985-2024
#
# Um modelo independente por ano:
#   acerto ~ bioma + (1 | TARGETID) + (1 | interprete)
#
# O desfecho mede concordancia com MapBiomas, nao acuracia
# perante uma verdade de campo.
#
# ESTRATEGIA COMPUTACIONAL:
# 1. Ler diretamente o arquivo completo de cada ano.
# 2. Ajustar um ano por vez.
# 3. Salvar imediatamente modelo, coeficientes, variancias,
#    indicadores de ajuste, diagnosticos e registro de execucao.
# 4. Pular automaticamente anos ja concluidos, se configurado.
# 5. Liberar memoria ao final de cada ano.
#
# ============================================================


# ============================================================
# 0. CONFIGURACOES
# ============================================================

# Operador de fallback usado por funcoes auxiliares.
# Evita erro caso %||% nao esteja disponivel no ambiente.
`%||%` <- function(x, y) {
  if (is.null(x) || length(x) == 0L) y else x
}

# Ajuste para a pasta "dados" do projeto.
diretorio_dados <- "./modelagem"

diretorio_bases_anuais <- file.path(
  diretorio_dados,
  "bases_com_pesos_ajustados_c11_v4_sem_borda"
)

# Os arquivos devem seguir o padrao:
# dados_l1_pesos_1985.csv, ..., dados_l1_pesos_2024.csv
prefixo_arquivo_anual <- "dados_l1_pesos_"
sufixo_arquivo_anual <- ".csv"

pasta_saida <- file.path(
  diretorio_dados,
  "modelos_binomiais",
  "anuais_1985_2024",
  "M1_GLMM_L1_normalizacao_anual_c11_v4_sem_borda"
)

anos_modelos <- c(2024L, 1985:2023)  # 2024 primeiro (testes V7/V8)

# Colunas existentes na base de entrada.
col_classe_interprete <- "classe"
col_classe_mapa <- "classe_mapa"
col_interprete <- "interprete"
col_ponto <- "TARGETID"
col_ano <- "ano"
col_bioma <- "bioma"
col_peso <- "peso_amostral"
col_estrato <- "strata_id"

# Pesos:
# TRUE  = utiliza peso_norm na verossimilhanca do glmmTMB.
# FALSE = ajusta sem pesos.
#
# O algoritmo calcula internamente, separadamente para cada ano:
#   peso_norm = peso_amostral / media_anual(peso_amostral)
# A media anual e calculada depois dos filtros de elegibilidade,
# usando exatamente as observacoes que entram no respectivo GLMM.
# Portanto, a media dos pesos normalizados e igual a 1 em cada ano.
usar_pesos <- TRUE

# Se TRUE, nao recalcula anos que ja tenham modelo e resultados
# fundamentais salvos.
pular_anos_concluidos <- FALSE

# Salvar a base anual limpa em RDS? Aumenta o uso de disco.
salvar_base_anual <- FALSE

# Controle do otimizador.
iter_max <- 2000L
eval_max <- 2000L

# Semente para reprodutibilidade.
semente <- 2026L

# Caso TRUE, um ano com falha nao impede a tentativa dos anos seguintes.
continuar_se_houver_erro <- TRUE


# ============================================================
# 1. PACOTES E DIRETORIOS
# ============================================================

pacotes <- c("data.table", "glmmTMB")

faltantes <- pacotes[
  !vapply(pacotes, requireNamespace, logical(1), quietly = TRUE)
]

if (length(faltantes)) {
  stop(
    "Instale os pacotes necessarios: ",
    paste(faltantes, collapse = ", ")
  )
}

suppressPackageStartupMessages({
  library(data.table)
  library(glmmTMB)
})

if (!dir.exists(diretorio_bases_anuais)) {
  stop("Diretorio das bases anuais nao encontrado: ", diretorio_bases_anuais)
}

dir.create(pasta_saida, recursive = TRUE, showWarnings = FALSE)

set.seed(semente)

cat("\n============================================================\n")
cat("M1: MODELOS GLMM ANUAIS, 1985-2024\n")
cat("============================================================\n")
cat("Diretorio das bases: ", normalizePath(diretorio_bases_anuais, winslash = "/", mustWork = FALSE), "\n", sep = "")
cat("Saida: ", normalizePath(pasta_saida, winslash = "/", mustWork = FALSE), "\n", sep = "")
cat("Usar peso_norm: ", usar_pesos, "\n", sep = "")
cat("Leitura: um arquivo anual completo por vez.\n")


# ============================================================
# 2. FUNCOES AUXILIARES
# ============================================================

media_ponderada_segura <- function(x, w) {
  ok <- is.finite(x) & is.finite(w) & w > 0
  if (!any(ok)) return(NA_real_)
  stats::weighted.mean(x[ok], w[ok])
}

pasta_ano <- function(ano) {
  file.path(
    pasta_saida,
    paste0("ano_", ano)
  )
}

arquivo_resultado_principal <- function(ano) {
  file.path(
    pasta_ano(ano),
    paste0("M1_", ano, "_resultado_principal.csv")
  )
}

arquivo_modelo <- function(ano) {
  file.path(
    pasta_ano(ano),
    paste0("M1_", ano, "_modelo_glmmTMB.rds")
  )
}

ano_concluido <- function(ano) {
  file.exists(arquivo_resultado_principal(ano)) &&
    file.exists(arquivo_modelo(ano)) &&
    file.exists(file.path(pasta_ano(ano), paste0("M1_", ano, "_efeitos_fixos.csv"))) &&
    file.exists(file.path(pasta_ano(ano), paste0("M1_", ano, "_componentes_variancia.csv"))) &&
    file.exists(file.path(pasta_ano(ano), paste0("M1_", ano, "_parametros_normalizacao_pesos.csv")))
}

extrair_variancia <- function(nome_grupo, lista_vc) {
  if (is.null(lista_vc) || !nome_grupo %in% names(lista_vc)) {
    return(NA_real_)
  }

  mat <- as.matrix(lista_vc[[nome_grupo]])

  if (!length(mat) || nrow(mat) < 1L || ncol(mat) < 1L) {
    return(NA_real_)
  }

  as.numeric(mat[1L, 1L])
}

salvar_status <- function(ano, status, mensagem = "") {
  dir.create(pasta_ano(ano), recursive = TRUE, showWarnings = FALSE)

  fwrite(
    data.table(
      ano = as.integer(ano),
      status = as.character(status),
      mensagem = as.character(mensagem),
      data_hora = format(Sys.time(), "%Y-%m-%d %H:%M:%S")
    ),
    file.path(
      pasta_ano(ano),
      paste0("M1_", ano, "_status.csv")
    )
  )
}


# ============================================================
# 3. VERIFICAR DISPONIBILIDADE DOS ARQUIVOS ANUAIS
# ============================================================

cat("\n[ETAPA 1/3] Verificando arquivos anuais...\n")

arquivo_ano <- function(ano) {
  file.path(
    diretorio_bases_anuais,
    paste0(prefixo_arquivo_anual, ano, sufixo_arquivo_anual)
  )
}

arquivos_anuais <- data.table(
  ano = anos_modelos,
  arquivo = vapply(anos_modelos, arquivo_ano, character(1))
)

arquivos_anuais[, existe := file.exists(arquivo)]
arquivos_anuais[, tamanho_MB := ifelse(
  existe,
  round(file.info(arquivo)$size / 1024^2, 2),
  NA_real_
)]

fwrite(
  arquivos_anuais,
  file.path(pasta_saida, "M1_controle_arquivos_anuais.csv")
)

print(arquivos_anuais[, .(ano, existe, tamanho_MB)])

if (!any(arquivos_anuais$existe)) {
  stop(
    "Nenhum arquivo anual foi encontrado. Verifique o padrao ",
    prefixo_arquivo_anual, "AAAA", sufixo_arquivo_anual,
    " no diretorio: ", diretorio_bases_anuais
  )
}

# ------------------------------------------------------------
# 3.1 NORMALIZACAO DOS PESOS
# ------------------------------------------------------------
# A normalizacao e feita dentro do loop anual, depois da aplicacao
# dos filtros de elegibilidade. Isso garante que cada modelo utilize
# pesos com media igual a 1 no respectivo ano.
# ------------------------------------------------------------


# ============================================================
# 4. AJUSTAR UM MODELO POR ANO
# ============================================================

cat("\n[ETAPA 2/3] Ajustando os modelos anuais...\n")

resumos_anuais <- vector("list", length(anos_modelos))
names(resumos_anuais) <- as.character(anos_modelos)

for (ano_atual in anos_modelos) {

  cat("\n------------------------------------------------------------\n")
  cat("ANO: ", ano_atual, "\n", sep = "")
  cat("------------------------------------------------------------\n")

  dir_ano <- pasta_ano(ano_atual)
  dir.create(dir_ano, recursive = TRUE, showWarnings = FALSE)

  if (pular_anos_concluidos && ano_concluido(ano_atual)) {
    cat("Ano ja concluido. Modelo e resultados encontrados. Pulando.\n")
    # Preservar o status original da execucao ja concluida.
    next
  }

  arq_entrada_ano <- arquivo_ano(ano_atual)

  if (!file.exists(arq_entrada_ano)) {
    msg <- paste0("Arquivo anual nao encontrado: ", arq_entrada_ano)
    warning("Ano ", ano_atual, ": ", msg)
    salvar_status(ano_atual, "SEM_ARQUIVO_ANUAL", msg)
    next
  }

  cat("Lendo arquivo anual completo: ", basename(arq_entrada_ano), "\n", sep = "")
  cat("Tamanho do arquivo: ",
      round(file.info(arq_entrada_ano)$size / 1024^2, 2), " MB\n", sep = "")
  flush.console()

  dados_ano <- tryCatch(
    fread(
      arq_entrada_ano,
      encoding = "UTF-8",
      na.strings = c("", "NA", "NaN", "NULL"),
      showProgress = TRUE
    ),
    error = function(e) e
  )

  if (inherits(dados_ano, "error")) {
    msg <- conditionMessage(dados_ano)
    salvar_status(ano_atual, "ERRO_LEITURA_ANUAL", msg)
    warning("Falha na leitura de ", ano_atual, ": ", msg)
    if (!continuar_se_houver_erro) stop(msg)
    next
  }

  if (!nrow(dados_ano)) {
    msg <- "Nao ha registros para este ano."
    salvar_status(ano_atual, "SEM_REGISTROS", msg)
    cat(msg, "\n")
    rm(dados_ano)
    invisible(gc())
    next
  }

  n_original_ano <- nrow(dados_ano)

  # ----------------------------------------------------------
  # 4.1 Limpeza e construcao das variaveis
  # ----------------------------------------------------------

  dados_ano[, classe_individual :=
              trimws(as.character(get(col_classe_interprete)))]

  dados_ano[, classe_referencia :=
              trimws(as.character(get(col_classe_mapa)))]

  dados_ano[, interprete_id :=
              trimws(as.character(get(col_interprete)))]

  dados_ano[, ponto_id :=
              trimws(as.character(get(col_ponto)))]

  dados_ano[, bioma_id :=
              trimws(as.character(get(col_bioma)))]

  dados_ano[, ano_num :=
              suppressWarnings(as.numeric(as.character(get(col_ano))))]

  dados_ano[, estrato_id :=
              trimws(as.character(get(col_estrato)))]

  dados_ano[, peso_amostral :=
              suppressWarnings(as.numeric(as.character(get(col_peso))))]

  # A normalizacao anual sera calculada apos a selecao das observacoes validas.

  validas <- (
    !is.na(dados_ano$classe_individual) &
      nzchar(dados_ano$classe_individual) &
      !is.na(dados_ano$classe_referencia) &
      nzchar(dados_ano$classe_referencia) &
      !is.na(dados_ano$interprete_id) &
      nzchar(dados_ano$interprete_id) &
      !is.na(dados_ano$ponto_id) &
      nzchar(dados_ano$ponto_id) &
      !is.na(dados_ano$bioma_id) &
      nzchar(dados_ano$bioma_id) &
      !is.na(dados_ano$estrato_id) &
      nzchar(dados_ano$estrato_id) &
      !is.na(dados_ano$ano_num) &
      dados_ano$ano_num == ano_atual
  )

  if (usar_pesos) {
    validas <- validas &
      !is.na(dados_ano$peso_amostral) &
      is.finite(dados_ano$peso_amostral) &
      dados_ano$peso_amostral > 0
  }

  dados_ano <- dados_ano[validas]
  n_removidas_ano <- n_original_ano - nrow(dados_ano)

  rm(validas)

  # ----------------------------------------------------------
  # 4.1.1 NORMALIZACAO ANUAL DOS PESOS
  # ----------------------------------------------------------
  if (usar_pesos) {
    media_anual_peso_amostral <- mean(dados_ano$peso_amostral)

    if (!is.finite(media_anual_peso_amostral) ||
        media_anual_peso_amostral <= 0) {
      msg <- "Media anual dos pesos amostrais invalida."
      salvar_status(ano_atual, "ERRO_NORMALIZACAO_PESOS", msg)
      rm(dados_ano)
      invisible(gc())
      if (!continuar_se_houver_erro) stop(msg)
      next
    }

    dados_ano[, peso_norm := peso_amostral / media_anual_peso_amostral]

    # Verificacao: a media dos pesos normalizados deve ser 1.
    media_peso_norm <- mean(dados_ano$peso_norm)
    if (!is.finite(media_peso_norm) ||
        abs(media_peso_norm - 1) > 1e-10) {
      msg <- paste0(
        "Falha na verificacao da normalizacao anual. Media obtida: ",
        format(media_peso_norm, digits = 12)
      )
      salvar_status(ano_atual, "ERRO_VERIFICACAO_NORMALIZACAO", msg)
      rm(dados_ano)
      invisible(gc())
      if (!continuar_se_houver_erro) stop(msg)
      next
    }

    parametros_normalizacao <- data.table(
      ano = as.integer(ano_atual),
      n_observacoes = nrow(dados_ano),
      soma_peso_amostral = sum(dados_ano$peso_amostral),
      media_anual_peso_amostral = media_anual_peso_amostral,
      media_peso_norm = media_peso_norm,
      minimo_peso_norm = min(dados_ano$peso_norm),
      mediana_peso_norm = median(dados_ano$peso_norm),
      maximo_peso_norm = max(dados_ano$peso_norm),
      formula = "peso_norm = peso_amostral / media_anual_peso_amostral"
    )

    fwrite(
      parametros_normalizacao,
      file.path(
        dir_ano,
        paste0("M1_", ano_atual, "_parametros_normalizacao_pesos.csv")
      )
    )

    cat(
      "Media anual dos pesos amostrais: ",
      format(media_anual_peso_amostral, digits = 12),
      " | Media peso_norm: ",
      format(media_peso_norm, digits = 12), "\n",
      sep = ""
    )
  } else {
    media_anual_peso_amostral <- NA_real_
    dados_ano[, peso_norm := NA_real_]
  }

  if (!nrow(dados_ano)) {
    msg <- "Nenhuma observacao valida apos os filtros."
    salvar_status(ano_atual, "SEM_OBSERVACOES_VALIDAS", msg)
    cat(msg, "\n")
    rm(dados_ano)
    invisible(gc())
    next
  }

  dados_ano[, acerto := as.integer(
    classe_individual == classe_referencia
  )]

  if (uniqueN(dados_ano$acerto) < 2L) {
    msg <- "A resposta acerto possui apenas uma categoria neste ano."
    salvar_status(ano_atual, "RESPOSTA_SEM_VARIACAO", msg)
    cat(msg, "\n")
    rm(dados_ano)
    invisible(gc())
    next
  }

  # Verificar consistencia de bioma e estrato dentro de TARGETID.
  verificacao_ponto <- dados_ano[
    ,
    .(
      n_biomas = uniqueN(bioma_id),
      n_estratos = uniqueN(estrato_id)
    ),
    by = ponto_id
  ]

  pontos_inconsistentes <- verificacao_ponto[
    n_biomas != 1L | n_estratos != 1L
  ]

  if (nrow(pontos_inconsistentes)) {
    fwrite(
      pontos_inconsistentes,
      file.path(dir_ano, paste0("M1_", ano_atual, "_pontos_inconsistentes.csv"))
    )
    msg <- "Existem TARGETID associados a mais de um bioma ou estrato."
    salvar_status(ano_atual, "ERRO_IDENTIFICACAO_PONTO", msg)
    cat(msg, "\n")
    rm(dados_ano, verificacao_ponto, pontos_inconsistentes)
    invisible(gc())
    if (!continuar_se_houver_erro) stop(msg)
    next
  }

  rm(verificacao_ponto, pontos_inconsistentes)

  dados_ano[, bioma := droplevels(factor(bioma_id))]
  dados_ano[, interprete := droplevels(factor(interprete_id))]
  dados_ano[, TARGETID := droplevels(factor(ponto_id))]

  n_obs <- nrow(dados_ano)
  n_pontos <- uniqueN(dados_ano$TARGETID)
  n_interpretes <- uniqueN(dados_ano$interprete)
  n_biomas <- uniqueN(dados_ano$bioma)

  if (n_pontos < 2L) {
    msg <- "Menos de dois TARGETID validos."
    salvar_status(ano_atual, "NIVEIS_INSUFICIENTES_TARGETID", msg)
    rm(dados_ano)
    invisible(gc())
    next
  }

  if (n_interpretes < 2L) {
    msg <- "Menos de dois interpretes validos."
    salvar_status(ano_atual, "NIVEIS_INSUFICIENTES_INTERPRETE", msg)
    rm(dados_ano)
    invisible(gc())
    next
  }

  # ----------------------------------------------------------
  # 4.2 Diagnosticos descritivos fundamentais
  # ----------------------------------------------------------

  concordancia_bruta <- mean(dados_ano$acerto)

  concordancia_ponderada <- if (usar_pesos) {
    media_ponderada_segura(
      dados_ano$acerto,
      dados_ano$peso_norm
    )
  } else {
    NA_real_
  }

  peso_total <- if (usar_pesos) {
    sum(dados_ano$peso_norm)
  } else {
    NA_real_
  }

  diagnostico_bioma <- dados_ano[
    ,
    .(
      n_avaliacoes = .N,
      n_TARGETID = uniqueN(TARGETID),
      n_interpretes = uniqueN(interprete),
      concordancia_bruta = mean(acerto),
      concordancia_ponderada = if (usar_pesos) {
        media_ponderada_segura(acerto, peso_norm)
      } else {
        NA_real_
      },
      peso_total = if (usar_pesos) sum(peso_norm) else NA_real_
    ),
    by = bioma
  ][order(bioma)]

  fwrite(
    diagnostico_bioma,
    file.path(dir_ano, paste0("M1_", ano_atual, "_diagnostico_bioma.csv"))
  )

  diagnostico_interprete <- dados_ano[
    ,
    .(
      n_avaliacoes = .N,
      n_TARGETID = uniqueN(TARGETID),
      concordancia_bruta = mean(acerto),
      concordancia_ponderada = if (usar_pesos) {
        media_ponderada_segura(acerto, peso_norm)
      } else {
        NA_real_
      }
    ),
    by = interprete_id
  ][order(concordancia_bruta)]

  fwrite(
    diagnostico_interprete,
    file.path(dir_ano, paste0("M1_", ano_atual, "_diagnostico_interprete.csv"))
  )

  diagnostico_ponto <- dados_ano[
    ,
    .(
      n_avaliacoes = .N,
      n_interpretes = uniqueN(interprete),
      n_acertos = sum(acerto),
      proporcao_acerto = mean(acerto),
      concordancia_ponderada = if (usar_pesos) {
        media_ponderada_segura(acerto, peso_norm)
      } else {
        NA_real_
      },
      peso_total = if (usar_pesos) sum(peso_norm) else NA_real_
    ),
    by = .(bioma_id, estrato_id, ponto_id)
  ]

  fwrite(
    diagnostico_ponto,
    file.path(dir_ano, paste0("M1_", ano_atual, "_diagnostico_TARGETID.csv"))
  )

  distribuicao_n_avaliacoes <- diagnostico_ponto[
    ,
    .(n_TARGETID = .N),
    by = n_avaliacoes
  ][order(n_avaliacoes)]

  fwrite(
    distribuicao_n_avaliacoes,
    file.path(dir_ano, paste0("M1_", ano_atual, "_distribuicao_avaliacoes_por_ponto.csv"))
  )

  # ----------------------------------------------------------
  # 4.3 Ajuste do modelo
  # ----------------------------------------------------------

  # Bioma como efeito fixo. Se houver apenas um bioma no ano,
  # o termo e retirado automaticamente por nao ser estimavel.
  termos_fixos <- if (n_biomas >= 2L) {
    "bioma"
  } else {
    character(0)
  }

  # Os efeitos aleatorios sao incluidos apenas quando ha pelo
  # menos dois niveis.
  termos_aleatorios <- c()

  if (n_pontos >= 2L) {
    termos_aleatorios <- c(termos_aleatorios, "(1 | TARGETID)")
  }

  if (n_interpretes >= 2L) {
    termos_aleatorios <- c(termos_aleatorios, "(1 | interprete)")
  }

  termos_modelo <- c("1", termos_fixos, termos_aleatorios)

  formula_ano <- as.formula(
    paste("acerto ~", paste(termos_modelo, collapse = " + "))
  )

  cat("Observacoes: ", format(n_obs, big.mark = ".", decimal.mark = ","), "\n", sep = "")
  cat("TARGETID: ", format(n_pontos, big.mark = ".", decimal.mark = ","), "\n", sep = "")
  cat("Interpretes: ", n_interpretes, "\n", sep = "")
  cat("Biomas: ", n_biomas, "\n", sep = "")
  cat("Concordancia bruta: ", round(concordancia_bruta, 6), "\n", sep = "")
  cat("Concordancia ponderada: ", round(concordancia_ponderada, 6), "\n", sep = "")
  cat("Formula: ", paste(deparse(formula_ano), collapse = ""), "\n", sep = "")

  argumentos_modelo <- list(
    formula = formula_ano,
    family = binomial(link = "logit"),
    data = dados_ano,
    control = glmmTMBControl(
      optCtrl = list(
        iter.max = iter_max,
        eval.max = eval_max
      )
    )
  )

  if (usar_pesos) {
    argumentos_modelo$weights <- dados_ano$peso_norm
  }

  cat("Iniciando ajuste do glmmTMB para ", ano_atual, "...\n", sep = "")
  flush.console()

  inicio_ajuste <- Sys.time()

  ajuste <- tryCatch(
    {
      modelo_ano <- do.call(glmmTMB, argumentos_modelo)
      list(modelo = modelo_ano, erro = NULL)
    },
    error = function(e) {
      list(modelo = NULL, erro = conditionMessage(e))
    }
  )

  tempo_ajuste_segundos <- as.numeric(
    difftime(Sys.time(), inicio_ajuste, units = "secs")
  )

  if (is.null(ajuste$modelo)) {
    msg <- ajuste$erro
    salvar_status(ano_atual, "ERRO_AJUSTE", msg)

    fwrite(
      data.table(
        ano = ano_atual,
        status = "ERRO_AJUSTE",
        mensagem = msg,
        n_observacoes = n_obs,
        n_TARGETID = n_pontos,
        n_interpretes = n_interpretes,
        n_biomas = n_biomas,
        formula = paste(deparse(formula_ano), collapse = ""),
        tempo_ajuste_segundos = tempo_ajuste_segundos
      ),
      file.path(dir_ano, paste0("M1_", ano_atual, "_resultado_principal.csv"))
    )

    cat("ERRO no ajuste: ", msg, "\n", sep = "")

    rm(
      dados_ano, diagnostico_bioma, diagnostico_interprete,
      diagnostico_ponto, distribuicao_n_avaliacoes, argumentos_modelo,
      ajuste, formula_ano
    )
    invisible(gc())

    if (!continuar_se_houver_erro) stop(msg)
    next
  }

  modelo_ano <- ajuste$modelo
  rm(ajuste)

  # ----------------------------------------------------------
  # 4.4 Salvar modelo e summary imediatamente
  # ----------------------------------------------------------

  saveRDS(
    modelo_ano,
    arquivo_modelo(ano_atual),
    compress = FALSE
  )

  capture.output(
    summary(modelo_ano),
    file = file.path(dir_ano, paste0("M1_", ano_atual, "_summary_modelo.txt"))
  )

  # Diagnosticos de convergencia
  codigo_convergencia <- modelo_ano$fit$convergence

  mensagem_otimizador <- if (is.null(modelo_ano$fit$message)) {
    ""
  } else {
    as.character(modelo_ano$fit$message)
  }

  hessiana_pd <- if (!is.null(modelo_ano$sdr$pdHess)) {
    isTRUE(modelo_ano$sdr$pdHess)
  } else {
    NA
  }

  # ----------------------------------------------------------
  # 4.5 Efeitos fixos, OR e IC95%
  # ----------------------------------------------------------

  beta <- fixef(modelo_ano)$cond
  vc_beta <- as.matrix(vcov(modelo_ano)$cond)

  se_beta <- sqrt(diag(vc_beta))
  z_beta <- beta / se_beta
  p_beta <- 2 * pnorm(abs(z_beta), lower.tail = FALSE)

  efeitos_fixos <- data.table(
    ano = ano_atual,
    termo = names(beta),
    estimativa_logit = as.numeric(beta),
    erro_padrao = as.numeric(se_beta),
    estatistica_z = as.numeric(z_beta),
    p_valor = as.numeric(p_beta),
    IC95_inferior_logit = as.numeric(beta - 1.96 * se_beta),
    IC95_superior_logit = as.numeric(beta + 1.96 * se_beta),
    OR = exp(as.numeric(beta)),
    OR_IC95_inferior = exp(as.numeric(beta - 1.96 * se_beta)),
    OR_IC95_superior = exp(as.numeric(beta + 1.96 * se_beta))
  )

  fwrite(
    efeitos_fixos,
    file.path(dir_ano, paste0("M1_", ano_atual, "_efeitos_fixos.csv"))
  )

  # ----------------------------------------------------------
  # 4.6 Variancias dos efeitos aleatorios e ICC aproximado
  # ----------------------------------------------------------

  vc <- VarCorr(modelo_ano)$cond

  var_TARGETID <- extrair_variancia("TARGETID", vc)
  var_interprete <- extrair_variancia("interprete", vc)

  var_residual_latente <- pi^2 / 3

  componentes <- c(var_TARGETID, var_interprete)
  componentes[!is.finite(componentes)] <- 0

  denominador_icc <- var_residual_latente + sum(componentes)

  icc_TARGETID <- if (is.finite(var_TARGETID)) {
    var_TARGETID / denominador_icc
  } else {
    NA_real_
  }

  icc_interprete <- if (is.finite(var_interprete)) {
    var_interprete / denominador_icc
  } else {
    NA_real_
  }

  componentes_variancia <- data.table(
    ano = ano_atual,
    componente = c(
      "Variancia_TARGETID",
      "DP_TARGETID",
      "ICC_TARGETID_aproximado",
      "Variancia_interprete",
      "DP_interprete",
      "ICC_interprete_aproximado",
      "Variancia_residual_latente_logistica"
    ),
    estimativa = c(
      var_TARGETID,
      sqrt(var_TARGETID),
      icc_TARGETID,
      var_interprete,
      sqrt(var_interprete),
      icc_interprete,
      var_residual_latente
    )
  )

  fwrite(
    componentes_variancia,
    file.path(dir_ano, paste0("M1_", ano_atual, "_componentes_variancia.csv"))
  )

  # ----------------------------------------------------------
  # 4.7 Indicadores globais de ajuste
  # ----------------------------------------------------------

  logLik_modelo <- tryCatch(
    as.numeric(logLik(modelo_ano)),
    error = function(e) NA_real_
  )

  AIC_modelo <- tryCatch(
    AIC(modelo_ano),
    error = function(e) NA_real_
  )

  BIC_modelo <- tryCatch(
    BIC(modelo_ano),
    error = function(e) NA_real_
  )

  n_parametros <- tryCatch(
    attr(logLik(modelo_ano), "df"),
    error = function(e) NA_real_
  )

  # ----------------------------------------------------------
  # 4.8 Predicoes medias, sem criar vetor por observacao
  # ----------------------------------------------------------

  # Media marginal fixa calculada em uma grade de biomas.
  # Evita criar duas colunas de predicoes para todas as observacoes.
  prob_fixa_bioma <- tryCatch(
    {
      nd <- data.frame(
        bioma = levels(dados_ano$bioma)
      )
      pr <- predict(
        modelo_ano,
        newdata = nd,
        type = "response",
        re.form = NA,
        allow.new.levels = TRUE
      )
      data.table(
        ano = ano_atual,
        bioma = nd$bioma,
        probabilidade_media_efeitos_fixos = as.numeric(pr)
      )
    },
    error = function(e) {
      data.table(
        ano = integer(),
        bioma = character(),
        probabilidade_media_efeitos_fixos = numeric()
      )
    }
  )

  fwrite(
    prob_fixa_bioma,
    file.path(dir_ano, paste0("M1_", ano_atual, "_probabilidade_ajustada_bioma.csv"))
  )

  # ----------------------------------------------------------
  # 4.9 Resultado principal consolidado do ano
  # ----------------------------------------------------------

  resultado_principal <- data.table(
    ano = ano_atual,
    status = "AJUSTADO",
    formula = paste(deparse(formula_ano), collapse = ""),
    n_registros_originais = n_original_ano,
    n_registros_excluidos = n_removidas_ano,
    n_observacoes = n_obs,
    n_biomas = n_biomas,
    n_TARGETID = n_pontos,
    n_interpretes = n_interpretes,
    n_concordancias = sum(dados_ano$acerto),
    n_discordancias = sum(dados_ano$acerto == 0L),
    concordancia_bruta = concordancia_bruta,
    concordancia_ponderada = concordancia_ponderada,
    soma_pesos_norm = peso_total,
    media_anual_peso_amostral = if (usar_pesos) media_anual_peso_amostral else NA_real_,
    peso_amostral_minimo = if (usar_pesos) min(dados_ano$peso_amostral) else NA_real_,
    peso_amostral_mediano = if (usar_pesos) median(dados_ano$peso_amostral) else NA_real_,
    peso_amostral_maximo = if (usar_pesos) max(dados_ano$peso_amostral) else NA_real_,
    peso_norm_minimo = if (usar_pesos) min(dados_ano$peso_norm) else NA_real_,
    peso_norm_mediano = if (usar_pesos) median(dados_ano$peso_norm) else NA_real_,
    peso_norm_maximo = if (usar_pesos) max(dados_ano$peso_norm) else NA_real_,
    usar_pesos = usar_pesos,
    AIC = AIC_modelo,
    BIC = BIC_modelo,
    logLik = logLik_modelo,
    n_parametros = n_parametros,
    codigo_convergencia = codigo_convergencia,
    mensagem_otimizador = mensagem_otimizador,
    Hessiana_positiva_definida = hessiana_pd,
    tempo_ajuste_segundos = tempo_ajuste_segundos,
    variancia_TARGETID = var_TARGETID,
    variancia_interprete = var_interprete,
    ICC_TARGETID_aproximado = icc_TARGETID,
    ICC_interprete_aproximado = icc_interprete
  )

  fwrite(
    resultado_principal,
    arquivo_resultado_principal(ano_atual)
  )

  # Salvar registro detalhado da execucao.
  fwrite(
    data.table(
      item = c(
        "arquivo_entrada",
        "ano",
        "formula",
        "usar_pesos",
        "numero_observacoes",
        "numero_TARGETID",
        "numero_interpretes",
        "numero_biomas",
        "codigo_convergencia",
        "mensagem_otimizador",
        "hessiana_positiva_definida",
        "tempo_ajuste_segundos",
        "modelo_salvo"
      ),
      valor = as.character(c(
        normalizePath(arq_entrada_ano, winslash = "/", mustWork = FALSE),
        ano_atual,
        paste(deparse(formula_ano), collapse = ""),
        usar_pesos,
        n_obs,
        n_pontos,
        n_interpretes,
        n_biomas,
        codigo_convergencia,
        mensagem_otimizador,
        hessiana_pd,
        tempo_ajuste_segundos,
        arquivo_modelo(ano_atual)
      ))
    ),
    file.path(dir_ano, paste0("M1_", ano_atual, "_registro_execucao.csv"))
  )

  salvar_status(
    ano_atual,
    if (identical(as.integer(codigo_convergencia), 0L) &&
        isTRUE(hessiana_pd)) {
      "CONCLUIDO_CON_DIAGNOSTICOS_OK"
    } else {
      "CONCLUIDO_MAS_REVISAR_DIAGNOSTICOS"
    },
    mensagem_otimizador
  )

  cat("\nModelo salvo: ", arquivo_modelo(ano_atual), "\n", sep = "")
  cat("Convergencia: ", codigo_convergencia, "\n", sep = "")
  cat("Hessiana positiva definida: ", hessiana_pd, "\n", sep = "")
  cat("AIC: ", AIC_modelo, " | BIC: ", BIC_modelo, "\n", sep = "")
  cat("Variancia TARGETID: ", var_TARGETID, "\n", sep = "")
  cat("Variancia interprete: ", var_interprete, "\n", sep = "")

  # Guardar apenas uma linha-resumo em memoria.
  resumos_anuais[[as.character(ano_atual)]] <- resultado_principal

  # Opcional: salvar a base anual limpa para auditoria.
  if (salvar_base_anual) {
    saveRDS(
      dados_ano,
      file.path(dir_ano, paste0("M1_", ano_atual, "_dados_utilizados.rds")),
      compress = FALSE
    )
  }

  # ----------------------------------------------------------
  # 4.10 Liberar memoria antes do proximo ano
  # ----------------------------------------------------------

  objetos_liberar <- c(
    "dados_ano",
    "modelo_ano",
    "beta",
    "vc_beta",
    "se_beta",
    "z_beta",
    "p_beta",
    "efeitos_fixos",
    "vc",
    "componentes",
    "componentes_variancia",
    "resultado_principal",
    "diagnostico_bioma",
    "diagnostico_interprete",
    "diagnostico_ponto",
    "distribuicao_n_avaliacoes",
    "prob_fixa_bioma",
    "nd",
    "pr",
    "argumentos_modelo",
    "formula_ano",
    "termos_fixos",
    "termos_aleatorios",
    "termos_modelo"
  )

  rm(list = intersect(objetos_liberar, ls()))
  invisible(gc())

  cat("Memoria liberada. Proximo ano...\n")
}


# ============================================================
# 5. CONSOLIDAR RESULTADOS FUNDAMENTAIS
# ============================================================

cat("\n[ETAPA 3/3] Consolidando resultados anuais...\n")

arquivos_principais <- unlist(
  lapply(
    anos_modelos,
    function(a) {
      arq <- arquivo_resultado_principal(a)
      if (file.exists(arq)) arq else character(0)
    }
  ),
  use.names = FALSE
)

if (length(arquivos_principais)) {

  resultados_consolidados <- rbindlist(
    lapply(
      arquivos_principais,
      function(arq) {
        tryCatch(
          fread(arq, showProgress = FALSE),
          error = function(e) NULL
        )
      }
    ),
    fill = TRUE,
    use.names = TRUE
  )

  if (nrow(resultados_consolidados)) {
    setorder(resultados_consolidados, ano)

    fwrite(
      resultados_consolidados,
      file.path(pasta_saida, "M1_resultados_principais_1985_2024.csv")
    )
  }

} else {
  resultados_consolidados <- data.table()
}

# Consolidar coeficientes fixos e componentes de variancia.
arquivos_fixos <- unlist(
  lapply(
    anos_modelos,
    function(a) {
      arq <- file.path(
        pasta_ano(a),
        paste0("M1_", a, "_efeitos_fixos.csv")
      )
      if (file.exists(arq)) arq else character(0)
    }
  ),
  use.names = FALSE
)

if (length(arquivos_fixos)) {
  fixos_consolidados <- rbindlist(
    lapply(arquivos_fixos, fread),
    fill = TRUE
  )
  fwrite(
    fixos_consolidados,
    file.path(pasta_saida, "M1_efeitos_fixos_1985_2024.csv")
  )
  rm(fixos_consolidados)
}

arquivos_variancias <- unlist(
  lapply(
    anos_modelos,
    function(a) {
      arq <- file.path(
        pasta_ano(a),
        paste0("M1_", a, "_componentes_variancia.csv")
      )
      if (file.exists(arq)) arq else character(0)
    }
  ),
  use.names = FALSE
)

if (length(arquivos_variancias)) {
  variancias_consolidadas <- rbindlist(
    lapply(arquivos_variancias, fread),
    fill = TRUE
  )
  fwrite(
    variancias_consolidadas,
    file.path(pasta_saida, "M1_componentes_variancia_1985_2024.csv")
  )
  rm(variancias_consolidadas)
}

# Consolidar parametros de normalizacao anual.
arquivos_normalizacao <- unlist(
  lapply(
    anos_modelos,
    function(a) {
      arq <- file.path(
        pasta_ano(a),
        paste0("M1_", a, "_parametros_normalizacao_pesos.csv")
      )
      if (file.exists(arq)) arq else character(0)
    }
  ),
  use.names = FALSE
)

if (length(arquivos_normalizacao)) {
  normalizacao_consolidada <- rbindlist(
    lapply(arquivos_normalizacao, fread),
    fill = TRUE
  )
  setorder(normalizacao_consolidada, ano)
  fwrite(
    normalizacao_consolidada,
    file.path(pasta_saida, "M1_parametros_normalizacao_pesos_1985_2024.csv")
  )
}

# Status de todos os anos.
status_geral <- rbindlist(
  lapply(
    anos_modelos,
    function(a) {
      arq <- file.path(
        pasta_ano(a),
        paste0("M1_", a, "_status.csv")
      )
      if (file.exists(arq)) fread(arq) else {
        data.table(
          ano = a,
          status = "NAO_PROCESSADO",
          mensagem = "",
          data_hora = NA_character_
        )
      }
    }
  ),
  fill = TRUE
)

setorder(status_geral, ano)

fwrite(
  status_geral,
  file.path(pasta_saida, "M1_status_anos_1985_2024.csv")
)

cat("\n============================================================\n")
cat("PROCESSAMENTO ANUAL FINALIZADO\n")
cat("============================================================\n")

if (nrow(resultados_consolidados)) {
  print(
    resultados_consolidados[
      ,
      .(
        ano,
        status,
        n_observacoes,
        concordancia_bruta,
        concordancia_ponderada,
        AIC,
        BIC,
        codigo_convergencia,
        Hessiana_positiva_definida
      )
    ]
  )
}

cat("\nArquivos principais:\n")
cat("- M1_resultados_principais_1985_2024.csv\n")
cat("- M1_efeitos_fixos_1985_2024.csv\n")
cat("- M1_componentes_variancia_1985_2024.csv\n")
cat("- M1_status_anos_1985_2024.csv\n")
cat("\nModelos individuais: pasta ano_1985, ..., ano_2024.\n")
cat("Bases anuais de entrada: ", diretorio_bases_anuais, "\n", sep = "")
cat("Saida: ", pasta_saida, "\n", sep = "")

cat("\nNOTAS METODOLOGICAS\n")
cat("- Cada ano foi ajustado por um modelo independente.\n")
cat("- O ano nao aparece como efeito fixo nos modelos anuais.\n")
cat("- Bioma e efeito fixo, quando ha mais de um bioma no ano.\n")
cat("- TARGETID e interprete sao efeitos aleatorios.\n")
cat("- TARGETID:ano nao foi incluido, pois em um unico ano\n")
cat("  seria redundante com o agrupamento TARGETID.\n")
cat("- Os pesos no glmmTMB nao substituem a inferencia do desenho.\n")
cat("- A incerteza amostral deve ser avaliada separadamente.\n")
cat("============================================================\n")
