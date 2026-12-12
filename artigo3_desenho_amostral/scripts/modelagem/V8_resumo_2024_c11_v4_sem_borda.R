# VERSAO C11 v4_sem_borda (01/12/2026): bases bases_com_pesos_ajustados_c11_v4_sem_borda; modelos-base M1_GLMM_L1_normalizacao_anual_c11_v4_sem_borda;
# saida M1_GLMM_L1_incerteza_V8_completo_c11_v4_sem_borda. B = 300, M_MC = 10000.
# POS-ESTRATIFICACAO NAS REPLICAS (Claude, 01/12/2026, opcao (a) da autora):
#  - replicas mrbbootstrap geradas sobre o peso de desenho por TARGETID (soma de peso_amostral_ajustado,
#    N_h/n_h, constante no strata_id);
#  - cada replica e pos-estratificada de novo: w_b * N_pos / soma(w_b) na celula supercarta x classe_pos_estrato
#    (mesma calibracao da preparacao v4), incorporando a calibracao na variancia;
#  - checagem: pos-estratificar o proprio peso de desenho reproduz o peso final (peso_amostral) por ponto;
#  - celulas com soma replicada nula ficam com peso zero naquela replica (contagem salva em diagnostico).
#  - (02/12) gravacao das replicas por nome de coluna (ver correcao no laco de lotes).
# Copia local de algoritmos/M1_GLMM_L1_incerteza_V8_decomposicao_incerteza_acuracia.R (Luis Baumann). Alteracoes (01/12/2026,
# operacionais): diretorio local; modelos-base M1_GLMM_L1_normalizacao_anual; saida M1_GLMM_L1_incerteza_V8_completo;
# ano 2024; 3 processos manuais. Rodada completa B = 300 e M_MC = 10000 (pedido da autora).
# =====================================================================
# INCERTEZA DOS GLMM ANUAIS L1: AMOSTRAGEM E INTERPRETES - V9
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
#   B) Interpretes: multiplier cluster bootstrap.
#      Um multiplicador Exp(1) e sorteado por interprete e aplicado
#      globalmente a todas as suas avaliacoes, sem renormalizacao
#      dentro de TARGETID. A normalizacao final e global, pela media
#      dos pesos positivos da replicacao.
#   C) Conjunta: combina os pesos replicados dos pontos com os
#      multiplicadores globais dos interpretes.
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
#   - O GLMM e reestimado com peso_norm normalizado dentro de cada ano.
#   - Os pesos usados no GLMM sao pesos de verossimilhanca (prior weights);
#     nao transformam o glmmTMB em um estimador survey completo.
#   - Concordancia com MapBiomas nao equivale a acuracia perante verdade
#     de campo independente.
#   - A estimativa de variancia com estratos colapsados e aproximada;
#     interpretar os ICs com essa ressalva metodologica.
# =====================================================================

# V9: preserva a metodologia da V8 e acrescenta:
#     (i) decomposicao da variancia bootstrap da estimativa por alocacao Shapley;
#     (ii) uso dos mesmos IDs de replicacao validos nas tres fontes;
#     (iii) diagnosticos de pesos preservados mesmo quando o GLMM falha;
#     (iv) status final distinguindo execucao completa e execucao com falhas;
#     (v) consolidacao anual da decomposicao da incerteza.
#     A decomposicao Shapley e uma atribuicao da variancia bootstrap conjunta,
#     nao uma particao fisica unica; contribuicoes negativas exigem revisao.
#     Com B pequeno, os percentuais sao apenas exploratorios.
# V8: multiplicadores globais por interprete, normalizacao global dos pesos,
#     diagnosticos de escala, tamanho efetivo e razao das componentes de variancia.
#     As razoes de variancia sao diagnosticas, nao criterios automaticos de
#     exclusao: valores altos devem ser investigados por fonte e replicacao.
# V7: normalizacao anual, registro dos componentes de variancia por replica,
#     diagnosticos ampliados e tratamento explicito de componentes ausentes.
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
diretorio_dados <- "./modelagem"

diretorio_bases_anuais <- file.path(
  diretorio_dados,
  "bases_com_pesos_ajustados_c11_v4_sem_borda"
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
  "M1_GLMM_L1_normalizacao_anual_c11_v4_sem_borda"
)

pasta_saida <- file.path(
  diretorio_dados,
  "modelos_binomiais",
  "anuais_1985_2024",
  "M1_GLMM_L1_incerteza_V8_completo_c11_v4_sem_borda"
)

# EXECUCAO PILOTO: comecar por 1985. Depois da validacao, alterar para 1985:2024.
anos_modelos <- 2024L

# Colunas da base anual.
col_classe_interprete <- "classe"
col_classe_mapa <- "classe_mapa"
col_interprete <- "interprete"
col_ponto <- "TARGETID"
col_ano <- "ano"
col_bioma <- "bioma"
col_peso <- "peso_amostral"  # peso original; peso_norm sera calculado aqui
col_estrato <- "strata_id"

# Numero de replicacoes no piloto. Depois de validar estabilidade e tempo,
# aumentar para 200-500 na analise definitiva.
#B <- 300L
B <- 300L

# Simulacoes Monte Carlo para integrar os efeitos aleatorios.
# Os mesmos numeros aleatorios padronizados sao usados nas replicacoes
# (common random numbers), reduzindo ruido numerico na comparacao.
#M_MC <- 10000L
M_MC <- 10000L

# Decomposicao: os valores sao calculados mesmo no piloto, mas recebem alerta
# quando ha poucas replicacoes validas em comum entre as tres fontes.
min_replicas_alerta_decomposicao <- 100L
min_proporcao_replicas_validas <- 0.80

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
retomar_replicacoes <- TRUE  # SO RESUMO: reaproveita replicacoes ja calculadas (arquivo realinhado em 02/12)

