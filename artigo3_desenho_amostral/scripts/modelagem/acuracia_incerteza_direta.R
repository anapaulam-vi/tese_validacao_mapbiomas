# ============================================================
# MARGEM DE ERRO DA ACURACIA (CONCORDANCIA PONDERADA) - ESTIMADOR DIRETO
# Claude, 02/12/2026, a pedido da autora (usar a incerteza como margem de erro da acuracia).
#
# Mesmo esquema de incerteza da V8 (Baumann), mas aplicado diretamente ao estimador
# de acuracia ponderada, sem GLMM (o GLMM marginal subestima a acuracia em ~0,10):
#   acuracia = sum(w * acerto) / sum(w)       (Brasil e por bioma)
# Fontes:
#   amostragem : replicas mrbbootstrap (survey) sobre o peso de desenho por TARGETID
#                (soma de peso_amostral_ajustado = N_h/n_h), estratos singleton colapsados
#                por declividade como na V8, FPC = n_h/N_h; cada replica e pos-estratificada
#                de novo (supercarta CARTA_2 x classe_pos_estrato, N_pos_estrato).
#   interpretes: multiplicador global Exp(1) por interprete (media 1), pesos de ponto fixos.
#   conjunta   : as duas perturbacoes juntas (mesmo indice de replica).
# Margem de erro: 1,96 x EP bootstrap e IC95 percentil.
#
# Uso: Rscript acuracia_incerteza_direta.R <versao: v4 | v4_sem_borda> <anos, ex. 2024 ou 1985:2024> <B>
# ============================================================

suppressPackageStartupMessages({ library(data.table); library(survey) })
args <- commandArgs(trailingOnly = TRUE)
versao <- if (length(args) >= 1) args[1] else "v4"
anos <- if (length(args) >= 2) eval(parse(text = args[2])) else 2024L
B <- if (length(args) >= 3) as.integer(args[3]) else 1000L
semente <- 2026L

M <- "./modelagem"
dir_bases <- file.path(M, paste0("bases_com_pesos_ajustados_c11_", versao))
dir_out <- file.path(M, "acuracia_incerteza_direta", paste0("c11_", versao))
dir.create(dir_out, recursive = TRUE, showWarnings = FALSE)

colapsar <- function(est) {
  # est: estrato_id, n_h, N_h  -> strata_variancia (mesma regra da V8)
  est <- copy(est)
  est[, decl := sub("^.*_(D[1-6])$", "\\1", estrato_id)]
  est[, nivel := as.integer(sub("D", "", decl))]
  est[, sv := estrato_id]
  est[n_h == 1L & N_h > 1, sv := paste0("COLL_", decl)]
  for (g in est[, .(n = sum(n_h)), by = sv][n == 1L, sv]) {
    lin <- est[sv == g][1L]
    cand <- est[sv != g, .(n = sum(n_h), d = min(abs(nivel - lin$nivel))), by = sv][n >= 2L]
    setorder(cand, d, -n, sv)
    est[sv == g, sv := cand$sv[1L]]
  }
  fin <- est[, .(n_boot = sum(n_h), N_boot = sum(N_h)), by = sv]
  fin[, fpc := n_boot / N_boot]
  merge(est[, .(estrato_id, sv)], fin[, .(sv, fpc)], by = "sv")
}

acc <- function(w, y, g) {
  # acuracia Brasil + por bioma
  tot <- sum(w * y) / sum(w)
  b <- tapply(w * y, g, sum) / tapply(w, g, sum)
  c(TODOS = tot, b)
}

