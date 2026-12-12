# =====================================================================
# INCERTEZA DOS GLMM ANUAIS L1: AMOSTRAGEM E INTERPRETES - V6 OTIMIZADA
# Periodo: 1985-2024
#
# Modelo de referencia (ja ajustado em etapa anterior):
#   acerto ~ bioma + (1 | TARGETID) + (1 | interprete)
#
# Objetivos:
#   1. Estimar concordancia marginal geral e por bioma;
#   2. quantificar incerteza associada ao desenho amostral;
#   3. quantificar incerteza associada ao conjunto de interpretes;
#   4. estimar a incerteza conjunta das duas fontes.
#
# ESTRATEGIA:
#   A) Amostragem: bootstrap de desenho com strata de variancia.
#      Estratos originais com n_h >= 2 permanecem separados.
#      Estratos singleton nao censitarios sao agrupados por classe de
#      declividade, sem condicionar ao bioma. Se persistir singleton,
#      agrupam-se ao grupo com declividade mais proxima. Bioma e dominio
#      de estimacao, nao estrato do desenho. Pesos originais sao mantidos.
#      A FPC do estrato agrupado e uma aproximacao (collapsed strata).
#   B) Interpretes: Bayesian/multiplier cluster bootstrap.
#      Um multiplicador Exp(1) e sorteado por interprete e aplicado
#      a todas as suas avaliacoes. Dentro de cada TARGETID, os pesos
#      sao renormalizados para preservar o peso total do ponto.
#   C) Conjunta: combina os pesos replicados dos pontos com os
#      multiplicadores dos interpretes.
#
# IMPORTANTE:
#   - A unidade amostral e TARGETID, nunca a linha individual.
#   - A unidade de reamostragem dos interpretes e o profissional.
#   - O procedimento de interpretes e model-based/empirico e pressupoe
#     que os interpretes observados representem uma amostra intercambiavel
#     da populacao de profissionais de interesse.
#   - O bootstrap amostral pressupoe selecao aleatoria simples sem
#     reposicao dentro dos estratos originais. O colapso de estratos
#     singleton e uma aproximacao para estimar variancia, nao altera
#     os estratos originais nem os pesos pontuais.
#   - Como os estratos colapsados podem reunir unidades com diferentes
#     probabilidades de inclusao, a FPC agrupada deve ser tratada como
#     aproximacao e submetida a analise de sensibilidade/simulacao.
#   - A incerteza conjunta e a referencia para a incerteza total.
#     Nao somar mecanicamente as variancias isoladas.
#   - Os pesos usados no GLMM sao pesos de verossimilhanca (prior weights);
#     nao transformam o glmmTMB em um estimador survey completo.
#   - Concordancia com MapBiomas nao equivale a acuracia perante verdade
#     de campo independente.
#   - A estimativa de variancia com estratos colapsados e aproximada;
#     interpretar os ICs com essa ressalva metodologica.
# =====================================================================

# V6: preserva integralmente a metodologia estatistica da V5. As melhorias
# sao operacionais: deteccao de hardware, paralelizacao das tarefas GLMM,
# controle de threads internas, gravacao centralizada e retomada por tarefa.
# =====================================================================
# 0. CONFIGURACOES
# =====================================================================

`%||%` <- function(x, y) {
  if (is.null(x) || length(x) == 0L) y else x
}

# Ajustar para a estrutura local do projeto.
diretorio_dados <- "D:/LUIS_RODRIGO_quarentena/LAPIG/Tese_ANA_PAULA/capitulo3/dados"

diretorio_bases_anuais <- file.path(
  diretorio_dados,
  "bases_com_pesos_ajustados"
)

prefixo_arquivo_anual <- "dados_l1_pesos_"
sufixo_arquivo_anual <- ".csv"

# Totais populacionais por estrato, usados para a correcao de populacao finita.
arquivo_totais_estratos <- file.path(
  diretorio_dados,
  "dados_originais",
  "totais_estratos_nasadem.csv"
)

# Pasta criada pelo script que ajustou os GLMM anuais.
pasta_modelos_base <- file.path(
  diretorio_dados,
  "modelos_binomiais",
  "anuais_1985_2024",
  "M1_GLMM_L1"
)

pasta_saida <- file.path(
  diretorio_dados,
  "modelos_binomiais",
  "anuais_1985_2024",
  "M1_GLMM_L1_incerteza"
)

# EXECUCAO PILOTO: comecar por 1985. Depois da validacao, alterar para 1985:2024.
anos_modelos <- 1985L

# Colunas da base anual.
col_classe_interprete <- "classe"
col_classe_mapa <- "classe_mapa"
col_interprete <- "interprete"
col_ponto <- "TARGETID"
col_ano <- "ano"
col_bioma <- "bioma"
col_peso <- "peso_amostral"
col_estrato <- "strata_id"

# Numero de replicacoes no piloto. Depois de validar estabilidade e tempo,
# aumentar para 200-500 na analise definitiva.
B <- 300L

# Simulacoes Monte Carlo para integrar os efeitos aleatorios.
# Os mesmos numeros aleatorios padronizados sao usados nas replicacoes
# (common random numbers), reduzindo ruido numerico na comparacao.
M_MC <- 10000L

semente <- 20261127L
iter_max <- 2000L
eval_max <- 2000L

# Tolerancia para verificar constancia dos pesos de ponto dentro dos
# estratos originais. Ajuste se houver arredondamentos nos pesos.
tolerancia_peso <- 1e-5

# Coluna de declividade deve estar no sufixo de strata_id: CODIGO_D1,...,D6.
# O agrupamento abaixo e usado somente para estimar a variancia amostral.
colapsar_singletons <- TRUE

# TRUE: pula replicacoes que ja estao registradas no CSV de saida.
retomar_replicacoes <- TRUE

# TRUE: tenta continuar os demais anos se um ano falhar.
continuar_anos_com_erro <- TRUE

# OTIMIZACAO COMPUTACIONAL (sem alterar a metodologia estatistica)
# "automatico": detecta CPU/RAM e limita processos para preservar memoria.
# "manual": utiliza n_processos_manual.
modo_processamento <- "automatico"
n_processos_manual <- 2L
max_processos <- 12L
ram_reserva_gb <- 4          # RAM que deve permanecer livre para Windows/outros programas
ram_por_worker_gb <- 6       # estimativa conservadora por processo GLMM; calibrar no piloto