# TRUE: tenta continuar os demais anos se um ano falhar.
continuar_anos_com_erro <- TRUE

# OTIMIZACAO COMPUTACIONAL (sem alterar a metodologia estatistica)
# "automatico": detecta CPU/RAM e limita processos para preservar memoria.
# "manual": utiliza n_processos_manual.
modo_processamento <- "manual"
n_processos_manual <- 3L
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
  if (is.null(vc) || is.null(vc[[grupo]])) return(NA_real_)
  z <- tryCatch(as.matrix(vc[[grupo]]), error = function(e) NULL)
  if (is.null(z) || !length(z) || !is.finite(z[1L, 1L])) return(NA_real_)
  valor <- as.numeric(z[1L, 1L])
  if (valor < 0) return(NA_real_)
  valor
}

extrair_componentes_variancia <- function(modelo) {
  v_ponto <- extrair_variancia(modelo, "TARGETID")
  v_interprete <- extrair_variancia(modelo, "interprete")
  v_residual <- pi^2 / 3  # variancia residual latente da distribuicao logistica

  total <- v_ponto + v_interprete + v_residual
  list(
    var_TARGETID = v_ponto,
    sd_TARGETID = if (is.finite(v_ponto)) sqrt(v_ponto) else NA_real_,
    var_interprete = v_interprete,
    sd_interprete = if (is.finite(v_interprete)) sqrt(v_interprete) else NA_real_,
    var_residual_logistica = v_residual,
    ICC_TARGETID_aprox = if (is.finite(total) && total > 0) v_ponto / total else NA_real_,
    ICC_interprete_aprox = if (is.finite(total) && total > 0) v_interprete / total else NA_real_,
    ICC_total_aprox = if (is.finite(total) && total > 0) (v_ponto + v_interprete) / total else NA_real_,
    componente_ausente = !is.finite(v_ponto) || !is.finite(v_interprete),
    componente_boundary = (is.finite(v_ponto) && v_ponto < 1e-8) ||
                          (is.finite(v_interprete) && v_interprete < 1e-8)
  )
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

  comp_var <- extrair_componentes_variancia(modelo)
  var_ponto <- comp_var$var_TARGETID
  var_interprete <- comp_var$var_interprete
  if (!is.finite(var_ponto) || !is.finite(var_interprete)) {
    stop("Nao foi possivel extrair os dois componentes de variancia do GLMM.")
  }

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

  if (nrow(d) > 0L) {
    media_rep <- mean(d$peso_rep)
    if (!is.finite(media_rep) || abs(media_rep - 1) > 1e-6) {
      return(list(modelo = NULL,
                  erro = "Pesos da replicacao nao estao normalizados para media 1."))
    }
  }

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

resumir_componentes_variancia <- function(arquivo_rep, arquivo_saida, ano) {
  if (!file.exists(arquivo_rep)) return(invisible(NULL))
  reps <- fread(arquivo_rep)
  if (!nrow(reps)) return(invisible(NULL))

  colunas_necessarias <- c(
    "fonte", "replicacao", "convergiu", "pdHess",
    "var_TARGETID", "sd_TARGETID", "var_interprete", "sd_interprete",
    "ICC_TARGETID_aprox", "ICC_interprete_aprox", "ICC_total_aprox",
    "componente_ausente", "componente_boundary"
  )
  ausentes <- setdiff(colunas_necessarias, names(reps))
  if (length(ausentes)) {
    stop("Arquivo de replicacoes sem colunas de componentes: ",
         paste(ausentes, collapse = ", "),
         ". Nao misture arquivos de execucoes anteriores.")
  }

  # Os componentes sao identicos nas linhas geral/bioma de uma mesma replica.
  # Reduzir para uma linha por fonte e replicacao antes de resumir.
  comp <- unique(reps[, ..colunas_necessarias],
                 by = c("fonte", "replicacao"))

  resumo <- comp[, {
    resumir_vetor <- function(x) {
      x <- x[is.finite(x)]
      list(
        n = length(x),
        media = if (length(x)) mean(x) else NA_real_,
        mediana = if (length(x)) median(x) else NA_real_,
        EP = if (length(x) > 1L) sd(x) else NA_real_,
        IC95_inf = if (length(x)) as.numeric(quantile(x, 0.025, names = FALSE)) else NA_real_,
        IC95_sup = if (length(x)) as.numeric(quantile(x, 0.975, names = FALSE)) else NA_real_
      )
    }
    v_p <- resumir_vetor(var_TARGETID)
    sd_p <- resumir_vetor(sd_TARGETID)
    v_i <- resumir_vetor(var_interprete)
    sd_i <- resumir_vetor(sd_interprete)
    icc_p <- resumir_vetor(ICC_TARGETID_aprox)
    icc_i <- resumir_vetor(ICC_interprete_aprox)
    icc_t <- resumir_vetor(ICC_total_aprox)
    list(
      n_replicas_processadas = .N,
      n_ajustes_convergentes = sum(convergiu %in% TRUE, na.rm = TRUE),
      n_pdHess = sum(pdHess %in% TRUE, na.rm = TRUE),
      n_componentes_validos = sum(is.finite(var_TARGETID) & is.finite(var_interprete)),
      n_componentes_ausentes = sum(componente_ausente %in% TRUE, na.rm = TRUE),
      n_boundary = sum(componente_boundary %in% TRUE, na.rm = TRUE),
      media_var_TARGETID = v_p$media,
      mediana_var_TARGETID = v_p$mediana,
      EP_var_TARGETID = v_p$EP,
      IC95_var_TARGETID_inf = v_p$IC95_inf,
      IC95_var_TARGETID_sup = v_p$IC95_sup,
      media_sd_TARGETID = sd_p$media,
      mediana_sd_TARGETID = sd_p$mediana,
      EP_sd_TARGETID = sd_p$EP,
      IC95_sd_TARGETID_inf = sd_p$IC95_inf,
      IC95_sd_TARGETID_sup = sd_p$IC95_sup,
      media_var_interprete = v_i$media,
      mediana_var_interprete = v_i$mediana,
      EP_var_interprete = v_i$EP,
      IC95_var_interprete_inf = v_i$IC95_inf,
      IC95_var_interprete_sup = v_i$IC95_sup,
      media_sd_interprete = sd_i$media,
      mediana_sd_interprete = sd_i$mediana,
      EP_sd_interprete = sd_i$EP,
      IC95_sd_interprete_inf = sd_i$IC95_inf,
      IC95_sd_interprete_sup = sd_i$IC95_sup,
      media_ICC_TARGETID = icc_p$media,
      mediana_ICC_TARGETID = icc_p$mediana,
      EP_ICC_TARGETID = icc_p$EP,
      IC95_ICC_TARGETID_inf = icc_p$IC95_inf,
      IC95_ICC_TARGETID_sup = icc_p$IC95_sup,
      media_ICC_interprete = icc_i$media,
      mediana_ICC_interprete = icc_i$mediana,
      EP_ICC_interprete = icc_i$EP,
      IC95_ICC_interprete_inf = icc_i$IC95_inf,
      IC95_ICC_interprete_sup = icc_i$IC95_sup,
      media_ICC_total = icc_t$media,
      mediana_ICC_total = icc_t$mediana,
      EP_ICC_total = icc_t$EP,
      IC95_ICC_total_inf = icc_t$IC95_inf,
      IC95_ICC_total_sup = icc_t$IC95_sup
    )
  }, by = fonte]
  resumo[, ano := as.integer(ano)]
  setcolorder(resumo, c("ano", "fonte", setdiff(names(resumo), c("ano", "fonte"))))
  fwrite(resumo, arquivo_saida)
  invisible(resumo)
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

# Decomposicao da variancia bootstrap da estimativa marginal.
# Usa os mesmos IDs de replicacao validos nas tres fontes (A, I e conjunta),
# evitando comparar variancias calculadas em conjuntos diferentes de replicacoes.
# A alocacao Shapley distribui igualmente o componente de interacao:
# phi_A = (V_A + V_C - V_I)/2; phi_I = (V_I + V_C - V_A)/2.
# Contribuicoes negativas sao preservadas e sinalizadas, nunca truncadas.
decompor_incerteza_bootstrap <- function(arquivo_rep, arquivo_saida, ano,
                                         B_planejado,
                                         min_replicas_alerta = 100L,
                                         min_proporcao = 0.80) {
  if (!file.exists(arquivo_rep)) return(invisible(NULL))
  reps <- data.table::fread(arquivo_rep)
  req <- c("fonte", "replicacao", "estimando", "bioma", "estimativa", "convergiu")
  faltam <- setdiff(req, names(reps))
  if (length(faltam)) stop("Arquivo de replicacoes sem colunas: ", paste(faltam, collapse = ", "))

  fontes_req <- c("amostragem", "interpretes", "conjunta")
  grupos <- unique(reps[, .(estimando, bioma)])
  saidas <- vector("list", nrow(grupos))

  for (i in seq_len(nrow(grupos))) {
    g <- grupos[i]
    sub <- reps[estimando == g$estimando & bioma == g$bioma]
    tabelas <- lapply(fontes_req, function(f) {
      z <- sub[fonte == f, .(replicacao, estimativa, convergiu)]
      data.table::setnames(z, c("estimativa", "convergiu"),
                           paste0(c("estimativa_", "convergiu_"), f))
      z
    })
    wide <- Reduce(function(x, y) merge(x, y, by = "replicacao", all = TRUE), tabelas)
    if (!nrow(wide)) next

    validas <- lapply(fontes_req, function(f) {
      est <- wide[[paste0("estimativa_", f)]]
      cv <- wide[[paste0("convergiu_", f)]]
      !is.na(cv) & cv %in% TRUE & is.finite(est)
    })
    names(validas) <- fontes_req
    comum <- Reduce(`&`, validas)
    n_comum <- sum(comum)
    taxa_comum <- if (B_planejado > 0) n_comum / B_planejado else NA_real_

    v <- setNames(rep(NA_real_, 3L), fontes_req)
    ep <- v
    if (n_comum >= 2L) {
      for (f in fontes_req) {
        x <- wide[[paste0("estimativa_", f)]][comum]
        v[f] <- stats::var(x)
        ep[f] <- stats::sd(x)
      }
    }

    va <- unname(v["amostragem"])
    vi <- unname(v["interpretes"])
    vc <- unname(v["conjunta"])
    phi_a <- if (all(is.finite(c(va, vi, vc)))) (va + vc - vi) / 2 else NA_real_
    phi_i <- if (all(is.finite(c(va, vi, vc)))) (vi + vc - va) / 2 else NA_real_
    interacao <- if (all(is.finite(c(va, vi, vc)))) vc - va - vi else NA_real_
    pct_a <- if (is.finite(phi_a) && is.finite(vc) && vc > 0) 100 * phi_a / vc else NA_real_
    pct_i <- if (is.finite(phi_i) && is.finite(vc) && vc > 0) 100 * phi_i / vc else NA_real_

    alerta_n <- !is.finite(n_comum) || n_comum < min_replicas_alerta ||
      !is.finite(taxa_comum) || taxa_comum < min_proporcao
    contribuicao_negativa <- is.finite(phi_a) && is.finite(phi_i) && (phi_a < 0 || phi_i < 0)
    status <- if (n_comum < 2L || !is.finite(vc) || vc <= 0) {
      "NAO_ESTIMAVEL"
    } else if (contribuicao_negativa) {
      "REVISAR_CONTRIBUICAO_NEGATIVA"
    } else if (alerta_n) {
      "PILOTO_OU_POUCAS_REPLICAS"
    } else {
      "OK"
    }

    linhas <- data.table::data.table(
      ano = as.integer(ano), estimando = g$estimando, bioma = g$bioma,
      fonte_incerteza = c("Amostragem", "Interpretes", "Total conjunto"),
      EP = c(unname(ep["amostragem"]), unname(ep["interpretes"]), unname(ep["conjunta"])),
      variancia = c(va, vi, vc),
      variancia_atribuida = c(phi_a, phi_i, vc),
      participacao_percentual = c(pct_a, pct_i, 100),
      componente_interacao = c(interacao, interacao, interacao),
      n_replicas_comuns = n_comum,
      taxa_replicas_comuns = taxa_comum,
      B_planejado = as.integer(B_planejado),
      contribuicao_negativa = contribuicao_negativa,
      status_decomposicao = status
    )
    saidas[[i]] <- linhas
  }

  resultado <- data.table::rbindlist(saidas, use.names = TRUE, fill = TRUE)
  if (nrow(resultado)) data.table::fwrite(resultado, arquivo_saida)
  invisible(resultado)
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
    bioma = c("TODOS", biomas),
    var_TARGETID = NA_real_, sd_TARGETID = NA_real_,
    var_interprete = NA_real_, sd_interprete = NA_real_,
    var_residual_logistica = pi^2 / 3,
    ICC_TARGETID_aprox = NA_real_, ICC_interprete_aprox = NA_real_,
    ICC_total_aprox = NA_real_, componente_ausente = NA, componente_boundary = NA,
    pdHess = FALSE,
    media_peso_bruto = NA_real_, soma_peso_bruto = NA_real_,
    cv_peso_bruto = NA_real_, media_peso_final = NA_real_,
    soma_peso_final = NA_real_, cv_peso_final = NA_real_,
    n_pesos_zero = NA_integer_, n_pontos_positivos = NA_integer_,
    n_interpretes_positivos = NA_integer_, n_efetivo_linhas = NA_real_,
    n_efetivo_pontos = NA_real_, razao_var_TARGETID_base = NA_real_,
    razao_var_interprete_base = NA_real_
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

    # Multiplicador global por interprete: o mesmo fator e aplicado
    # a todas as avaliacoes do profissional. Nao renormalizar por ponto,
    # pois isso faria o multiplicador efetivo variar entre TARGETIDs.
    pesos_brutos <- switch(
      fonte_atual,
      amostragem = peso_ponto_rep[idx_ponto] * share_base,
      interpretes = pontos$peso_ponto[idx_ponto] *
        share_base * mult_interprete[id_interprete_linha],
      conjunta = peso_ponto_rep[idx_ponto] *
        share_base * mult_interprete[id_interprete_linha]
    )

    pesos_brutos[!is.finite(pesos_brutos) | pesos_brutos < 0] <- 0
    positivos <- is.finite(pesos_brutos) & pesos_brutos > 0
    if (!any(positivos)) {
      stop("Todos os pesos da replicacao sao nulos ou invalidos.")
    }

    # Normalizacao global para media 1 entre observacoes com peso positivo.
    # A escala bruta e preservada nos diagnosticos abaixo.
    media_peso_bruto <- mean(pesos_brutos[positivos])
    pesos_rep <- pesos_brutos / media_peso_bruto
    pesos_rep[!positivos] <- 0

    cv_peso_bruto <- if (media_peso_bruto > 0) {
      stats::sd(pesos_brutos[positivos]) / media_peso_bruto
    } else NA_real_
    media_peso_final <- mean(pesos_rep[positivos])
    cv_peso_final <- stats::sd(pesos_rep[positivos]) / media_peso_final

    # Tamanho efetivo de Kish para linhas e para pontos agregados.
    soma_w <- sum(pesos_rep)
    n_efetivo_linhas <- if (sum(pesos_rep^2) > 0) {
      soma_w^2 / sum(pesos_rep^2)
    } else NA_real_
    peso_ponto_final <- rowsum(
      pesos_rep, group = as.character(dados$TARGETID), reorder = FALSE
    )
    peso_ponto_final <- as.numeric(peso_ponto_final)
    n_pontos_positivos <- sum(peso_ponto_final > 0)
    n_efetivo_pontos <- if (sum(peso_ponto_final^2) > 0) {
      sum(peso_ponto_final)^2 / sum(peso_ponto_final^2)
    } else NA_real_
    n_interpretes_positivos <- data.table::uniqueN(
      as.character(dados$interprete[pesos_rep > 0])
    )

    diag_pesos <- list(
      media_peso_bruto = mean(pesos_brutos),
      soma_peso_bruto = sum(pesos_brutos),
      cv_peso_bruto = cv_peso_bruto,
      media_peso_final = mean(pesos_rep[positivos]),
      soma_peso_final = sum(pesos_rep),
      cv_peso_final = cv_peso_final,
      n_pesos_zero = sum(!positivos),
      n_pontos_positivos = n_pontos_positivos,
      n_interpretes_positivos = n_interpretes_positivos,
      n_efetivo_linhas = n_efetivo_linhas,
      n_efetivo_pontos = n_efetivo_pontos
    )
    # Preservar diagnosticos mesmo se faltar suporte em algum bioma ou o GLMM falhar.
    chave_saida[, (names(diag_pesos)) := diag_pesos]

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

    comp <- extrair_componentes_variancia(fit_rep$modelo)
    pred <- prever_marginal(
      fit_rep$modelo, biomas, z_ponto, z_interprete, pesos_bioma_fonte
    )
    out <- merge(chave_saida[, .(fonte, replicacao, estimando, bioma)],
                 pred, by = c("estimando", "bioma"), all.x = TRUE, sort = FALSE)
    out[, `:=`(
      var_TARGETID = comp$var_TARGETID,
      sd_TARGETID = comp$sd_TARGETID,
      var_interprete = comp$var_interprete,
      sd_interprete = comp$sd_interprete,
      var_residual_logistica = comp$var_residual_logistica,
      ICC_TARGETID_aprox = comp$ICC_TARGETID_aprox,
      ICC_interprete_aprox = comp$ICC_interprete_aprox,
      ICC_total_aprox = comp$ICC_total_aprox,
      componente_ausente = comp$componente_ausente,
      componente_boundary = comp$componente_boundary,
      pdHess = isTRUE(fit_rep$modelo$sdr$pdHess),
      media_peso_bruto = diag_pesos$media_peso_bruto,
      soma_peso_bruto = diag_pesos$soma_peso_bruto,
      cv_peso_bruto = diag_pesos$cv_peso_bruto,
      media_peso_final = diag_pesos$media_peso_final,
      soma_peso_final = diag_pesos$soma_peso_final,
      cv_peso_final = diag_pesos$cv_peso_final,
      n_pesos_zero = diag_pesos$n_pesos_zero,
      n_pontos_positivos = diag_pesos$n_pontos_positivos,
      n_interpretes_positivos = diag_pesos$n_interpretes_positivos,
      n_efetivo_linhas = diag_pesos$n_efetivo_linhas,
      n_efetivo_pontos = diag_pesos$n_efetivo_pontos,
      razao_var_TARGETID_base = if (is.finite(var_TARGETID_base) &&
        var_TARGETID_base > 0 && is.finite(comp$var_TARGETID)) {
          comp$var_TARGETID / var_TARGETID_base
        } else NA_real_,
      razao_var_interprete_base = if (is.finite(var_interprete_base) &&
        var_interprete_base > 0 && is.finite(comp$var_interprete)) {
          comp$var_interprete / var_interprete_base
        } else NA_real_,
      convergiu = is.finite(estimativa),
      mensagem = ifelse(is.finite(estimativa), "", "Estimativa nao finita.")
    )]
    setcolorder(out, c(
      "fonte", "replicacao", "estimando", "bioma", "estimativa",
      "var_TARGETID", "sd_TARGETID", "var_interprete", "sd_interprete",
      "var_residual_logistica", "ICC_TARGETID_aprox", "ICC_interprete_aprox",
      "ICC_total_aprox", "componente_ausente", "componente_boundary", "pdHess",
      "media_peso_bruto", "soma_peso_bruto", "cv_peso_bruto",
      "media_peso_final", "soma_peso_final", "cv_peso_final",
      "n_pesos_zero", "n_pontos_positivos", "n_interpretes_positivos",
      "n_efetivo_linhas", "n_efetivo_pontos",
      "razao_var_TARGETID_base", "razao_var_interprete_base",
      "convergiu", "mensagem"
    ))
    out
  }, error = function(e) {
    chave_saida[, `:=`(estimativa = NA_real_, convergiu = FALSE,
                       mensagem = conditionMessage(e))]
    chave_saida
  })
}