todos <- list()
for (ano in anos) {
  t0 <- Sys.time()
  arq <- file.path(dir_bases, paste0("dados_l1_pesos_", ano, ".csv"))
  d <- fread(arq, select = c("TARGETID", "interprete", "bioma", "acerto", "strata_id", "N_h_atual",
                             "supercarta", "classe_pos_estrato", "N_pos_estrato",
                             "peso_amostral_ajustado", "peso_amostral"),
             colClasses = list(character = c("TARGETID", "interprete", "strata_id", "supercarta")),
             encoding = "UTF-8")
  d <- d[is.finite(peso_amostral) & peso_amostral > 0 & !is.na(acerto)]
  d[, celula := paste(supercarta, classe_pos_estrato, sep = "__")]

  p <- d[, .(w_des = sum(peso_amostral_ajustado), w_fin = sum(peso_amostral),
             estrato_id = first(strata_id), N_h = first(N_h_atual),
             celula = first(celula), N_pos = first(N_pos_estrato),
             bioma = first(bioma), nb = uniqueN(bioma), nc = uniqueN(celula)), by = TARGETID]
  stopifnot(all(p$nb == 1L), all(p$nc == 1L))
  setorder(p, TARGETID)
  # checagem: w_des constante no estrato
  p[, dev := abs(w_des / mean(w_des) - 1), by = estrato_id]
  stopifnot(max(p$dev) < 1e-5)

  est <- p[, .(n_h = .N, N_h = first(N_h)), by = estrato_id]
  p <- merge(p, colapsar(est), by = "estrato_id", sort = FALSE)
  setorder(p, TARGETID)

  pos <- function(w) {
    s <- tapply(w, p$celula, sum); s_i <- as.numeric(s[p$celula])
    ifelse(s_i > 0, w * p$N_pos / s_i, 0)
  }
  stopifnot(max(abs(pos(p$w_des) / p$w_fin - 1)) < 1e-6)

  set.seed(semente + ano)
  des <- svydesign(ids = ~1, strata = ~sv, weights = ~w_des, fpc = ~fpc, data = as.data.frame(p), nest = TRUE)
  rep <- as.svrepdesign(des, type = "mrbbootstrap", replicates = B)
  W <- as.matrix(weights(rep, type = "analysis"))

  idx <- match(d$TARGETID, p$TARGETID)
  share <- d$peso_amostral / p$w_fin[idx]
  interp <- sort(unique(d$interprete)); id_i <- match(d$interprete, interp)
  g <- d$bioma; y <- d$acerto

  base <- acc(d$peso_amostral, y, g)
  res <- vector("list", B)
  for (b in seq_len(B)) {
    wp <- pos(W[, b])
    set.seed(semente + ano * 10000L + b)
    mi <- rexp(length(interp)); mi <- mi / mean(mi)
    res[[b]] <- rbind(
      data.table(fonte = "amostragem", replica = b, t(acc(wp[idx] * share, y, g))),
      data.table(fonte = "interpretes", replica = b, t(acc(d$peso_amostral * mi[id_i], y, g))),
      data.table(fonte = "conjunta", replica = b, t(acc(wp[idx] * share * mi[id_i], y, g))))
  }
  R <- melt(rbindlist(res), id.vars = c("fonte", "replica"), variable.name = "bioma", value.name = "acuracia")
  fwrite(R, file.path(dir_out, paste0("replicas_", ano, ".csv")))
  s <- R[, .(media_bootstrap = mean(acuracia), EP = sd(acuracia),
             IC95_inf = quantile(acuracia, .025), IC95_sup = quantile(acuracia, .975)), by = .(fonte, bioma)]
  s[, acuracia := base[as.character(bioma)]]
  s[, margem_erro_95 := 1.96 * EP]
  s[, `:=`(ano = ano, versao = versao, B = B)]
  setcolorder(s, c("ano", "versao", "bioma", "fonte", "acuracia", "margem_erro_95", "EP",
                   "IC95_inf", "IC95_sup", "media_bootstrap", "B"))
  fwrite(s, file.path(dir_out, paste0("resumo_", ano, ".csv")))
  todos[[as.character(ano)]] <- s
  cat(ano, versao, "ok em", round(as.numeric(difftime(Sys.time(), t0, units = "mins")), 1), "min\n")
}
if (length(todos) > 1) fwrite(rbindlist(todos), file.path(dir_out, "resumo_todos_anos.csv"))