# =====================================================================
# 1. PACOTES E DIRETORIOS
# =====================================================================

pacotes <- c("data.table", "glmmTMB", "survey")
faltantes <- pacotes[
  !vapply(pacotes, requireNamespace, logical(1), quietly = TRUE)
]
if (length(faltantes)) {
  stop("Instale os pacotes: ", paste(faltantes, collapse = ", "))
}

suppressPackageStartupMessages({
  library(data.table)
  library(glmmTMB)
  library(survey)
})

if (!dir.exists(diretorio_bases_anuais)) {
  stop("Diretorio das bases anuais nao encontrado: ", diretorio_bases_anuais)
}
if (!dir.exists(pasta_modelos_base)) {
  stop("Diretorio dos modelos de referencia nao encontrado: ", pasta_modelos_base)
}
dir.create(pasta_saida, recursive = TRUE, showWarnings = FALSE)

# A reproducibilidade das replicacoes amostrais depende de reiniciar
# a semente antes de gerar os pesos replicados de cada ano.

# =====================================================================
# 2. FUNCOES AUXILIARES
# =====================================================================

# Detecta CPU e memoria no Windows 10/11. Se a RAM nao puder ser lida,
# a execucao automatica assume apenas um processo para evitar sobrecarga.
identificar_hardware <- function() {
  nucleos_fisicos <- parallel::detectCores(logical = FALSE)
  nucleos_logicos <- parallel::detectCores(logical = TRUE)
  if (is.na(nucleos_fisicos)) nucleos_fisicos <- 1L
  if (is.na(nucleos_logicos)) nucleos_logicos <- nucleos_fisicos

  ram_total <- NA_real_
  ram_livre <- NA_real_
  if (.Platform$OS.type == "windows") {
    ps <- paste0(
      "$os=Get-CimInstance Win32_OperatingSystem;",
      "$cs=Get-CimInstance Win32_ComputerSystem;",
      "$t=[math]::Round($cs.TotalPhysicalMemory/1GB,2);",
      "$f=[math]::Round($os.FreePhysicalMemory/1MB,2);",
      "Write-Output ($t.ToString('InvariantCulture')+';'+$f.ToString('InvariantCulture'))"
    )
    z <- tryCatch(system2("powershell.exe",
      c("-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", shQuote(ps)),
      stdout = TRUE, stderr = FALSE), error = function(e) character())
    if (length(z)) {
      v <- strsplit(z[1L], ";", fixed = TRUE)[[1L]]
      if (length(v) == 2L) {
        ram_total <- suppressWarnings(as.numeric(v[1L]))
        ram_livre <- suppressWarnings(as.numeric(v[2L]))
      }
    }
  }
  list(nucleos_fisicos = as.integer(nucleos_fisicos),
       nucleos_logicos = as.integer(nucleos_logicos),
       ram_total_gb = ram_total, ram_livre_gb = ram_livre)
}

hardware <- identificar_hardware()
if (identical(modo_processamento, "manual")) {
  n_workers <- max(1L, as.integer(n_processos_manual))
} else if (identical(modo_processamento, "automatico")) {
  limite_cpu <- max(1L, hardware$nucleos_fisicos - 1L)
  if (is.finite(hardware$ram_livre_gb)) {
    limite_ram <- floor((hardware$ram_livre_gb - ram_reserva_gb) / ram_por_worker_gb)
    n_workers <- max(1L, min(limite_cpu, max_processos, limite_ram))
  } else {
    n_workers <- 1L
  }
} else {
  stop("modo_processamento deve ser 'automatico' ou 'manual'.")
}

# Evita oversubscription: cada processo GLMM/BLAS trabalha com uma thread.
Sys.setenv(OMP_NUM_THREADS = "1", OPENBLAS_NUM_THREADS = "1",
           MKL_NUM_THREADS = "1", BLAS_NUM_THREADS = "1",
           VECLIB_MAXIMUM_THREADS = "1")
if (requireNamespace("data.table", quietly = TRUE)) data.table::setDTthreads(1L)

cat("\n========== RECURSOS COMPUTACIONAIS ==========\n")
cat("Nucleos fisicos:", hardware$nucleos_fisicos, "\n")
cat("Processadores logicos:", hardware$nucleos_logicos, "\n")
cat("RAM total (GB):", hardware$ram_total_gb, "\n")
cat("RAM livre no inicio (GB):", hardware$ram_livre_gb, "\n")
cat("Modo:", modo_processamento, " | Processos simultaneos:", n_workers, "\n")
cat("RAM reservada (GB):", ram_reserva_gb,
    " | Estimativa por worker (GB):", ram_por_worker_gb, "\n")
cat("=============================================\n\n")

arquivo_ano <- function(ano) {
  file.path(
    diretorio_bases_anuais,
    paste0(prefixo_arquivo_anual, ano, sufixo_arquivo_anual)
  )
}

pasta_ano_modelo <- function(ano) {
  file.path(pasta_modelos_base, paste0("ano_", ano))
}

arquivo_modelo <- function(ano) {
  file.path(
    pasta_ano_modelo(ano),
    paste0("M1_", ano, "_modelo_glmmTMB.rds")
  )
}

pasta_ano_saida <- function(ano) {
  file.path(pasta_saida, paste0("ano_", ano))
}

extrair_variancia <- function(modelo, grupo) {
  vc <- tryCatch(VarCorr(modelo)$cond, error = function(e) NULL)
  if (is.null(vc) || is.null(vc[[grupo]])) return(0)
  z <- as.matrix(vc[[grupo]])
  if (!length(z) || !is.finite(z[1L, 1L])) return(0)
  max(0, as.numeric(z[1L, 1L]))
}

validar_ajuste <- function(modelo) {
  conv <- tryCatch(modelo$fit$convergence, error = function(e) NA_integer_)
  pdh <- tryCatch(isTRUE(modelo$sdr$pdHess), error = function(e) FALSE)
  isTRUE(conv == 0L) && pdh
}