# =====================================================================
# 2.1 NORMALIZACAO DOS PESOS
# =====================================================================
# A normalizacao e feita dentro do processamento de cada ano, depois dos
# filtros de elegibilidade. Como os GLMMs sao ajustados independentemente,
# nao se calcula media global entre 1985 e 2024.
# Definicao anual:
#   peso_norm = peso_amostral / mean(peso_amostral no ano)
# equivalente a peso_amostral * n_ano / sum(peso_amostral no ano).
# Os arquivos originais e peso_amostral permanecem inalterados.
# =====================================================================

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
  for (cc in c("peso_amostral_ajustado", "supercarta", "classe_pos_estrato", "N_pos_estrato")) {
    if (!cc %in% names(dados)) stop("Coluna ausente para pos-estratificacao das replicas: ", cc)
  }
  dados[, peso_desenho := suppressWarnings(as.numeric(as.character(peso_amostral_ajustado)))]
  dados[, celula_pos := paste(trimws(as.character(supercarta)), trimws(as.character(classe_pos_estrato)), sep = "__")]
  dados[, N_pos := suppressWarnings(as.numeric(as.character(N_pos_estrato)))]

  ok <- !is.na(dados$classe_individual) & nzchar(dados$classe_individual) &
    !is.na(dados$classe_referencia) & nzchar(dados$classe_referencia) &
    !is.na(dados$interprete_id) & nzchar(dados$interprete_id) &
    !is.na(dados$ponto_id) & nzchar(dados$ponto_id) &
    !is.na(dados$bioma_id) & nzchar(dados$bioma_id) &
    !is.na(dados$estrato_id) & nzchar(dados$estrato_id) &
    !is.na(dados$ano_num) & dados$ano_num == ano_atual &
    is.finite(dados$peso_amostral) & dados$peso_amostral > 0 &
    is.finite(dados$peso_desenho) & dados$peso_desenho > 0 &
    is.finite(dados$N_pos) & dados$N_pos > 0

  dados <- dados[ok]
  rm(ok)

  if (!nrow(dados)) stop("Nenhuma observacao valida em ", ano_atual)

  # Normalizacao independente dentro do ano, apos os filtros de elegibilidade.
  media_peso_anual <- mean(dados$peso_amostral)
  if (!is.finite(media_peso_anual) || media_peso_anual <= 0) {
    stop("Media anual dos pesos invalida em ", ano_atual)
  }
  dados[, peso_norm := peso_amostral / media_peso_anual]

  if (any(!is.finite(dados$peso_norm) | is.na(dados$peso_norm) |
          dados$peso_norm <= 0)) {
    stop("Foram encontrados pesos normalizados invalidos em ", ano_atual)
  }
  if (abs(mean(dados$peso_norm) - 1) > 1e-10) {
    stop("A media dos pesos normalizados nao e 1 em ", ano_atual)
  }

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

  # Verificar, quando recuperaveis no model.frame, os pesos a priori do
  # modelo-base. Um modelo ajustado com normalizacao global ou pesos brutos
  # nao e compativel com esta versao de normalizacao anual.
  pesos_base_modelo <- tryCatch(stats::model.weights(mf_base), error = function(e) NULL)
  validacao_pesos_base <- "NAO_VERIFICAVEL_NO_MODEL_FRAME"
  if (!is.null(pesos_base_modelo)) {
    pesos_base_modelo <- as.numeric(pesos_base_modelo)
    if (length(pesos_base_modelo) != nrow(dados) ||
        any(!is.finite(pesos_base_modelo)) ||
        !isTRUE(all.equal(pesos_base_modelo, dados$peso_norm,
                          tolerance = 1e-7, check.attributes = FALSE))) {
      stop(
        "Os pesos a priori do modelo-base diferem dos pesos normalizados ",
        "anualmente reconstruidos. Reajuste o modelo-base com peso_norm ",
        "anual antes de executar o bootstrap."
      )
    }
    validacao_pesos_base <- "COMPATIVEL_COM_PESO_NORM_ANUAL"
  } else {
    warning(
      "Nao foi possivel recuperar os pesos a priori do model.frame. ",
      "Confirme que o RDS foi ajustado com peso_norm anual."
    )
  }

  formula_modelo <- formula(modelo_base)

  # ---------------------------------------------------------------
  # 3.2 Tabela de pontos e pesos
  # ---------------------------------------------------------------

  pontos <- dados[, .(
    peso_ponto = sum(peso_norm),
    peso_ponto_original = sum(peso_amostral),
    peso_desenho_ponto = sum(peso_desenho),
    n_celulas_pos = uniqueN(celula_pos),
    celula_pos = first(celula_pos),
    N_pos = first(N_pos),
    n_avaliacoes = .N,
    n_biomas = uniqueN(bioma_id),
    n_estratos = uniqueN(estrato_id),
    bioma = first(bioma_id),
    estrato_id = first(estrato_id)
  ), by = .(ponto_id)]

  if (any(pontos$n_celulas_pos != 1L)) stop("TARGETID em mais de uma celula de pos-estratificacao em ", ano_atual)
  if (pontos[, uniqueN(N_pos), by = celula_pos][, any(V1 != 1L)]) stop("N_pos nao constante na celula em ", ano_atual)
  if (any(pontos$n_biomas != 1L | pontos$n_estratos != 1L)) {
    stop("TARGETID associado a mais de um bioma ou estrato em ", ano_atual)
  }

  # Verificar se o peso do ponto e aproximadamente constante dentro
  # de cada estrato, como esperado para N_h/n_h.
  # (pos-estratificacao) a constancia e verificada no peso de desenho, N_h/n_h.
  pontos[, peso_medio_estrato := mean(peso_desenho_ponto), by = estrato_id]
  pontos[, desvio_relativo_peso := abs(peso_desenho_ponto / peso_medio_estrato - 1)]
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
    peso_medio_norm = mean(peso_ponto),
    peso_min_norm = min(peso_ponto),
    peso_max_norm = max(peso_ponto),
    soma_pesos_pontos_norm = sum(peso_ponto),
    soma_pesos_pontos_original = sum(peso_ponto_original)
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

  # A soma do peso original deve recuperar N_h. O peso normalizado
  # e usado no GLMM e no desenho replicado, mas nao deve ser comparado
  # diretamente a N_h, pois esta em outra escala.
  resumo_estratos[, `:=`(
    diferenca_peso_original = soma_pesos_pontos_original - N_h,
    razao_peso_original_Nh = soma_pesos_pontos_original / N_h,
    peso_esperado_original = N_h / n_h,
    diferenca_relativa_peso_original_Nh =
      abs(soma_pesos_pontos_original - N_h) / pmax(abs(N_h), 1)
  )]

  resumo_estratos[, razao_peso_esperado_original :=
                    (soma_pesos_pontos_original / n_h) /
                    peso_esperado_original
  ]

  setorder(
    resumo_estratos,
    -diferenca_relativa_peso_original_Nh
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
      soma_pesos_norm = sum(soma_pesos_pontos_norm),
       soma_pesos_originais = sum(soma_pesos_pontos_original),
      soma_Nh = sum(N_h),
      razao_global = sum(soma_pesos_pontos_original) / sum(N_h),
      razao_minima = min(razao_peso_original_Nh),
      razao_maxima = max(razao_peso_original_Nh)
    )]
  )
  
  cat("\n10 estratos com maior divergencia:\n")
  
  print(
    resumo_estratos[1:min(10L, .N), .(
      estrato_id,
      n_h,
      N_h,
      soma_pesos_pontos_norm,
      soma_pesos_pontos_original,
      razao_peso_original_Nh,
      razao_peso_esperado_original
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
  share_base <- dados$peso_norm / pontos$peso_ponto[idx_ponto]

  # ---------------------------------------------------------------
  # 3.3 Pesos replicados do desenho amostral
  # ---------------------------------------------------------------

  cat("Gerando pesos replicados do desenho amostral...\n")
  set.seed(semente + as.integer(ano_atual))

  design_pontos <- survey::svydesign(
    ids = ~1,
    strata = ~strata_variancia,
    weights = ~peso_desenho_ponto,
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

  # Pos-estratificacao de cada replica (supercarta x classe_pos_estrato).
  pos_estratificar <- function(w) {
    soma <- tapply(w, pontos$celula_pos, sum)
    s_i <- as.numeric(soma[pontos$celula_pos])
    out <- ifelse(s_i > 0, w * pontos$N_pos / s_i, 0)
    attr(out, "celulas_nulas") <- sum(soma <= 0)
    out
  }
  chk <- pos_estratificar(pontos$peso_desenho_ponto)
  dif_chk <- max(abs(chk / pontos$peso_ponto_original - 1))
  cat("Checagem pos-estratificacao do peso de desenho vs peso final: desvio relativo maximo =", signif(dif_chk, 4), "
")
  if (!is.finite(dif_chk) || dif_chk > 1e-6) stop("Pos-estratificacao do peso de desenho nao reproduz peso_amostral em ", ano_atual)
  celulas_nulas <- integer(ncol(matriz_pesos_pontos))
  for (b in seq_len(ncol(matriz_pesos_pontos))) {
    wb <- pos_estratificar(as.numeric(matriz_pesos_pontos[, b]))
    celulas_nulas[b] <- attr(wb, "celulas_nulas")
    matriz_pesos_pontos[, b] <- as.numeric(wb) / media_peso_anual
  }
  fwrite(data.table(replica = seq_along(celulas_nulas), celulas_pos_sem_peso = celulas_nulas,
                    n_celulas = uniqueN(pontos$celula_pos)),
         file.path(dir_out, paste0("M1_", ano_atual, "_diagnostico_pos_estratificacao_replicas.csv")))
  cat("Replicas pos-estratificadas. Celulas sem peso por replica: media", round(mean(celulas_nulas), 1),
      "max", max(celulas_nulas), "de", uniqueN(pontos$celula_pos), "
")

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
  comp_base <- extrair_componentes_variancia(modelo_base)
  var_TARGETID_base <- comp_base$var_TARGETID
  var_interprete_base <- comp_base$var_interprete
  estimativa_base[, `:=`(
    var_TARGETID = comp_base$var_TARGETID,
    sd_TARGETID = comp_base$sd_TARGETID,
    var_interprete = comp_base$var_interprete,
    sd_interprete = comp_base$sd_interprete,
    var_residual_logistica = comp_base$var_residual_logistica,
    ICC_TARGETID_aprox = comp_base$ICC_TARGETID_aprox,
    ICC_interprete_aprox = comp_base$ICC_interprete_aprox,
    ICC_total_aprox = comp_base$ICC_total_aprox,
    componente_ausente = comp_base$componente_ausente,
    componente_boundary = comp_base$componente_boundary
  )]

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
        "var_TARGETID_base", "var_interprete_base",
        "extrair_variancia", "extrair_componentes_variancia", "validar_ajuste", "prever_marginal",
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
        reps_existentes <- rbind(reps_existentes, res, fill = TRUE)
      }
      # Correcao Claude (02/12/2026): regravar o arquivo inteiro com colunas por NOME.
      # salvar_linhas() anexava por POSICAO; se a 1a linha gravada era de replica sem
      # convergencia (outra ordem de colunas), a coluna estimativa ficava deslocada.
      fwrite(reps_existentes, arq_reps)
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
  arq_decomposicao <- file.path(
    dir_out, paste0("M1_", ano_atual, "_decomposicao_incerteza_acuracia.csv")
  )
  decompor_incerteza_bootstrap(
    arquivo_rep = arq_reps,
    arquivo_saida = arq_decomposicao,
    ano = ano_atual,
    B_planejado = B,
    min_replicas_alerta = min_replicas_alerta_decomposicao,
    min_proporcao = min_proporcao_replicas_validas
  )
  resumir_componentes_variancia(
    arquivo_rep = arq_reps,
    arquivo_saida = file.path(dir_out, paste0("M1_", ano_atual, "_resumo_componentes_variancia.csv")),
    ano = ano_atual
  )

  # Diagnostico por replicacao: uma linha por fonte x replicacao.
  # As colunas de pesos e razoes de variancia sao repetidas nas linhas
  # dos estimandos; por isso, retemos uma unica linha por chave.
  diagnosticos_rep <- data.table::fread(arq_reps)
  colunas_diag <- c(
    "fonte", "replicacao", "convergiu", "pdHess",
    "media_peso_bruto", "soma_peso_bruto", "cv_peso_bruto",
    "media_peso_final", "soma_peso_final", "cv_peso_final",
    "n_pesos_zero", "n_pontos_positivos", "n_interpretes_positivos",
    "n_efetivo_linhas", "n_efetivo_pontos",
    "var_TARGETID", "var_interprete", "componente_boundary",
    "razao_var_TARGETID_base", "razao_var_interprete_base"
  )
  colunas_diag <- intersect(colunas_diag, names(diagnosticos_rep))
  diagnosticos_rep <- unique(
    diagnosticos_rep[, ..colunas_diag],
    by = c("fonte", "replicacao")
  )
  data.table::setorder(diagnosticos_rep, fonte, replicacao)
  data.table::fwrite(
    diagnosticos_rep,
    file.path(dir_out, paste0("M1_", ano_atual, "_diagnostico_replicas_pesos_variancias.csv"))
  )

  resumo_diag <- diagnosticos_rep[, {
    resumo_num <- function(x, tipo = c("mean", "median", "max")) {
      tipo <- match.arg(tipo)
      x <- x[is.finite(x)]
      if (!length(x)) return(NA_real_)
      switch(tipo, mean = mean(x), median = stats::median(x), max = max(x))
    }
    list(
      n_replicas = .N,
      n_replicas_convergentes = sum(convergiu %in% TRUE, na.rm = TRUE),
      media_CV_peso_bruto = resumo_num(cv_peso_bruto, "mean"),
      mediana_CV_peso_bruto = resumo_num(cv_peso_bruto, "median"),
      media_CV_peso_final = resumo_num(cv_peso_final, "mean"),
      media_n_efetivo_pontos = resumo_num(n_efetivo_pontos, "mean"),
      mediana_razao_var_TARGETID = resumo_num(razao_var_TARGETID_base, "median"),
      max_razao_var_TARGETID = resumo_num(razao_var_TARGETID_base, "max"),
      mediana_razao_var_interprete = resumo_num(razao_var_interprete_base, "median"),
      n_boundary = sum(componente_boundary %in% TRUE, na.rm = TRUE),
      mediana_var_TARGETID = resumo_num(var_TARGETID, "median"),
      mediana_var_interprete = resumo_num(var_interprete, "median")
    )
  }, by = fonte]
  data.table::fwrite(
    resumo_diag,
    file.path(dir_out, paste0("M1_", ano_atual, "_resumo_diagnosticos_replicas.csv"))
  )

  reps_status <- data.table::fread(arq_reps)
  n_tarefas_esperadas <- length(fontes) * B
  tarefas_status <- unique(reps_status[, .(fonte, replicacao)])
  n_tarefas_registradas <- nrow(tarefas_status)
  status_tarefas <- if (nrow(reps_status)) {
    reps_status[, .(
      n_estimandos_registrados = .N,
      tarefa_convergente = all(convergiu %in% TRUE & is.finite(estimativa))
    ), by = .(fonte, replicacao)]
  } else data.table::data.table()
  n_tarefas_convergentes <- if (nrow(status_tarefas)) {
    sum(status_tarefas$tarefa_convergente)
  } else 0L
  n_estimandos_esperados <- length(fontes) * B * (length(biomas) + 1L)
  n_estimandos_validos <- if (nrow(reps_status)) {
    sum(reps_status$convergiu %in% TRUE & is.finite(reps_status$estimativa), na.rm = TRUE)
  } else 0L
  status_execucao <- if (n_tarefas_registradas < n_tarefas_esperadas) {
    "INCOMPLETO"
  } else if (n_estimandos_validos < n_estimandos_esperados) {
    "CONCLUIDO_COM_FALHAS"
  } else {
    "CONCLUIDO"
  }

  fwrite(
    data.table(
      ano = as.integer(ano_atual),
      n_observacoes = n_obs,
      media_peso_amostral_anual = media_peso_anual,
      media_peso_norm_anual = mean(dados$peso_norm),
      validacao_pesos_modelo_base = validacao_pesos_base,
      n_TARGETID = n_pontos,
      n_interpretes = n_interpretes,
      n_biomas = length(biomas),
      B_planejado = B,
      n_tarefas_esperadas = n_tarefas_esperadas,
      n_tarefas_registradas = n_tarefas_registradas,
      n_tarefas_convergentes = n_tarefas_convergentes,
      n_estimandos_esperados = n_estimandos_esperados,
      n_estimandos_validos = n_estimandos_validos,
      n_processos = n_workers,
      nucleos_fisicos = hardware$nucleos_fisicos,
      nucleos_logicos = hardware$nucleos_logicos,
      ram_total_gb = hardware$ram_total_gb,
      ram_livre_inicio_gb = hardware$ram_livre_gb,
      metodo_bootstrap_amostral = "survey::mrbbootstrap com estratos colapsados por declividade (FPC aproximada; bioma como dominio)",
      metodo_bootstrap_interpretes = "Multiplier cluster bootstrap Exp(1), multiplicador global por interprete, sem normalizacao por TARGETID",
      normalizacao_pesos = "Base: media 1 no ano; replicacoes: media 1 global entre pesos positivos, com escala bruta registrada",
      status = status_execucao,
      data_hora = format(Sys.time(), "%Y-%m-%d %H:%M:%S")
    ),
    file.path(dir_out, paste0("M1_", ano_atual, "_status.csv"))
  )

  objetos_liberar <- c(
    "dados", "pontos", "resumo_estratos", "design_pontos", "media_peso_anual", "comp_base",
    "design_replicado", "matriz_pesos_pontos", "modelo_base",
    "estimativa_base", "reps_existentes", "pesos_linha",
    "share_interprete", "soma_share_interprete", "z_ponto",
    "z_interprete", "pesos_bioma_base", "pesos_bioma_rep",
    "share_base", "idx_ponto", "interpretes", "id_interprete_linha",
    "fontes", "tarefas", "reps_existentes"
  )
  rm(list = intersect(objetos_liberar, ls(envir = environment())),
     envir = environment())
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

arquivos_componentes <- unlist(lapply(anos_modelos, function(ano) {
  f <- file.path(
    pasta_ano_saida(ano),
    paste0("M1_", ano, "_resumo_componentes_variancia.csv")
  )
  if (file.exists(f)) f else character(0)
}))

if (length(arquivos_componentes)) {
  consolidado_componentes <- rbindlist(
    lapply(arquivos_componentes, fread), fill = TRUE
  )
  fwrite(
    consolidado_componentes,
    file.path(pasta_saida, "M1_L1_componentes_variancia_consolidado_1985_2024.csv")
  )
}

arquivos_decomposicao <- unlist(lapply(anos_modelos, function(ano) {
  f <- file.path(
    pasta_ano_saida(ano),
    paste0("M1_", ano, "_decomposicao_incerteza_acuracia.csv")
  )
  if (file.exists(f)) f else character(0)
}))
if (length(arquivos_decomposicao)) {
  consolidado_decomposicao <- data.table::rbindlist(
    lapply(arquivos_decomposicao, data.table::fread), fill = TRUE
  )
  data.table::fwrite(
    consolidado_decomposicao,
    file.path(pasta_saida, "M1_L1_decomposicao_incerteza_consolidada_1985_2024.csv")
  )
}

cat("\n============================================================\n")
cat("PROCESSAMENTO DE INCERTEZA FINALIZADO\n")
cat("Saida: ", normalizePath(pasta_saida, winslash = "/", mustWork = FALSE), "\n", sep = "")
cat("============================================================\n")