# Estimativa marginal por bioma. O preditor linear e calculado diretamente
# pela matriz dos efeitos fixos, sem predict(). Isso evita que o glmmTMB
# tente reavaliar o vetor de pesos da replicacao em newdata.
prever_marginal <- function(modelo, biomas, z_ponto, z_interprete,
                            pesos_bioma) {
  beta <- glmmTMB::fixef(modelo)$cond
  if (!length(beta) || any(!is.finite(beta))) {
    stop("Coeficientes fixos ausentes ou nao finitos.")
  }

  mf <- model.frame(modelo)
  if ("bioma" %in% names(mf)) {
    niveis_bioma <- if (is.factor(mf$bioma)) levels(mf$bioma) else unique(as.character(mf$bioma))
    grid <- data.frame(
      bioma = factor(biomas, levels = niveis_bioma)
    )
    if (anyNA(grid$bioma)) {
      stop("Ha bioma na grade que nao aparece nos niveis do modelo.")
    }
    contr <- attr(mf$bioma, "contrasts")
    X <- if (!is.null(contr)) {
      model.matrix(~ bioma, data = grid, contrasts.arg = list(bioma = contr))
    } else {
      model.matrix(~ bioma, data = grid)
    }
  } else {
    X <- matrix(1, nrow = length(biomas), ncol = 1L,
                dimnames = list(NULL, "(Intercept)"))
  }

  if (!all(names(beta) %in% colnames(X))) {
    stop("Coeficientes fixos nao correspondem a matriz de planejamento: ",
         paste(names(beta), collapse = ", "), " versus ",
         paste(colnames(X), collapse = ", "))
  }
  X <- X[, names(beta), drop = FALSE]
  eta <- as.numeric(X %*% beta)

  var_ponto <- extrair_variancia(modelo, "TARGETID")
  var_interprete <- extrair_variancia(modelo, "interprete")

  p_b <- vapply(seq_along(eta), function(k) {
    mean(plogis(
      eta[k] + sqrt(var_ponto) * z_ponto +
        sqrt(var_interprete) * z_interprete
    ))
  }, numeric(1))

  names(p_b) <- biomas
  w <- as.numeric(pesos_bioma[biomas])
  if (length(w) != length(biomas) || any(!is.finite(w)) ||
      any(w <= 0) || sum(w) <= 0) {
    stop("Pesos populacionais por bioma invalidos na replicacao.")
  }

  out <- data.table(estimando = "bioma", bioma = biomas,
                    estimativa = as.numeric(p_b))
  out_geral <- data.table(estimando = "geral", bioma = "TODOS",
                          estimativa = sum(p_b * w) / sum(w))
  rbind(out_geral, out)
}

# Construcao de estratos de variancia sem alterar strata_id original.
# IMPORTANTE: bioma e dominio de estimacao, NAO faz parte do desenho
# amostral. Portanto, o colapso de estratos singleton nao e condicionado
# ao bioma e pode reunir unidades de diferentes biomas.
# 1) Estratos n_h >= 2 permanecem separados.
# 2) Singletons nao censitarios sao agrupados pela classe de declividade.
# 3) Se algum grupo continuar singleton, ele e unido ao grupo com
#    declividade mais proxima, sem restricao por bioma.
construir_estratos_variancia <- function(resumo, pontos) {
  mapa <- copy(resumo)
  mapa[, declividade := sub("^.*_(D[1-6])$", "\\1", estrato_id)]
  if (any(!grepl("^D[1-6]$", mapa$declividade))) {
    stop("Nao foi possivel extrair D1-D6 de todos os strata_id.")
  }
  mapa[, nivel_declividade := as.integer(sub("D", "", declividade))]

  # Nao associar estrato a bioma: um estrato amostral pode conter
  # pixels de varios biomas, pois bioma e dominio de estimacao.
  if (anyDuplicated(mapa$estrato_id)) {
    stop("resumo deve conter uma unica linha por estrato_id.")
  }

  mapa[, strata_variancia := estrato_id]
  sing <- mapa[n_h == 1L & N_h > 1]
  if (nrow(sing)) {
    sing[, grupo_inicial := paste0("COLL_", declividade)]
    mapa[sing, on = "estrato_id", strata_variancia := i.grupo_inicial]
  }

  # Verificar grupos singleton apos o primeiro agrupamento.
  cont <- mapa[, .(n_grupo = sum(n_h)), by = strata_variancia]
  singleton_grupos <- cont[n_grupo == 1L, strata_variancia]
  if (length(singleton_grupos)) {
    for (g in singleton_grupos) {
      n_atual <- mapa[strata_variancia == g, sum(n_h)]
      if (!length(n_atual) || n_atual >= 2L) next

      linha <- mapa[strata_variancia == g][1L]
      candidatos <- mapa[strata_variancia != g,
                          .(n_grupo = sum(n_h)), by = strata_variancia][n_grupo >= 2L]
      if (!nrow(candidatos)) {
        stop("Nao ha grupo com pelo menos duas unidades amostrais para agrupar singleton: ", g)
      }
      candidatos[, distancia := vapply(strata_variancia, function(z) {
        niveis_grupo <- mapa[strata_variancia == z, unique(nivel_declividade)]
        min(abs(niveis_grupo - linha$nivel_declividade))
      }, numeric(1))]
      setorder(candidatos, distancia, -n_grupo, strata_variancia)
      destino <- candidatos$strata_variancia[1L]
      mapa[strata_variancia == g, strata_variancia := destino]
    }
  }

  # Estratos censitarios (n_h = N_h = 1) podem permanecer singleton,
  # pois sua FPC e 1 e nao ha variancia amostral dentro desse estrato.
  final <- mapa[, .(n_boot = sum(n_h), N_boot = sum(N_h)), by = strata_variancia]
  if (any(final$n_boot < 2L & final$N_boot > 1)) {
    stop("Persistem estratos nao censitarios de variancia com menos de duas unidades amostrais.")
  }
  if (any(final$N_boot < final$n_boot) || any(!is.finite(final$N_boot)) ||
      any(final$N_boot <= 0)) {
    stop("Totais populacionais invalidos nos estratos de variancia.")
  }
  final[, fpc_fraction := n_boot / N_boot]
  if (any(final$fpc_fraction <= 0 | final$fpc_fraction > 1)) {
    stop("FPC invalida nos estratos de variancia.")
  }
  list(mapa = mapa[, .(estrato_id, strata_variancia)], diagnostico = final)
}

# Ajusta novamente o GLMM usando pesos de uma replicacao.
ajustar_replicacao <- function(dados, formula_modelo, pesos_rep) {
  d <- copy(dados)
  d[, peso_rep := as.numeric(pesos_rep)]
  d <- d[is.finite(peso_rep) & peso_rep > 0]

  if (nrow(d) < 10L || uniqueN(d$acerto) < 2L) {
    return(list(modelo = NULL, erro = "Poucas observacoes ou resposta sem variacao."))
  }

  d[, bioma := droplevels(bioma)]
  d[, TARGETID := droplevels(TARGETID)]
  d[, interprete := droplevels(interprete)]

  fit <- tryCatch(
    glmmTMB(
      formula = formula_modelo,
      family = binomial(link = "logit"),
      data = d,
      weights = peso_rep,
      control = glmmTMBControl(
        optCtrl = list(iter.max = iter_max, eval.max = eval_max)
      )
    ),
    error = function(e) e
  )

  if (inherits(fit, "error")) {
    return(list(modelo = NULL, erro = conditionMessage(fit)))
  }

  if (!validar_ajuste(fit)) {
    return(list(modelo = fit, erro = "Modelo sem convergencia adequada ou Hessiana nao positiva definida."))
  }

  list(modelo = fit, erro = NULL)
}

salvar_linhas <- function(x, arquivo) {
  if (file.exists(arquivo)) {
    fwrite(x, arquivo, append = TRUE)
  } else {
    fwrite(x, arquivo)
  }
}

resumir_replicacoes <- function(arquivo_rep, arquivo_base, arquivo_resumo, ano) {
  if (!file.exists(arquivo_rep) || !file.exists(arquivo_base)) return(invisible(NULL))

  reps <- fread(arquivo_rep)
  base <- fread(arquivo_base)
  base <- base[, .(estimando, bioma, estimativa_base = estimativa)]

  resumo <- reps[, {
    ok <- convergiu == TRUE & is.finite(estimativa)
    x <- estimativa[ok]
    list(
      n_replicas_processadas = uniqueN(replicacao),
      n_replicas_validas = length(x),
      n_replicas_com_falha = sum(!ok),
      media_bootstrap = if (length(x)) mean(x) else NA_real_,
      variancia_bootstrap = if (length(x) > 1L) var(x) else NA_real_,
      erro_padrao_bootstrap = if (length(x) > 1L) sd(x) else NA_real_,
      IC95_inferior_percentil = if (length(x) > 0L) {
        as.numeric(quantile(x, 0.025, na.rm = TRUE, names = FALSE))
      } else NA_real_,
      IC95_superior_percentil = if (length(x) > 0L) {
        as.numeric(quantile(x, 0.975, na.rm = TRUE, names = FALSE))
      } else NA_real_
    )
  }, by = .(fonte, estimando, bioma)]

  resumo <- merge(resumo, base,
                  by = c("estimando", "bioma"), all = TRUE)
  resumo[, ano := as.integer(ano)]
  setcolorder(resumo, c(
    "ano", "fonte", "estimando", "bioma", "estimativa_base",
    "media_bootstrap", "variancia_bootstrap", "erro_padrao_bootstrap",
    "IC95_inferior_percentil", "IC95_superior_percentil",
    "n_replicas_processadas", "n_replicas_validas", "n_replicas_com_falha"
  ))
  fwrite(resumo, arquivo_resumo)
  invisible(resumo)
}

# Uma tarefa equivale a uma combinacao (replicacao, fonte). Os workers
# recebem a base e os objetos comuns uma unica vez via clusterExport.
processar_tarefa_worker <- function(tarefa) {
  b <- as.integer(tarefa$replicacao)
  fonte_atual <- as.character(tarefa$fonte)
  n_linhas_saida <- length(biomas) + 1L
  chave_saida <- data.table(
    fonte = fonte_atual, replicacao = b,
    estimando = c("geral", rep("bioma", length(biomas))),
    bioma = c("TODOS", biomas)
  )
  tryCatch({
    set.seed(semente + as.integer(ano_atual) * 10000L + b)
    mult_interprete <- rexp(length(interpretes), rate = 1)
    mult_interprete <- mult_interprete / mean(mult_interprete)

    peso_ponto_rep <- as.numeric(matriz_pesos_pontos[, b])
    peso_ponto_rep[!is.finite(peso_ponto_rep) | peso_ponto_rep < 0] <- 0

    tmp_bioma <- data.table(bioma = pontos$bioma, peso = peso_ponto_rep)
    pb_rep <- tmp_bioma[, .(peso = sum(peso)), by = bioma]
    pesos_bioma_rep <- setNames(pb_rep$peso, pb_rep$bioma)

    share_interprete <- share_base * mult_interprete[id_interprete_linha]
    soma_share <- ave(share_interprete, idx_ponto, FUN = sum)
    share_interprete <- share_interprete / soma_share

    pesos_rep <- switch(
      fonte_atual,
      amostragem = peso_ponto_rep[idx_ponto] * share_base,
      interpretes = pontos$peso_ponto[idx_ponto] * share_interprete,
      conjunta = peso_ponto_rep[idx_ponto] * share_interprete
    )
    pesos_bioma_fonte <- if (fonte_atual == "interpretes") {
      pesos_bioma_base
    } else {
      pesos_bioma_rep
    }

    if (any(!is.finite(pesos_bioma_fonte[biomas])) ||
        any(pesos_bioma_fonte[biomas] <= 0)) {
      chave_saida[, `:=`(estimativa = NA_real_, convergiu = FALSE,
                         mensagem = "Pelo menos um bioma sem peso na replicacao relevante.")]
      return(chave_saida)
    }

    fit_rep <- ajustar_replicacao(dados, formula_modelo, pesos_rep)
    if (is.null(fit_rep$modelo) || !is.null(fit_rep$erro)) {
      chave_saida[, `:=`(estimativa = NA_real_, convergiu = FALSE,
                         mensagem = if (is.null(fit_rep$erro)) "Falha nao especificada no ajuste." else fit_rep$erro)]
      return(chave_saida)
    }

    pred <- prever_marginal(
      fit_rep$modelo, biomas, z_ponto, z_interprete, pesos_bioma_fonte
    )
    out <- merge(chave_saida[, .(fonte, replicacao, estimando, bioma)],
                 pred, by = c("estimando", "bioma"), all.x = TRUE, sort = FALSE)
    out[, `:=`(convergiu = is.finite(estimativa),
               mensagem = ifelse(is.finite(estimativa), "", "Estimativa nao finita."))]
    setcolorder(out, c("fonte", "replicacao", "estimando", "bioma",
                       "estimativa", "convergiu", "mensagem"))
    out
  }, error = function(e) {
    chave_saida[, `:=`(estimativa = NA_real_, convergiu = FALSE,
                       mensagem = conditionMessage(e))]
    chave_saida
  })
}

# =====================================================================
# 3. PROCESSAMENTO ANUAL
# =====================================================================

for (ano_atual in anos_modelos) {

  cat("\n============================================================\n")
  cat("INCERTEZA: ANO ", ano_atual, "\n", sep = "")
  cat("============================================================\n")

  dir_out <- pasta_ano_saida(ano_atual)
  dir.create(dir_out, recursive = TRUE, showWarnings = FALSE)

  arq_dados <- arquivo_ano(ano_atual)
  arq_modelo <- arquivo_modelo(ano_atual)

  if (!file.exists(arq_dados) || !file.exists(arq_modelo)) {
    msg <- paste(
      "Base anual ou modelo de referencia ausente.",
      "Base:", file.exists(arq_dados),
      "Modelo:", file.exists(arq_modelo)
    )
    fwrite(data.table(ano = ano_atual, status = "ARQUIVO_AUSENTE", mensagem = msg),
           file.path(dir_out, paste0("M1_", ano_atual, "_status.csv")))
    cat(msg, "\n")
    next
  }

  # ---------------------------------------------------------------
  # 3.1 Carregar modelo de referencia e reconstruir base limpa
  # ---------------------------------------------------------------

  modelo_base <- tryCatch(readRDS(arq_modelo), error = function(e) e)
  if (inherits(modelo_base, "error")) {
    msg <- conditionMessage(modelo_base)
    cat("Erro ao carregar modelo: ", msg, "\n", sep = "")
    if (!continuar_anos_com_erro) stop(msg)
    next
  }

  dados <- fread(
    arq_dados,
    encoding = "UTF-8",
    na.strings = c("", "NA", "NaN", "NULL"),
    showProgress = TRUE
  )

  necessarias <- c(
    col_classe_interprete, col_classe_mapa, col_interprete,
    col_ponto, col_ano, col_bioma, col_peso, col_estrato
  )
  ausentes <- setdiff(necessarias, names(dados))
  if (length(ausentes)) {
    stop("Colunas ausentes em ", ano_atual, ": ", paste(ausentes, collapse = ", "))
  }

  dados[, classe_individual := trimws(as.character(get(col_classe_interprete)))]
  dados[, classe_referencia := trimws(as.character(get(col_classe_mapa)))]
  dados[, interprete_id := trimws(as.character(get(col_interprete)))]
  dados[, ponto_id := trimws(as.character(get(col_ponto)))]
  dados[, bioma_id := trimws(as.character(get(col_bioma)))]
  dados[, ano_num := suppressWarnings(as.numeric(as.character(get(col_ano))))]
  dados[, estrato_id := trimws(as.character(get(col_estrato)))]
  dados[, peso_amostral := suppressWarnings(as.numeric(as.character(get(col_peso))))]

  ok <- !is.na(dados$classe_individual) & nzchar(dados$classe_individual) &
    !is.na(dados$classe_referencia) & nzchar(dados$classe_referencia) &
    !is.na(dados$interprete_id) & nzchar(dados$interprete_id) &
    !is.na(dados$ponto_id) & nzchar(dados$ponto_id) &
    !is.na(dados$bioma_id) & nzchar(dados$bioma_id) &
    !is.na(dados$estrato_id) & nzchar(dados$estrato_id) &
    !is.na(dados$ano_num) & dados$ano_num == ano_atual &
    is.finite(dados$peso_amostral) & dados$peso_amostral > 0

  dados <- dados[ok]
  rm(ok)

  if (!nrow(dados)) stop("Nenhuma observacao valida em ", ano_atual)

  dados[, acerto := as.integer(classe_individual == classe_referencia)]
  dados[, bioma := factor(bioma_id)]
  dados[, TARGETID := factor(ponto_id)]
  dados[, interprete := factor(interprete_id)]

  n_obs <- nrow(dados)
  n_pontos <- uniqueN(dados$TARGETID)
  n_interpretes <- uniqueN(dados$interprete)
  biomas <- sort(unique(as.character(dados$bioma)))

  if (uniqueN(dados$acerto) < 2L) stop("Resposta acerto sem variacao em ", ano_atual)

  # Confirmar que o numero de observacoes coincide com o modelo salvo.
  n_modelo <- tryCatch(stats::nobs(modelo_base), error = function(e) NA_integer_)
  if (is.finite(n_modelo) && n_modelo != n_obs) {
    stop(
      "Numero de linhas validas (", n_obs,
      ") difere de nobs(modelo) (", n_modelo,
      "). A limpeza da base precisa reproduzir exatamente o modelo original."
    )
  }

  # Verificar identidade e ordem das observacoes, nao apenas nobs().
  mf_base <- tryCatch(model.frame(modelo_base), error = function(e) NULL)
  if (is.null(mf_base)) stop("Nao foi possivel recuperar model.frame do modelo-base.")
  vars_check <- c("acerto", "bioma", "TARGETID", "interprete")
  vars_ausentes_mf <- setdiff(vars_check, names(mf_base))
  if (length(vars_ausentes_mf)) {
    stop("model.frame do modelo-base nao contem: ",
         paste(vars_ausentes_mf, collapse = ", "))
  }
  comparar_coluna <- function(a, b) {
    identical(as.character(a), as.character(b))
  }
  identidade_ok <- nrow(mf_base) == nrow(dados) &&
    comparar_coluna(mf_base$acerto, dados$acerto) &&
    comparar_coluna(mf_base$bioma, dados$bioma) &&
    comparar_coluna(mf_base$TARGETID, dados$TARGETID) &&
    comparar_coluna(mf_base$interprete, dados$interprete)
  if (!identidade_ok) {
    stop("As observacoes/ordem da base reconstruida diferem do model.frame do modelo-base. Nao prosseguir com bootstrap ate reproduzir exatamente a base do ajuste original.")
  }

  formula_modelo <- formula(modelo_base)

  # ---------------------------------------------------------------
  # 3.2 Tabela de pontos e pesos
  # ---------------------------------------------------------------

  pontos <- dados[, .(
    peso_ponto = sum(peso_amostral),
    n_avaliacoes = .N,
    n_biomas = uniqueN(bioma_id),
    n_estratos = uniqueN(estrato_id),
    bioma = first(bioma_id),
    estrato_id = first(estrato_id)
  ), by = .(ponto_id)]

  if (any(pontos$n_biomas != 1L | pontos$n_estratos != 1L)) {
    stop("TARGETID associado a mais de um bioma ou estrato em ", ano_atual)
  }

  # Verificar se o peso do ponto e aproximadamente constante dentro
  # de cada estrato, como esperado para N_h/n_h.
  pontos[, peso_medio_estrato := mean(peso_ponto), by = estrato_id]
  pontos[, desvio_relativo_peso := abs(peso_ponto / peso_medio_estrato - 1)]
  max_desvio <- max(pontos$desvio_relativo_peso, na.rm = TRUE)

  if (!is.finite(max_desvio) || max_desvio > tolerancia_peso) {
    stop(
      "Os pesos agregados por TARGETID nao sao constantes dentro dos estratos. ",
      "O desenho pode nao ser autoponderado dentro de estrato; revisar antes ",
      "de gerar pesos replicados. Desvio relativo maximo = ", signif(max_desvio, 6)
    )
  }

  # Recuperar N_h diretamente dos totais populacionais originais.
  # A estrutura de strata_id e, por exemplo, CODIGO_D1, em que CODIGO
  # identifica a linha da tabela e D1-D6 identifica a coluna de dominio.
  if (!file.exists(arquivo_totais_estratos)) {
    stop("Arquivo de totais populacionais nao encontrado: ", arquivo_totais_estratos)
  }
  totais_h <- fread(arquivo_totais_estratos)
  if (!all(c("codigo", paste0("D", 1:6)) %in% names(totais_h))) {
    stop("A tabela de totais precisa conter 'codigo' e as colunas D1 a D6.")
  }

  pontos[, codigo_estrato := sub("_D[1-6]$", "", estrato_id)]
  pontos[, dominio_estrato := sub("^.*_(D[1-6])$", "\\1", estrato_id)]
  idx_total <- match(pontos$codigo_estrato, as.character(totais_h$codigo))
  if (anyNA(idx_total)) {
    faltam <- unique(pontos$codigo_estrato[is.na(idx_total)])
    stop("Codigos de estrato sem correspondencia na tabela de totais: ",
         paste(head(faltam, 20), collapse = ", "))
  }

  pontos[, N_h := vapply(seq_len(.N), function(i) {
    as.numeric(totais_h[[pontos$dominio_estrato[i]]][idx_total[i]])
  }, numeric(1))]

  resumo_estratos <- pontos[, .(
    n_h = .N,
    N_h = first(N_h),
    fracao_amostral = .N / first(N_h),
    peso_medio = mean(peso_ponto),
    peso_min = min(peso_ponto),
    peso_max = max(peso_ponto),
    soma_pesos_pontos = sum(peso_ponto)
  ), by = estrato_id]

  if (any(!is.finite(resumo_estratos$N_h) | resumo_estratos$N_h <= 0)) {
    stop("Existem N_h ausentes, nao finitos ou nao positivos.")
  }
  if (any(resumo_estratos$N_h < resumo_estratos$n_h)) {
    stop("Foi encontrado estrato com N_h < n_h.")
  }

  # ============================================================
  # DIAGNOSTICO DOS PESOS POR ESTRATO
  # ============================================================
  
  resumo_estratos[, `:=`(
    diferenca_peso = soma_pesos_pontos - N_h,
    razao_peso_Nh = soma_pesos_pontos / N_h,
    peso_esperado = N_h / n_h,
    diferenca_relativa_peso_Nh =
      abs(soma_pesos_pontos - N_h) / pmax(abs(N_h), 1)
  )]
  
  # Comparacao do peso medio observado com o peso esperado
  # sob amostragem aleatoria simples dentro do estrato.
  
  resumo_estratos[, razao_peso_esperado :=
                    peso_medio / peso_esperado
  ]
  
  # Ordenar pelos maiores desvios
  setorder(
    resumo_estratos,
    -diferenca_relativa_peso_Nh
  )
  
  # Salvar diagnostico completo
  fwrite(
    resumo_estratos,
    file.path(
      dir_out,
      paste0("M1_", ano_atual, "_diagnostico_pesos_estratos.csv")
    )
  )
  
  # Resumo geral
  cat("\nDIAGNOSTICO DOS PESOS\n")
  
  print(
    resumo_estratos[, .(
      numero_estratos = .N,
      total_pontos = sum(n_h),
      soma_pesos = sum(soma_pesos_pontos),
      soma_Nh = sum(N_h),
      razao_global = sum(soma_pesos_pontos) / sum(N_h),
      razao_minima = min(razao_peso_Nh),
      razao_maxima = max(razao_peso_Nh)
    )]
  )
  
  cat("\n10 estratos com maior divergencia:\n")
  
  print(
    resumo_estratos[1:min(10L, .N), .(
      estrato_id,
      n_h,
      N_h,
      soma_pesos_pontos,
      peso_medio,
      peso_esperado,
      razao_peso_Nh,
      razao_peso_esperado
    )]
  )
  
  # Salvar diagnostico e prosseguir para o bootstrap.
  fwrite(resumo_estratos,
         file.path(dir_out, paste0("M1_", ano_atual, "_diagnostico_desenho.csv")))

  # Colapso de estratos somente para estimacao da variancia.
  # O agrupamento considera a declividade, nunca o bioma, pois bioma e
  # dominio de estimacao e pode atravessar estratos do desenho.
  # Os pesos por TARGETID e os estratos originais permanecem inalterados.
  if (colapsar_singletons) {
    mapa_variancia <- construir_estratos_variancia(resumo_estratos, pontos)
    fwrite(mapa_variancia$mapa,
           file.path(dir_out, paste0("M1_", ano_atual, "_mapeamento_estratos_variancia.csv")))
    fwrite(mapa_variancia$diagnostico,
           file.path(dir_out, paste0("M1_", ano_atual, "_diagnostico_estratos_variancia.csv")))
    pontos <- merge(pontos, mapa_variancia$mapa,
                    by = "estrato_id", all.x = TRUE, sort = FALSE)
    fpc_variancia <- mapa_variancia$diagnostico
    pontos <- merge(pontos,
                    fpc_variancia[, .(strata_variancia, fpc_fraction)],
                    by = "strata_variancia", all.x = TRUE, sort = FALSE)
  } else {
    if (any(resumo_estratos$n_h < 2L)) {
      stop("Ha estratos singleton e colapsar_singletons=FALSE.")
    }
    pontos <- merge(
      pontos,
      resumo_estratos[, .(estrato_id, fpc_fraction = fracao_amostral)],
      by = "estrato_id", all.x = TRUE, sort = FALSE
    )
    pontos[, strata_variancia := estrato_id]
  }
  if (anyNA(pontos$strata_variancia) || anyNA(pontos$fpc_fraction)) {
    stop("Falha no mapeamento dos estratos/FPC para os pontos.")
  }
  # Restaurar a ordem original da tabela de pontos apos os merges.
  setorder(pontos, ponto_id)

  # O mapeamento e uma aproximacao de variancia: registrar os estratos
  # originais que compoem cada estrato colapsado e suas FPCs.
  fwrite(
    pontos[, .(n_pontos = .N, N_boot = sum(N_h),
               peso_total = sum(peso_ponto),
               fpc_fraction = first(fpc_fraction)),
           by = strata_variancia],
    file.path(dir_out, paste0("M1_", ano_atual, "_resumo_estratos_bootstrap.csv"))
  )

  # Mapeamento das linhas para os pontos e participacao de cada linha
  # no peso total do respectivo ponto.
  idx_ponto <- match(as.character(dados$TARGETID), pontos$ponto_id)
  if (anyNA(idx_ponto)) stop("Falha no mapeamento das linhas para TARGETID.")
  share_base <- dados$peso_amostral / pontos$peso_ponto[idx_ponto]

  # ---------------------------------------------------------------
  # 3.3 Pesos replicados do desenho amostral
  # ---------------------------------------------------------------

  cat("Gerando pesos replicados do desenho amostral...\n")
  set.seed(semente + as.integer(ano_atual))

  design_pontos <- survey::svydesign(
    ids = ~1,
    strata = ~strata_variancia,
    weights = ~peso_ponto,
    fpc = ~fpc_fraction,
    data = as.data.frame(pontos),
    nest = TRUE
  )

  design_replicado <- tryCatch(
    survey::as.svrepdesign(
      design_pontos,
      type = "mrbbootstrap",
      replicates = B,
      mse = TRUE
    ),
    error = function(e) e
  )

  if (inherits(design_replicado, "error")) {
    stop(
      "Falha ao gerar pesos replicados mrbbootstrap em ", ano_atual,
      ": ", conditionMessage(design_replicado)
    )
  }

  matriz_pesos_pontos <- as.matrix(
    stats::weights(design_replicado, type = "analysis")
  )

  if (nrow(matriz_pesos_pontos) != nrow(pontos) &&
      ncol(matriz_pesos_pontos) == nrow(pontos)) {
    matriz_pesos_pontos <- t(matriz_pesos_pontos)
  }

  if (nrow(matriz_pesos_pontos) != nrow(pontos) ||
      ncol(matriz_pesos_pontos) < B) {
    stop("Dimensoes inesperadas na matriz de pesos replicados em ", ano_atual)
  }

  # ---------------------------------------------------------------
  # 3.4 Estimativa de referencia: concordancia marginal
  # ---------------------------------------------------------------

  set.seed(semente + 10L * as.integer(ano_atual))
  z_ponto <- rnorm(M_MC)
  z_interprete <- rnorm(M_MC)

  pesos_bioma_base <- pontos[, .(peso = sum(peso_ponto)), by = bioma]
  pesos_bioma_base <- setNames(pesos_bioma_base$peso, pesos_bioma_base$bioma)

  estimativa_base <- prever_marginal(
    modelo_base,
    biomas = biomas,
    z_ponto = z_ponto,
    z_interprete = z_interprete,
    pesos_bioma = pesos_bioma_base
  )

  arq_base <- file.path(dir_out, paste0("M1_", ano_atual, "_estimativas_base.csv"))
  fwrite(estimativa_base, arq_base)

  # ---------------------------------------------------------------
  # 3.5 Arquivo de replicacoes e retomada
  # ---------------------------------------------------------------

  arq_reps <- file.path(dir_out, paste0("M1_", ano_atual, "_replicacoes_incerteza.csv"))
  arq_resumo <- file.path(dir_out, paste0("M1_", ano_atual, "_resumo_incerteza.csv"))

  if (retomar_replicacoes && file.exists(arq_reps)) {
    reps_existentes <- fread(arq_reps)
  } else {
    if (file.exists(arq_reps)) file.remove(arq_reps)
    reps_existentes <- data.table(
      fonte = character(), replicacao = integer(), estimando = character(),
      bioma = character(), estimativa = numeric(), convergiu = logical(),
      mensagem = character()
    )
  }

  interpretes <- sort(unique(as.character(dados$interprete)))
  id_interprete_linha <- match(as.character(dados$interprete), interpretes)
  fontes <- c("amostragem", "interpretes", "conjunta")

  # ---------------------------------------------------------------
  # 3.6 Bootstrap: tres fontes de incerteza
  # ---------------------------------------------------------------

  # Identificar apenas tarefas ainda nao concluidas. A chave de retomada
  # continua sendo fonte + replicacao, exatamente como na V5.
  tarefas <- list()
  for (b in seq_len(B)) {
    for (fonte_atual in fontes) {
      existentes_chave <- if (nrow(reps_existentes)) {
        reps_existentes[fonte == fonte_atual & replicacao == b]
      } else data.table()
      chaves_esperadas <- data.table(
        estimando = c("geral", rep("bioma", length(biomas))),
        bioma = c("TODOS", biomas)
      )
      completo <- nrow(existentes_chave) == nrow(chaves_esperadas) &&
        all(chaves_esperadas$estimando %in% existentes_chave$estimando) &&
        all(chaves_esperadas$bioma %in% existentes_chave$bioma)
      if (retomar_replicacoes && completo) next
      if (nrow(existentes_chave)) {
        reps_existentes <- reps_existentes[
          !(fonte == fonte_atual & replicacao == b)
        ]
      }
      tarefas[[length(tarefas) + 1L]] <- list(
        replicacao = as.integer(b), fonte = fonte_atual
      )
    }
  }

  if (length(tarefas)) {
    cat("Tarefas GLMM pendentes:", length(tarefas), "\n")
    cl <- NULL
    if (n_workers > 1L) {
      cl <- parallel::makeCluster(n_workers, type = "PSOCK")
      parallel::clusterEvalQ(cl, {
        suppressPackageStartupMessages({
          library(data.table)
          library(glmmTMB)
        })
        data.table::setDTthreads(1L)
        Sys.setenv(OMP_NUM_THREADS = "1", OPENBLAS_NUM_THREADS = "1",
                   MKL_NUM_THREADS = "1", BLAS_NUM_THREADS = "1")
        NULL
      })
      objetos_worker <- c(
        "dados", "pontos", "matriz_pesos_pontos", "interpretes",
        "id_interprete_linha", "idx_ponto", "share_base", "biomas",
        "pesos_bioma_base", "modelo_base", "formula_modelo", "z_ponto",
        "z_interprete", "semente", "ano_atual", "iter_max", "eval_max",
        "extrair_variancia", "validar_ajuste", "prever_marginal",
        "ajustar_replicacao", "processar_tarefa_worker"
      )
      parallel::clusterExport(cl, varlist = objetos_worker, envir = environment())
    }

    # Processar em lotes do tamanho do numero de workers. O processo
    # principal e o unico que grava o CSV, evitando concorrencia/corrupcao.
    tamanho_lote <- if (is.null(cl)) 1L else n_workers
    lotes <- split(seq_along(tarefas), ceiling(seq_along(tarefas) / tamanho_lote))
    for (k in seq_along(lotes)) {
      lote <- tarefas[lotes[[k]]]
      resultados <- if (is.null(cl)) {
        lapply(lote, processar_tarefa_worker)
      } else {
        parallel::parLapplyLB(cl, lote, processar_tarefa_worker)
      }
      for (res in resultados) {
        salvar_linhas(res, arq_reps)
        reps_existentes <- rbind(reps_existentes, res, fill = TRUE)
      }
      cat("Ano", ano_atual, "| lote", k, "/", length(lotes),
          "| tarefas concluidas:", min(k * tamanho_lote, length(tarefas)),
          "/", length(tarefas), "\n")
      rm(resultados)
      invisible(gc(FALSE))
    }
    if (!is.null(cl)) {
      parallel::stopCluster(cl)
      cl <- NULL
    }
  } else {
    cat("Todas as replicacoes ja estavam concluidas.\n")
  }

  cat("\nFinalizadas as replicacoes de ", ano_atual, ".\n", sep = "")

  # ---------------------------------------------------------------
  # 3.7 Resumo anual
  # ---------------------------------------------------------------

  resumir_replicacoes(
    arquivo_rep = arq_reps,
    arquivo_base = arq_base,
    arquivo_resumo = arq_resumo,
    ano = ano_atual
  )

  fwrite(
    data.table(
      ano = as.integer(ano_atual),
      n_observacoes = n_obs,
      n_TARGETID = n_pontos,
      n_interpretes = n_interpretes,
      n_biomas = length(biomas),
      B_planejado = B,
      n_processos = n_workers,
      nucleos_fisicos = hardware$nucleos_fisicos,
      nucleos_logicos = hardware$nucleos_logicos,
      ram_total_gb = hardware$ram_total_gb,
      ram_livre_inicio_gb = hardware$ram_livre_gb,
      metodo_bootstrap_amostral = "survey::mrbbootstrap com estratos colapsados por declividade (FPC aproximada; bioma como dominio)",
      metodo_bootstrap_interpretes = "Bayesian/multiplier cluster bootstrap Exp(1)",
      status = "CONCLUIDO",
      data_hora = format(Sys.time(), "%Y-%m-%d %H:%M:%S")
    ),
    file.path(dir_out, paste0("M1_", ano_atual, "_status.csv"))
  )

  rm(
    dados, pontos, resumo_estratos, design_pontos, design_replicado,
    matriz_pesos_pontos, modelo_base, estimativa_base, reps_existentes,
    pesos_linha, share_interprete, soma_share_interprete,
    z_ponto, z_interprete, pesos_bioma_base, pesos_bioma_rep
  )
  invisible(gc())
}

# =====================================================================
# 4. CONSOLIDACAO DOS 40 ANOS
# =====================================================================

arquivos_resumo <- unlist(lapply(anos_modelos, function(ano) {
  f <- file.path(
    pasta_ano_saida(ano),
    paste0("M1_", ano, "_resumo_incerteza.csv")
  )
  if (file.exists(f)) f else character(0)
}))

if (length(arquivos_resumo)) {
  consolidado <- rbindlist(lapply(arquivos_resumo, fread), fill = TRUE)
  fwrite(
    consolidado,
    file.path(pasta_saida, "M1_L1_incerteza_consolidada_1985_2024.csv")
  )
}

cat("\n============================================================\n")
cat("PROCESSAMENTO DE INCERTEZA FINALIZADO\n")
cat("Saida: ", normalizePath(pasta_saida, winslash = "/", mustWork = FALSE), "\n", sep = "")
cat("============================================================\n")
