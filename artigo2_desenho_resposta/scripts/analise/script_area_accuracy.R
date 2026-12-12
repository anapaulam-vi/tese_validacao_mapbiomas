# ============================================================
# INTEGRATED LAND COVER VALIDATION ANALYSIS
# IIASA YSSP Brazil
# SURVEY PACKAGE + BOOTSTRAP (CI by replicate quantiles)
# Dataset: Region_Brazil_IIASA_auditado_biomes.csv
# Reference: true_class
#
# CSV FILES: values in PROPORTION (0-1)
# CONSOLE AND PLOTS: values in PERCENTAGE (0-100)
#
# RENAMED METRICS:
# UA -> EA (Evaluators' Accuracy / Evaluators' Accuracy)
# PA -> ES (Evaluators' Sensitivity / Evaluators' Sensitivity)
# CE and OE retained
# ============================================================

if (!require("pacman")) install.packages("pacman")
pacman::p_load(survey, dplyr, tidyr, purrr, tibble, ggplot2, knitr, scales, viridis)

# --- 0. CONFIGURATION ---
data_csv <- "Region_Brazil_IIASA_auditado_biomes.csv"
area_total_km2 <- 8515767
B <- 1000
dir_saida <- "results"
dir.create(dir_saida, showWarnings = FALSE)

areas_biomes <- c(
  "Amazon"       = 4196943,
  "Caatinga"       = 844453,
  "Cerrado"        = 2036448,
  "Atlantic Forest" = 1110182,
  "Pampa"          = 176496,
  "Pantanal"       = 150355
)

data <- read.csv(data_csv, stringsAsFactors = FALSE)
names(data)[names(data) == "true.class"] <- "true_class"
names(data)[names(data) == "Biome"] <- "biome"

# Simplified agreement categories
data$agr_cat <- case_when(
  grepl("^All 4 equal", data$agreement) ~ "Full Agreement (4/4)",
  grepl("^3 equal", data$agreement)     ~ "Majority (3/4)",
  grepl("^Two pairs", data$agreement)   ~ "Two Pairs",
  grepl("^One pair", data$agreement)    ~ "One Pair",
  grepl("^All different", data$agreement) ~ "Completely Divergent",
  TRUE ~ "Others"
)

cat("=== INTEGRATED ANALYSIS - survey + bootstrap ===\n")
cat("Total:", nrow(data), "points\n")
cat("Biomes:", sort(unique(data$biome)), "\n")
cat("Replicates:", B, "\n")
cat("Reference: true_class\n\n")
classes <- sort(unique(data$true_class))
cat("Classes:", classes, "\n\n")

# --- SOURCES (including GE_Info) ---
sources_list <- list(
  list(var = "class_landsat",  lbl = "Landsat"),
  list(var = "class_sentinel", lbl = "Sentinel"),
  list(var = "class_ge",       lbl = "GE"),
  list(var = "class_ge_info",  lbl = "GE_Info")
)

sources_prop <- list(
  Landsat    = "class_landsat",
  Sentinel   = "class_sentinel",
  GE         = "class_ge",
  GE_Info    = "class_ge_info",
  Reference = "true_class"
)

# Brazil bootstrap design
des_orig <- svydesign(ids = ~1, data = data)
des_rep  <- as.svrepdesign(des_orig, type = "bootstrap", replicates = B)

# ============================================================
# AUXILIARY FUNCTIONS - internal values in PROPORTION (0-1)
# ============================================================

estimar_prop_bin <- function(expressao, design, prefixo = "", area = area_total_km2) {
  des_b <- update(design, dummy = eval(parse(text = expressao)))
  obj <- svymean(~dummy, des_b, return.replicates = TRUE, na.rm = TRUE)
  p    <- as.numeric(coef(obj))
  e    <- as.numeric(SE(obj))
  reps <- obj$replicates
  ic_i <- as.numeric(quantile(reps, 0.025, na.rm = TRUE))
  ic_s <- as.numeric(quantile(reps, 0.975, na.rm = TRUE))
  data.frame(
    Nome = prefixo,
    Prop = round(p, 4), EP = round(e, 4),
    IC_inf = round(ic_i, 4), IC_sup = round(ic_s, 4),
    Area_km2 = round(p * area, 0),
    Area_EP = round(e * area, 0),
    Area_ICinf = round(ic_i * area, 0),
    Area_ICsup = round(ic_s * area, 0)
  )
}

estimar_prop_class <- function(coluna, class, design, area = area_total_km2) {
  expr <- paste0("as.numeric(as.character(", coluna, ") == '", class, "')")
  t <- estimar_prop_bin(expr, design, prefixo = class, area = area)
  names(t)[1] <- "Class"
  t
}

# ============================================================
# ACCURACY METRICS - estimate em PROPORCAO (0-1)
# ============================================================

calc_metrics_boot <- function(sub, source, reg_label, B = 1000) {
  sub <- sub %>%
    filter(!is.na(true_class), !is.na(.data[[source]]), !is.na(biome)) %>%
    mutate(ref = true_class, pred = .data[[source]])
  if (nrow(sub) < 3) return(NULL)
  
  classs_m <- sort(unique(c(sub$ref, sub$pred)))
  n_cl <- length(classs_m)
  n_tot <- nrow(sub)
  
  des_orig <- svydesign(ids = ~1, data = sub)
  des_rep  <- as.svrepdesign(des_orig, type = "bootstrap", replicates = B)
  
  resultados <- list()
  
  # OA
  des_rep <- update(des_rep, acerto_global = as.numeric(ref == pred))
  oa <- svymean(~acerto_global, des_rep, return.replicates = TRUE, na.rm = TRUE)
  resultados <- append(resultados, list(tibble(
    region = reg_label, class = "All", referencia = "All", metric = "OA",
    estimate = as.numeric(coef(oa)), se = as.numeric(SE(oa)),
    ci = as.numeric(quantile(oa$replicates, 0.025, na.rm = TRUE)),
    cs = as.numeric(quantile(oa$replicates, 0.975, na.rm = TRUE)),
    n = n_tot
  )))
  
  # EA, ES, CE, OE
  for (i in seq_len(n_cl)) {
    cl_i <- classs_m[i]
    
    # EA
    des_rep <- update(des_rep,
                      num_ea = as.numeric(ref == cl_i & pred == cl_i),
                      den_ea = as.numeric(pred == cl_i))
    if (sum(sub$pred == cl_i) > 0) {
      ea <- svyratio(~num_ea, ~den_ea, des_rep, return.replicates = TRUE, na.rm = TRUE)
      resultados <- append(resultados, list(tibble(
        region = reg_label, class = cl_i, referencia = cl_i, metric = "EA",
        estimate = as.numeric(coef(ea)), se = as.numeric(SE(ea)),
        ci = as.numeric(quantile(ea$replicates, 0.025, na.rm = TRUE)),
        cs = as.numeric(quantile(ea$replicates, 0.975, na.rm = TRUE)),
        n = n_tot
      )))
    }
    
    # ES
    des_rep <- update(des_rep,
                      num_es = as.numeric(ref == cl_i & pred == cl_i),
                      den_es = as.numeric(ref == cl_i))
    if (sum(sub$ref == cl_i) > 0) {
      es <- svyratio(~num_es, ~den_es, des_rep, return.replicates = TRUE, na.rm = TRUE)
      resultados <- append(resultados, list(tibble(
        region = reg_label, class = cl_i, referencia = cl_i, metric = "ES",
        estimate = as.numeric(coef(es)), se = as.numeric(SE(es)),
        ci = as.numeric(quantile(es$replicates, 0.025, na.rm = TRUE)),
        cs = as.numeric(quantile(es$replicates, 0.975, na.rm = TRUE)),
        n = n_tot
      )))
    }
    
    # CE e OE
    for (j in seq_len(n_cl)) {
      if (i == j) next
      ref_j <- classs_m[j]
      
      # CE
      des_rep <- update(des_rep,
                        num_ce = as.numeric(ref == ref_j & pred == cl_i),
                        den_ce = as.numeric(pred == cl_i))
      if (sum(sub$pred == cl_i) > 0) {
        ce <- svyratio(~num_ce, ~den_ce, des_rep, return.replicates = TRUE, na.rm = TRUE)
        resultados <- append(resultados, list(tibble(
          region = reg_label, class = cl_i, referencia = ref_j, metric = "CE",
          estimate = as.numeric(coef(ce)), se = as.numeric(SE(ce)),
          ci = as.numeric(quantile(ce$replicates, 0.025, na.rm = TRUE)),
          cs = as.numeric(quantile(ce$replicates, 0.975, na.rm = TRUE)),
          n = n_tot
        )))
      }
      
      # OE
      des_rep <- update(des_rep,
                        num_oe = as.numeric(ref == ref_j & pred == cl_i),
                        den_oe = as.numeric(ref == ref_j))
      if (sum(sub$ref == ref_j) > 0) {
        oe <- svyratio(~num_oe, ~den_oe, des_rep, return.replicates = TRUE, na.rm = TRUE)
        resultados <- append(resultados, list(tibble(
          region = reg_label, class = cl_i, referencia = ref_j, metric = "OE",
          estimate = as.numeric(coef(oe)), se = as.numeric(SE(oe)),
          ci = as.numeric(quantile(oe$replicates, 0.025, na.rm = TRUE)),
          cs = as.numeric(quantile(oe$replicates, 0.975, na.rm = TRUE)),
          n = n_tot
        )))
      }
    }
  }
  
  # Quantity and Allocation
  rep_wts <- weights(des_rep, type = "replication")
  cm_pt <- table(sub$ref, sub$pred)
  p_pt  <- prop.table(cm_pt)
  pr_pt <- rowSums(p_pt)
  pc_pt <- colSums(p_pt)
  q_pt  <- 0.5 * sum(abs(pr_pt - pc_pt))
  a_pt  <- 0.5 * sum(2 * (pmin(pr_pt, pc_pt) - diag(p_pt)))
  
  boot_q <- apply(rep_wts, 2, function(w) {
    cm_b <- matrix(0, n_cl, n_cl)
    for (k in seq_len(n_tot)) {
      cm_b[match(sub$ref[k], classs_m), match(sub$pred[k], classs_m)] <-
        cm_b[match(sub$ref[k], classs_m), match(sub$pred[k], classs_m)] + w[k]
    }
    0.5 * sum(abs(rowSums(prop.table(cm_b)) - colSums(prop.table(cm_b))))
  })
  
  boot_a <- apply(rep_wts, 2, function(w) {
    cm_b <- matrix(0, n_cl, n_cl)
    for (k in seq_len(n_tot)) {
      cm_b[match(sub$ref[k], classs_m), match(sub$pred[k], classs_m)] <-
        cm_b[match(sub$ref[k], classs_m), match(sub$pred[k], classs_m)] + w[k]
    }
    p_b <- prop.table(cm_b)
    0.5 * sum(2 * (pmin(rowSums(p_b), colSums(p_b)) - diag(p_b)))
  })
  
  resultados <- append(resultados, list(tibble(
    region = reg_label, class = "All", referencia = "All", metric = "QUANTITY",
    estimate = q_pt, se = sd(boot_q, na.rm = TRUE),
    ci = as.numeric(quantile(boot_q, 0.025, na.rm = TRUE)),
    cs = as.numeric(quantile(boot_q, 0.975, na.rm = TRUE)),
    n = n_tot
  )))
  resultados <- append(resultados, list(tibble(
    region = reg_label, class = "All", referencia = "All", metric = "ALLOCATION",
    estimate = a_pt, se = sd(boot_a, na.rm = TRUE),
    ci = as.numeric(quantile(boot_a, 0.025, na.rm = TRUE)),
    cs = as.numeric(quantile(boot_a, 0.975, na.rm = TRUE)),
    n = n_tot
  )))
  
  bind_rows(resultados)
}

# ============================================================
# PART 1+2: CONSOLIDATED PROPORTIONS (Brazil + Biomes)
# Single output: 01_proportions_consolidated.csv
# ============================================================

cat("========== PART 1+2: CONSOLIDATED PROPORTIONS ==========\n\n")

# --- Brazil ---
cat(">>> Brazil ---\n")
lista_prop_br <- list()
for (nm in names(sources_prop)) {
  cat("---", nm, "---\n")
  tab <- do.call(rbind, lapply(classs, function(cl)
    estimar_prop_class(sources_prop[[nm]], cl, des_rep, area = area_total_km2)))
  tab <- tab %>% arrange(desc(Prop))
  tab_disp <- tab %>%
    mutate(across(c(Prop, EP, IC_inf, IC_sup), ~ round(. * 100, 2)))
  print(kable(tab_disp, digits = c(0, 2, 2, 2, 2, 0, 0, 0, 0), caption = nm))
  cat("\n")
  tab$Source  <- nm
  tab$Regiao <- "Brazil"
  lista_prop_br[[nm]] <- tab
}
prop_Brazil <- bind_rows(lista_prop_br)

# --- Biomes ---
cat("\n>>> Biomes ---\n")
prop_biomes <- list()
for (b in unique(data$biome)) {
  sub <- subset(data, biome == b)
  area_b <- areas_biomes[b]
  db_orig <- svydesign(ids = ~1, data = sub)
  db_rep  <- as.svrepdesign(db_orig, type = "bootstrap", replicates = B)
  cat("\n>>>", b, "(", nrow(sub), "pts | area:", area_b, "km2) ---\n\n")
  
  for (nm in names(sources_prop)) {
    cat(nm, ":\n")
    tab <- do.call(rbind, lapply(classs, function(cl)
      estimar_prop_class(sources_prop[[nm]], cl, db_rep, area = area_b)))
    tab <- tab %>% arrange(desc(Prop))
    tab_disp <- tab %>%
      mutate(across(c(Prop, EP, IC_inf, IC_sup), ~ round(. * 100, 2)))
    print(kable(tab_disp, digits = c(0, 2, 2, 2, 2, 0, 0, 0, 0)))
    cat("\n")
    tab$Source  <- nm
    tab$Regiao <- b
    prop_biomes[[length(prop_biomes) + 1]] <- tab
  }
}
prop_biomes_df <- bind_rows(prop_biomes)

# --- Consolidation ---
prop_consolidated <- bind_rows(prop_Brazil, prop_biomes_df)
write.csv(prop_consolidated,
          file.path(dir_saida, "01_proportions_consolidated.csv"),
          row.names = FALSE)
cat("File saved: 01_proportions_consolidated.csv (Brazil + 6 biomes)\n\n")

# ============================================================
# PART 3: ACCURACY METRICS (EA, ES, CE, OE)
# ============================================================

cat("========== PART 3: ACCURACY METRICS ==========\n\n")
regioes <- c(sort(unique(data$biome)), "Brazil")
resultados_met <- list()
for (reg in regioes) {
  cat("Processing", reg, "...\n")
  sub_reg <- if (reg == "Brazil") data else filter(data, biome == reg)
  for (src in sources_list) {
    out <- calc_metrics_boot(sub_reg, src$var, reg, B = B)
    if (!is.null(out)) {
      out$source <- src$lbl
      resultados_met[[length(resultados_met) + 1]] <- out
    }
  }
}
metricas_completas <- bind_rows(resultados_met) %>%
  mutate(year = 2024) %>%
  select(year, region, class, referencia, metric,
         estimate, se, ci, cs, n, source) %>%
  arrange(region, source, metric, class, referencia)

cat("Total rows:", nrow(metricas_completas), "\n\n")
write.csv(metricas_completas,
          file.path(dir_saida, "03_metrics_boot_survey_format.csv"),
          row.names = FALSE, fileEncoding = "UTF-8")

# --- 3a. OA Brazil ---
cat("--- OA - Brazil (%)\n")
oa_Brazil <- metricas_completas %>%
  filter(metric == "OA", region == "Brazil") %>%
  select(source, estimate, se, ci, cs) %>%
  mutate(across(c(estimate, se, ci, cs), ~ round(. * 100, 2)))
names(oa_Brazil) <- c("Source", "OA(%)", "EP", "IC_inf", "IC_sup")
print(kable(oa_Brazil, digits = 2, caption = "OA - Brazil (%)"))

# --- 3b. OA por biome ---
cat("\n--- OA by Biome (%)\n")
oa_biome <- metricas_completas %>%
  filter(metric == "OA", region != "Brazil") %>%
  select(source, region, estimate, se, ci, cs) %>%
  mutate(across(c(estimate, se, ci, cs), ~ round(. * 100, 2))) %>%
  rename(OA = estimate, EP = se, IC_inf = ci, IC_sup = cs)
print(kable(oa_biome, digits = 2, caption = "OA by Biome (%)"))

# --- 3c. EA/ES Brazil ---
cat("\n--- EA/ES - Brazil (%)\n")
ea_es_Brazil <- metricas_completas %>%
  filter(metric %in% c("EA", "ES"), region == "Brazil") %>%
  mutate(across(c(estimate, se, ci, cs), ~ round(. * 100, 2))) %>%
  select(source, class, metric, EA_ES = estimate, EP = se,
         IC_inf = ci, IC_sup = cs)
print(kable(ea_es_Brazil, digits = 2, caption = "EA and ES - Brazil (%)"))

# --- 3d. Quantity/Allocation Brazil ---
cat("\n--- Quantity and Allocation - Brazil (%)\n")
qa_Brazil <- metricas_completas %>%
  filter(metric %in% c("QUANTITY", "ALLOCATION"), region == "Brazil") %>%
  mutate(across(c(estimate, se, ci, cs), ~ round(. * 100, 4))) %>%
  select(source, metric, estimate, EP = se, IC_inf = ci, IC_sup = cs)
names(qa_Brazil)[names(qa_Brazil) == "estimate"] <- "Q_A"
print(kable(qa_Brazil, digits = 4, caption = "Quantity/Allocation - Brazil (%)"))

# ============================================================
# PART 4: CONSOLIDATED SIMPLIFIED AGREEMENT
# Single output: 04_agreement_simplifiedo_consolidated.csv
# ============================================================

cat("========== PART 4: CONSOLIDATED SIMPLIFIED AGREEMENT ==========\n\n")
cats_simpl <- c("Full Agreement (4/4)", "Majority (3/4)",
                "Two Pairs", "One Pair", "Completely Divergent")

# --- Brazil ---
cat("--- Simplified Agreement - Brazil\n")
tab_agr_simpl_br <- do.call(rbind, lapply(cats_simpl, function(cat) {
  expr <- paste0("as.numeric(agr_cat == '", cat, "')")
  estimar_prop_bin(expr, des_rep, prefixo = cat, area = area_total_km2)
})) %>% arrange(desc(Prop))
tab_agr_simpl_br$Regiao <- "Brazil"

tab_disp <- tab_agr_simpl_br %>%
  mutate(across(c(Prop, EP, IC_inf, IC_sup), ~ round(. * 100, 2)))
print(kable(tab_disp, digits = c(0, 2, 2, 2, 2, 0, 0, 0, 0),
            caption = "Simplified agreement - Brazil (%)"))

# --- Biomes ---
cat("\n--- Simplified Agreement by Biome\n")
agr_simpl_bi <- list()
for (b in unique(data$biome)) {
  sub <- subset(data, biome == b)
  area_b <- areas_biomes[b]
  db_orig <- svydesign(ids = ~1, data = sub)
  db_rep  <- as.svrepdesign(db_orig, type = "bootstrap", replicates = B)
  for (cat in cats_simpl) {
    expr <- paste0("as.numeric(agr_cat == '", cat, "')")
    t <- estimar_prop_bin(expr, db_rep, prefixo = cat, area = area_b)
    t$Regiao <- b
    agr_simpl_bi[[length(agr_simpl_bi) + 1]] <- t
  }
}
agr_simpl_biome <- bind_rows(agr_simpl_bi)

for (b in unique(agr_simpl_biome$Regiao)) {
  cat("\n>>>", b, "---\n")
  sub_tab <- subset(agr_simpl_biome, Regiao == b) %>% arrange(desc(Prop))
  sub_tab_disp <- sub_tab %>%
    mutate(across(c(Prop, EP, IC_inf, IC_sup), ~ round(. * 100, 2)))
  print(kable(sub_tab_disp, digits = c(0, 2, 2, 2, 2, 0, 0, 0, 0)))
  cat("\n")
}

# --- Consolidation ---
agr_simpl_consolidated <- bind_rows(tab_agr_simpl_br, agr_simpl_biome)
write.csv(agr_simpl_consolidated,
          file.path(dir_saida, "04_agreement_simplified_consolidated.csv"),
          row.names = FALSE)
cat("File saved: 04_agreement_simplified_consolidated.csv\n\n")

# ============================================================
# PART 5: CONSOLIDATED FULL AGREEMENT
# Single output: 05_agreement_completed_consolidated.csv
# ============================================================

cat("========== PART 5: CONSOLIDATED FULL AGREEMENT ==========\n\n")
cats_completas <- names(table(data$agreement))

# --- Brazil ---
cat("--- Full Agreement - Brazil\n")
tab_agr_compl_br <- do.call(rbind, lapply(cats_completas, function(cat) {
  expr <- paste0("as.numeric(agreement == '", cat, "')")
  estimar_prop_bin(expr, des_rep, prefixo = cat, area = area_total_km2)
})) %>% arrange(desc(Prop))
tab_agr_compl_br$Regiao <- "Brazil"

tab_disp <- tab_agr_compl_br %>%
  mutate(across(c(Prop, EP, IC_inf, IC_sup), ~ round(. * 100, 2)))
print(kable(tab_disp, digits = c(0, 2, 2, 2, 2, 0, 0, 0, 0),
            caption = "15 agreement categories - Brazil (%)"))

# --- Biomes ---
cat("\n--- Full Agreement by Biome\n")
agr_compl_bi <- list()
for (b in unique(data$biome)) {
  sub <- subset(data, biome == b)
  area_b <- areas_biomes[b]
  db_orig <- svydesign(ids = ~1, data = sub)
  db_rep  <- as.svrepdesign(db_orig, type = "bootstrap", replicates = B)
  for (cat in cats_completas) {
    expr <- paste0("as.numeric(agreement == '", cat, "')")
    t <- estimar_prop_bin(expr, db_rep, prefixo = cat, area = area_b)
    t$Regiao <- b
    agr_compl_bi[[length(agr_compl_bi) + 1]] <- t
  }
}
agr_compl_biome <- bind_rows(agr_compl_bi)

for (b in unique(agr_compl_biome$Regiao)) {
  cat("\n>>>", b, "---\n")
  sub_tab <- subset(agr_compl_biome, Regiao == b) %>% arrange(desc(Prop))
  sub_tab_disp <- sub_tab %>%
    mutate(across(c(Prop, EP, IC_inf, IC_sup), ~ round(. * 100, 2)))
  print(kable(sub_tab_disp, digits = c(0, 2, 2, 2, 2, 0, 0, 0, 0)))
  cat("\n")
}

# --- Consolidation ---
agr_compl_consolidated <- bind_rows(tab_agr_compl_br, agr_compl_biome)
write.csv(agr_compl_consolidated,
          file.path(dir_saida, "05_agreement_completed_consolidated.csv"),
          row.names = FALSE)
cat("File saved: 05_agreement_completed_consolidated.csv\n\n")

# ============================================================
# PART 6: PLOTS (always in PERCENTAGE)
# ============================================================

cat("========== PART 6: PLOTS ==========\n\n")

pct_plot <- function(df) {
  df %>% mutate(across(c(Prop, EP, IC_inf, IC_sup), ~ . * 100))
}

### 6a. Brazil - 5 sources
pf <- do.call(rbind, lapply(names(sources_prop), function(nm) {
  do.call(rbind, lapply(classs, function(cl) {
    t <- estimar_prop_class(sources_prop[[nm]], cl, des_rep, area = area_total_km2)
    t$Source <- nm
    t
  }))
})) %>% pct_plot()

p1 <- ggplot(pf, aes(x = Class, y = Prop, fill = Source)) +
  geom_bar(stat = "identity", position = position_dodge(0.9), width = 0.85) +
  geom_errorbar(aes(ymin = IC_inf, ymax = IC_sup),
                position = position_dodge(0.9), width = 0.3) +
  labs(title = "Land Cover Proportion by Source - Brazil (IC 95%)",
       x = "Class", y = "Proportion (%)", fill = "Source") +
  theme_minimal() +
  theme(axis.text.x = element_text(angle = 45, hjust = 1))
ggsave(file.path(dir_saida, "g06_proportions_Brazil.png"), p1,
       width = 14, height = 8, dpi = 300)

### 6b. OA por biome
p2 <- ggplot(oa_biome, aes(x = region, y = OA, fill = source)) +
  geom_bar(stat = "identity", position = position_dodge(0.9), width = 0.7) +
  geom_errorbar(aes(ymin = IC_inf, ymax = IC_sup),
                position = position_dodge(0.9), width = 0.3) +
  geom_text(aes(label = paste0(round(OA, 1), "%")),
            position = position_dodge(0.9), vjust = -0.5, size = 3) +
  ylim(0, 105) +
  labs(title = "Overall Accuracy (OA) by Biome and Source (IC 95%)",
       x = "Biome", y = "OA (%)", fill = "Source") +
  theme_minimal()
ggsave(file.path(dir_saida, "g07_oa_biomes.png"), p2,
       width = 12, height = 7, dpi = 300)

### 6c. EA vs ES (scatterplot)
ea_es_wide <- ea_es_Brazil %>%
  select(source, class, metric, EA_ES) %>%
  pivot_wider(names_from = metric, values_from = EA_ES)

p3 <- ggplot(ea_es_wide, aes(x = EA, y = ES, color = source, shape = class)) +
  geom_point(size = 3, alpha = 0.8) +
  geom_abline(intercept = 0, slope = 1, linetype = "dashed", color = "gray50") +
  coord_fixed(xlim = c(0, 100), ylim = c(0, 100)) +
  labs(title = "EA vs ES by Class and Source - Brazil",
       x = "Evaluators' Accuracy - EA (%)",
       y = "Evaluators' Sensitivity - ES (%)",
       color = "Source", shape = "Class") +
  theme_minimal()
ggsave(file.path(dir_saida, "g08_ea_vs_es.png"), p3,
       width = 9, height = 7, dpi = 300)

### 6d. Quantity vs Allocation
qa_plot <- metricas_completas %>%
  filter(metric %in% c("QUANTITY", "ALLOCATION"), region != "Brazil") %>%
  mutate(est_pct = estimate * 100,
         ci_pct = ci * 100,
         cs_pct = cs * 100)

p4 <- ggplot(qa_plot, aes(x = region, y = est_pct, fill = metric)) +
  geom_bar(stat = "identity", position = "dodge", width = 0.7) +
  geom_errorbar(aes(ymin = ci_pct, ymax = cs_pct),
                position = position_dodge(0.7), width = 0.3) +
  facet_wrap(~source) +
  labs(title = "Error Decomposition: Quantity vs Allocation",
       subtitle = "Percentage points of disagreement",
       x = "Biome", y = "Discordancia (p.p.)", fill = "Componente") +
  theme_minimal() +
  theme(axis.text.x = element_text(angle = 45, hjust = 1))
ggsave(file.path(dir_saida, "g09_quantity_allocation.png"), p4,
       width = 14, height = 8, dpi = 300)

### 6e. Simplified agreement
p5_data <- tab_agr_simpl_br %>%
  mutate(across(c(Prop, EP, IC_inf, IC_sup), ~ . * 100)) %>%
  mutate(Nome = factor(Nome,
                       levels = rev(c("Full Agreement (4/4)", "Majority (3/4)",
                                      "Two Pairs", "One Pair", "Completely Divergent"))))

p5 <- ggplot(p5_data, aes(x = Nome, y = Prop, fill = Nome)) +
  geom_bar(stat = "identity") +
  geom_errorbar(aes(ymin = IC_inf, ymax = IC_sup), width = 0.2) +
  geom_text(aes(label = paste0(round(Prop, 1), "%")), hjust = -0.2, size = 3.5) +
  coord_flip() +
  scale_fill_brewer(palette = "RdYlGn", direction = -1) +
  labs(title = "Consensus among the 4 Sources - Brazil (IC 95%)",
       x = "", y = "Proportion (%)") +
  theme_minimal() +
  theme(legend.position = "none")
ggsave(file.path(dir_saida, "g10_agreement_simplifiedo.png"), p5,
       width = 10, height = 6, dpi = 300)

### 6f. Stacked agreement by biome
p6 <- agr_simpl_biome %>%
  mutate(across(c(Prop, EP, IC_inf, IC_sup), ~ . * 100)) %>%
  mutate(Nome = factor(Nome,
                       levels = rev(c("Full Agreement (4/4)", "Majority (3/4)",
                                      "Two Pairs", "One Pair", "Completely Divergent")))) %>%
  ggplot(aes(x = Regiao, y = Prop, fill = Nome)) +
  geom_bar(stat = "identity") +
  scale_fill_brewer(palette = "RdYlGn", direction = -1) +
  labs(title = "Consensus among the 4 Sources por Biome",
       x = "Biome", y = "Proportion (%)", fill = "Consensus Level") +
  theme_minimal()
ggsave(file.path(dir_saida, "g11_agreement_biomes.png"), p6,
       width = 12, height = 7, dpi = 300)

### 6g. EA/ES by class
ea_es_plot <- ea_es_Brazil %>%
  mutate(Source_Metric = paste(source, metric, sep = " - "))

p7 <- ggplot(ea_es_plot %>% filter(!class %in% c("mixed","Not sure")), aes(x = class, y = EA_ES, fill = Source_Metric)) +
  geom_bar(stat = "identity", position = position_dodge(0.9), width = 0.8) +
  geom_errorbar(aes(ymin = IC_inf, ymax = IC_sup),
                position = position_dodge(0.9), width = 0.3) +
  labs(title = "EA and ES per Class - Brazil (IC 95% bootstrap)",
       x = "Class", y = "Percentage (%)", fill = "Source - Metric") +
  theme_minimal() +
  theme(axis.text.x = element_text(angle = 45, hjust = 1))
ggsave(file.path(dir_saida, "g12_ea_es_class.png"), p7,
       width = 14, height = 8, dpi = 300)


#################################################
### 6g. EA/ES por classe e bioma

biomes <- c(
  "Amazon",
  "Atlantic Forest",
  "Caatinga",
  "Cerrado",
  "Pampa",
  "Pantanal"
)

ea_es_biomas <- metricas_completas %>%
  filter(
    metric %in% c("EA", "ES"),
    region %in% biomes,
    !class %in% c("mixed", "Not sure")
  ) %>%
  mutate(
    across(c(estimate, se, ci, cs), ~ round(.x * 100, 2)),
    region = factor(region, levels = biomes),
    Source_Metric = paste(source, metric, sep = " - ")
  ) %>%
  select(
    region,
    source,
    class,
    metric,
    Source_Metric,
    EA_ES = estimate,
    EP = se,
    IC_inf = ci,
    IC_sup = cs
  )

# Visualizar a tabela
print(
  kable(
    ea_es_biomas,
    digits = 2,
    caption = "EA and ES by class and biome (%)"
  )
)

# Gráfico com seis painéis, um abaixo do outro
p7_biomas <- ggplot(
  ea_es_biomas,
  aes(
    x = class,
    y = EA_ES,
    fill = Source_Metric
  )
) +
  geom_col(
    position = position_dodge(width = 0.9),
    width = 0.8
  ) +
  geom_errorbar(
    aes(
      ymin = IC_inf,
      ymax = IC_sup,
      group = Source_Metric
    ),
    position = position_dodge(width = 0.9),
    width = 0.3,
    linewidth = 0.4
  ) +
  facet_wrap(~ region, ncol = 1) +
  labs(
    title = "EA and ES per Class and Biome",
    subtitle = "95% bootstrap confidence intervals",
    x = "Class",
    y = "Percentage (%)",
    fill = "Source - Metric"
  ) +
  theme_minimal() +
  theme(
    axis.text.x = element_text(
      angle = 45,
      hjust = 1
    ),
    strip.text = element_text(
      face = "bold",
      size = 12
    ),
    strip.background = element_rect(
      fill = "grey90",
      colour = NA
    ),
    panel.spacing = unit(1.2, "lines"),
    legend.position = "bottom"
  )

p7_biomas

ggsave(
  filename = file.path(dir_saida, "g12_ea_es_class_biomes.png"),
  plot = p7_biomas,
  width = 14,
  height = 18,
  dpi = 300,
  bg = "white"
)

### Média de EA e ES por classe e bioma

### Média de EA e ES por classe, bioma e fonte

ea_es_media_biomes <- metricas_completas %>%
  filter(
    metric %in% c("EA", "ES"),
    region %in% biomes,
    !class %in% c("mixed", "Not sure")
  ) %>%
  mutate(
    across(c(estimate, se, ci, cs), ~ .x * 100),
    region = factor(region, levels = biomes),
    source = factor(
      source,
      levels = c("Landsat", "Sentinel", "GE", "GE_Info")
    )
  ) %>%
  group_by(region, source, class) %>%
  summarise(
    Media_EA_ES = mean(estimate, na.rm = TRUE),
    EP = mean(se, na.rm = TRUE),
    IC_inf = mean(ci, na.rm = TRUE),
    IC_sup = mean(cs, na.rm = TRUE),
    .groups = "drop"
  )

# Tabela
print(
  kable(
    ea_es_media_biomes,
    digits = 2,
    caption = "Mean EA and ES by class, biome and source (%)"
  )
)

# Gráfico
p7_media_biomes <- ggplot(
  ea_es_media_biomes,
  aes(
    x = class,
    y = Media_EA_ES,
    fill = source
  )
) +
  geom_col(
    position = position_dodge(width = 0.9),
    width = 0.8
  ) +
  geom_errorbar(
    aes(
      ymin = IC_inf,
      ymax = IC_sup,
      group = source
    ),
    position = position_dodge(width = 0.9),
    width = 0.3,
    linewidth = 0.4
  ) +
  facet_wrap(
    ~ region,
    ncol = 1,
    scales = "fixed"
  ) +
  labs(
    title = "Mean EA and ES per Class and Biome",
    subtitle = "95% bootstrap confidence intervals",
    x = "Class",
    y = "Percentage (%)",
    fill = "Source"
  ) +
  theme_minimal() +
  theme(
    axis.text.x = element_text(
      angle = 45,
      hjust = 1
    ),
    strip.text = element_text(
      face = "bold",
      size = 12
    ),
    strip.background = element_rect(
      fill = "grey90",
      colour = NA
    ),
    panel.spacing = unit(1.2, "lines"),
    legend.position = "bottom"
  )

p7_media_biomes

ggsave(
  filename = file.path(
    dir_saida,
    "g13_mean_ea_es_class_biomes_source.png"
  ),
  plot = p7_media_biomes,
  width = 14,
  height = 18,
  dpi = 300,
  bg = "white"
)


#############################################


### 6h. Top 10 Agreement
top10 <- tab_agr_compl_br %>%
  mutate(across(c(Prop, EP, IC_inf, IC_sup), ~ . * 100)) %>%
  slice_max(Prop, n = 10)

p8 <- ggplot(top10, aes(x = reorder(Nome, Prop), y = Prop, fill = Prop)) +
  geom_bar(stat = "identity") +
  geom_errorbar(aes(ymin = IC_inf, ymax = IC_sup), width = 0.2) +
  geom_text(aes(label = paste0(round(Prop, 1), "%")), hjust = -0.1, size = 3) +
  coord_flip() +
  scale_fill_gradient(low = "tomato", high = "steelblue") +
  labs(title = "Agreement - Top 10 Patterns (IC 95% bootstrap)",
       x = "", y = "Proportion (%)") +
  theme_minimal() +
  theme(legend.position = "none")
ggsave(file.path(dir_saida, "g13_agreement_top10.png"), p8,
       width = 12, height = 7, dpi = 300)

# ============================================================
# PART 7: SUMMARY TABLE - Brazil
# ============================================================

cat("\n\n========== PART 7: SUMMARY TABLE - Brazil ==========\n\n")
resumo <- expand.grid(Class = classs, Source = names(sources_prop),
                      stringsAsFactors = FALSE)
for (i in 1:nrow(resumo)) {
  col <- sources_prop[[resumo$Source[i]]]
  cl  <- resumo$Class[i]
  expr <- paste0("as.numeric(as.character(", col, ") == '", cl, "')")
  des_b <- update(des_rep, dummy = eval(parse(text = expr)))
  obj   <- svymean(~dummy, des_b, return.replicates = TRUE, na.rm = TRUE)
  p     <- as.numeric(coef(obj))
  reps  <- obj$replicates
  resumo$Prop[i] <- round(p, 4)
  resumo$IC[i] <- paste0("[", round(quantile(reps, 0.025), 4),
                         "; ", round(quantile(reps, 0.975), 4), "]")
}
resumo_disp <- resumo %>% mutate(Prop = round(Prop * 100, 1))

r1 <- resumo_disp %>% select(Class, Source, Prop) %>%
  pivot_wider(names_from = Source, values_from = Prop)
r2 <- resumo %>% select(Class, Source, IC) %>%
  pivot_wider(names_from = Source, values_from = IC)

print(kable(r1, digits = 1, caption = "Proportion (%) by class and source - Brazil"))
write.csv(r1, file.path(dir_saida, "06_summary_table_prop.csv"), row.names = FALSE)
print(kable(r2, caption = "IC 95% bootstrap by class and source - Brazil"))
write.csv(r2, file.path(dir_saida, "06_summary_table_ic.csv"), row.names = FALSE)

# ============================================================
# PART 8: ANALYSIS OF THE VARIABLE "reason" - CATEGORIZATION AND PROPORTIONS
# ============================================================

cat("\n\n========== PART 8: REASONS FOR DISAGREEMENT (reason) ==========\n\n")

# --- Categorization of the 96 reasons ---
classificar_reason <- function(r) {
  if (is.na(r) | r == "") return("None")
  
  padroes <- c("resolution", "mistake", "lack", "change", "mixed")
  encontrados <- sapply(padroes, function(p) grepl(p, r, fixed = TRUE))
  n_encontrados <- sum(encontrados)
  
  if (n_encontrados == 0) return("Others")
  if (n_encontrados >= 2) return("Combined")
  
  if (encontrados["resolution"]) return("Spatial resolution")
  if (encontrados["mistake"])    return("Interpreter error")
  if (encontrados["lack"])       return("Lack of information")
  if (encontrados["change"])     return("Temporal change")
  if (encontrados["mixed"])      return("Mixed")
  
  return("Others")
}

data$reason_cat <- sapply(data$reason, classificar_reason)

cat("Distribution of reason categories:\n")
print(table(data$reason_cat))

cats_reason <- c("None", "Interpreter error", "Lack of information",
                 "Spatial resolution", "Combined", "Mixed",
                 "Temporal change", "Others")
cats_reason <- intersect(cats_reason, unique(data$reason_cat))

des_orig <- svydesign(ids = ~1, data = data)
des_rep  <- as.svrepdesign(des_orig, type = "bootstrap", replicates = B)

# --- 8a. Reason proportions - Brazil ---
cat("\n--- Part 8a. Proportions das reason categories - Brazil ---\n\n")

tab_reason_br <- do.call(rbind, lapply(cats_reason, function(cat) {
  expr <- paste0("as.numeric(reason_cat == '", cat, "')")
  estimar_prop_bin(expr, des_rep, prefixo = cat, area = area_total_km2)
})) %>% arrange(desc(Prop))

tab_reason_br_disp <- tab_reason_br %>%
  mutate(across(c(Prop, EP, IC_inf, IC_sup), ~ round(. * 100, 2)))
print(kable(tab_reason_br_disp, digits = c(0, 2, 2, 2, 2, 0, 0, 0, 0),
            caption = "Categorys de reason - Brazil (%)"))
write.csv(tab_reason_br,
          file.path(dir_saida, "07_proportions_reason_Brazil.csv"),
          row.names = FALSE)

# --- 8b. Reason proportions por Biome ---
cat("\n--- Part 8b. Proportions das reason categories por Biome ---\n\n")

tab_reason_bi <- list()
for (b in unique(data$biome)) {
  sub <- subset(data, biome == b)
  area_b <- areas_biomes[b]
  db_orig <- svydesign(ids = ~1, data = sub)
  db_rep  <- as.svrepdesign(db_orig, type = "bootstrap", replicates = B)
  
  cat("\n>>>", b, "(", nrow(sub), "pts | area:", area_b, "km2) ---\n\n")
  
  for (cat in cats_reason) {
    expr <- paste0("as.numeric(reason_cat == '", cat, "')")
    t <- estimar_prop_bin(expr, db_rep, prefixo = cat, area = area_b)
    t$Regiao <- b
    tab_reason_bi[[length(tab_reason_bi) + 1]] <- t
  }
}
tab_reason_biome <- bind_rows(tab_reason_bi)

for (b in unique(tab_reason_biome$Regiao)) {
  sub_tab <- subset(tab_reason_biome, Regiao == b) %>% arrange(desc(Prop))
  sub_tab_disp <- sub_tab %>%
    mutate(across(c(Prop, EP, IC_inf, IC_sup), ~ round(. * 100, 2)))
  print(kable(sub_tab_disp, digits = c(0, 2, 2, 2, 2, 0, 0, 0, 0)))
  cat("\n")
}
write.csv(tab_reason_biome,
          file.path(dir_saida, "07_proportions_reason_biomes.csv"),
          row.names = FALSE)

# ============================================================
# PART 9: CROSS-TABLE REASON x AGREEMENT
# ============================================================

cat("========== PART 9: CROSS-TABLE REASON x AGREEMENT ==========\n\n")

cats_agr <- c("Full Agreement (4/4)", "Majority (3/4)",
              "Two Pairs", "One Pair", "Completely Divergent")
cats_agr <- intersect(cats_agr, unique(data$agr_cat))

cruzada_list <- list()
for (agr in cats_agr) {
  for (rc in cats_reason) {
    expr <- paste0("as.numeric(agr_cat == '", agr, "' & reason_cat == '", rc, "')")
    t <- estimar_prop_bin(expr, des_rep,
                          prefixo = paste0(agr, " || ", rc),
                          area = area_total_km2)
    t$agreement  <- agr
    t$reason_cat <- rc
    cruzada_list[[length(cruzada_list) + 1]] <- t
  }
}
cruzada_df <- bind_rows(cruzada_list)

cruzada_wide <- cruzada_df %>%
  select(agreement, reason_cat, Prop) %>%
  pivot_wider(names_from = reason_cat, values_from = Prop, values_fill = 0)

cruzada_disp <- cruzada_wide
cols_pct <- setdiff(names(cruzada_disp), "agreement")
cruzada_disp[cols_pct] <- lapply(cruzada_disp[cols_pct], function(x) round(x * 100, 2))
print(kable(cruzada_disp, digits = 2, caption = "Reason x Agreement - Brazil (%)"))
write.csv(cruzada_df,
          file.path(dir_saida, "08_reason_agreement_cruzada.csv"),
          row.names = FALSE)

# ============================================================
# PART 10: DECOMPOSITION - WITHIN EACH AGREEMENT,
#           WHAT IS THE PROPORTION OF EACH REASON?
# ============================================================

cat("\n========== PART 10: REASON DECOMPOSITION WITHIN AGREEMENT ==========\n\n")

decomp_list <- list()
for (agr in cats_agr) {
  den_expr <- paste0("as.numeric(agr_cat == '", agr, "')")
  den_orig <- update(des_rep, den = eval(parse(text = den_expr)))
  den_obj  <- svymean(~den, den_orig, na.rm = TRUE)
  den_val  <- as.numeric(coef(den_obj))
  
  if (den_val == 0) next
  
  for (rc in cats_reason) {
    num_expr <- paste0("as.numeric(agr_cat == '", agr, "' & reason_cat == '", rc, "')")
    num_orig <- update(des_rep, num = eval(parse(text = num_expr)))
    
    ratio_obj <- tryCatch(
      svyratio(~num, ~den, des_rep, return.replicates = TRUE, na.rm = TRUE),
      error = function(e) NULL
    )
    
    if (!is.null(ratio_obj)) {
      est  <- as.numeric(coef(ratio_obj))
      se   <- as.numeric(SE(ratio_obj))
      reps <- ratio_obj$replicates
      ic_i <- as.numeric(quantile(reps, 0.025, na.rm = TRUE))
      ic_s <- as.numeric(quantile(reps, 0.975, na.rm = TRUE))
    } else {
      est <- 0; se <- 0; ic_i <- 0; ic_s <- 0
    }
    
    decomp_list[[length(decomp_list) + 1]] <- data.frame(
      agreement  = agr,
      reason_cat = rc,
      Prop   = round(est, 4),
      EP     = round(se, 4),
      IC_inf = round(ic_i, 4),
      IC_sup = round(ic_s, 4),
      stringsAsFactors = FALSE
    )
  }
}
decomp_df <- bind_rows(decomp_list)

cat("Decomposition - within each agreement, proportion of each reason:\n")
for (agr in cats_agr) {
  cat("\n>>>", agr, "---\n")
  sub_tab <- subset(decomp_df, agreement == agr & Prop > 0) %>% arrange(desc(Prop))
  if (nrow(sub_tab) > 0) {
    sub_disp <- sub_tab %>%
      mutate(across(c(Prop, EP, IC_inf, IC_sup), ~ round(. * 100, 2)))
    print(kable(sub_disp, digits = 2))
  }
}
write.csv(decomp_df,
          file.path(dir_saida, "09_reason_decomposition_agreement.csv"),
          row.names = FALSE)

# ============================================================
# PART 11: REASON PLOTS
# ============================================================

cat("\n========== PART 11: REASON PLOTS ==========\n\n")

### g14 - Reasons Brazil
g14_data <- tab_reason_br %>%
  filter(Nome != "None") %>%
  mutate(across(c(Prop, EP, IC_inf, IC_sup), ~ . * 100)) %>%
  arrange(desc(Prop))

if (nrow(g14_data) > 0) {
  g14 <- ggplot(g14_data, aes(x = reorder(Nome, Prop), y = Prop, fill = Nome)) +
    geom_bar(stat = "identity", width = 0.75) +
    geom_errorbar(aes(ymin = IC_inf, ymax = IC_sup), width = 0.2) +
    geom_text(aes(label = paste0(round(Prop, 1), "%")), hjust = -0.1, size = 3.5) +
    coord_flip() +
    scale_fill_viridis_d() +
    labs(title = "Reasons for Disagreement among Interpreters - Brazil (IC 95%)",
         subtitle = "Excluding full-agreement cases (None)",
         x = "", y = "Proportion (%)") +
    theme_minimal() +
    theme(legend.position = "none",
          plot.title = element_text(size = 14, face = "bold"))
  ggsave(file.path(dir_saida, "g14_reason_Brazil.png"), g14,
         width = 11, height = 7, dpi = 300)
}

### g15 - Reasons by Biome (stacked)
g15_data <- tab_reason_biome %>%
  mutate(across(c(Prop, EP, IC_inf, IC_sup), ~ . * 100)) %>%
  mutate(Nome = factor(Nome,
                       levels = rev(c("None", "Interpreter error", "Lack of information",
                                      "Spatial resolution", "Combined", "Mixed",
                                      "Temporal change", "Others"))))

if (nrow(g15_data) > 0) {
  g15 <- ggplot(g15_data, aes(x = Regiao, y = Prop, fill = Nome)) +
    geom_bar(stat = "identity") +
    scale_fill_brewer(palette = "Spectral", direction = -1) +
    labs(title = "Reasons de Discordancia por Biome",
         x = "Biome", y = "Proportion (%)", fill = "Category") +
    theme_minimal() +
    theme(axis.text.x = element_text(angle = 45, hjust = 1),
          plot.title = element_text(size = 14, face = "bold"))
  ggsave(file.path(dir_saida, "g15_reason_biomes.png"), g15,
         width = 12, height = 7, dpi = 300)
}

### g16 - Reasons within each Agreement (stacked)
g16_data <- decomp_df %>%
  filter(Prop > 0) %>%
  mutate(across(c(Prop, EP, IC_inf, IC_sup), ~ . * 100))

if (nrow(g16_data) > 0) {
  g16_data$reason_cat <- factor(g16_data$reason_cat,
                                levels = rev(c("None", "Interpreter error", "Lack of information",
                                               "Spatial resolution", "Combined", "Mixed",
                                               "Temporal change", "Others")))
  
  g16 <- ggplot(g16_data, aes(x = agreement, y = Prop, fill = reason_cat)) +
    geom_bar(stat = "identity") +
    scale_fill_brewer(palette = "Spectral", direction = -1) +
    labs(title = "Decomposition: Reasons within each Agreement Level",
         subtitle = "Proportion of each reason within each agreement category",
         x = "Agreement Level (agreement)", y = "Proportion (%)",
         fill = "Reason Category") +
    theme_minimal() +
    theme(axis.text.x = element_text(angle = 30, hjust = 1),
          plot.title = element_text(size = 14, face = "bold"))
  ggsave(file.path(dir_saida, "g16_reason_agreement.png"), g16,
         width = 12, height = 7, dpi = 300)
}

### g17 - Reasons by Biome e Agreement (faceted) *** CORRECTED ***
decomp_bi_list <- list()
for (b in unique(data$biome)) {
  sub <- subset(data, biome == b)
  db_orig <- svydesign(ids = ~1, data = sub)
  db_rep  <- as.svrepdesign(db_orig, type = "bootstrap", replicates = B)
  
  for (agr in cats_agr) {
    den_expr <- paste0("as.numeric(agr_cat == '", agr, "')")
    den_orig <- update(db_rep, den = eval(parse(text = den_expr)))
    den_obj  <- svymean(~den, den_orig, na.rm = TRUE)
    den_val  <- as.numeric(coef(den_obj))
    if (den_val == 0) next
    
    for (rc in cats_reason) {
      num_expr <- paste0("as.numeric(agr_cat == '", agr, "' & reason_cat == '", rc, "')")
      num_orig <- update(db_rep, num = eval(parse(text = num_expr)))
      ratio_obj <- tryCatch(
        svyratio(~num, ~den, db_rep, return.replicates = TRUE, na.rm = TRUE),
        error = function(e) NULL
      )
      if (!is.null(ratio_obj)) {
        est <- as.numeric(coef(ratio_obj))
      } else {
        est <- 0
      }
      decomp_bi_list[[length(decomp_bi_list) + 1]] <- data.frame(
        Biome = b, agreement = agr, reason_cat = rc, Prop = est,
        stringsAsFactors = FALSE
      )
    }
  }
}
decomp_bi <- bind_rows(decomp_bi_list) %>% filter(Prop > 0.005)

# *** ERROR FIX: ensure there is at least one valid level for faceting ***
if (nrow(decomp_bi) > 0 &&
    length(unique(decomp_bi$Biome)) > 0 &&
    length(unique(decomp_bi$agreement)) > 0) {
  
  decomp_bi <- decomp_bi %>%
    mutate(across(c(Biome, agreement, reason_cat), as.factor)) %>%
    droplevels()
  
  g17 <- ggplot(decomp_bi, aes(x = agreement, y = Prop * 100, fill = reason_cat)) +
    geom_bar(stat = "identity") +
    facet_wrap(~ Biome, scales = "free_x", drop = TRUE) +
    scale_fill_brewer(palette = "Spectral", direction = -1) +
    labs(title = "Reasons by Biome and Agreement Level",
         x = "Agreement Level", y = "Proportion (%)",
         fill = "Reason Category") +
    theme_minimal() +
    theme(axis.text.x = element_text(angle = 45, hjust = 1, size = 7),
          plot.title = element_text(size = 14, face = "bold"))
  ggsave(file.path(dir_saida, "g17_reason_agreement_biomes.png"), g17,
         width = 16, height = 10, dpi = 300)
} else {
  cat("Warning: decomp_bi has insufficient data for g17. Skipping plot.\n")
}

### g18 - Mean accuracy by reason category
if (exists("metricas_completas")) {
  oa_por_source <- metricas_completas %>%
    filter(metric == "OA") %>%
    mutate(OA_pct = estimate * 100) %>%
    select(region, source, OA_pct)
  
  g18_data <- tab_reason_biome %>%
    filter(Nome != "None") %>%
    mutate(Prop_pct = Prop * 100) %>%
    left_join(oa_por_source, by = c("Regiao" = "region"))
  
  if (nrow(g18_data) > 0) {
    g18 <- ggplot(g18_data, aes(x = Prop_pct, y = OA_pct,
                                color = Nome, shape = Regiao)) +
      geom_point(size = 3, alpha = 0.7) +
      geom_smooth(method = "lm", se = FALSE, color = "gray50",
                  linetype = "dashed", aes(group = 1)) +
      labs(title = "Relationship between Reason Proportion and Overall Accuracy (OA)",
           subtitle = "Each point = one biome. Does a higher reason proportion correspond to lower OA?",
           x = "Proportion of the Reason Category in the Biome (%)",
           y = "Mean OA in the Biome (%)",
           color = "Reason Category", shape = "Biome") +
      theme_minimal() +
      theme(plot.title = element_text(size = 14, face = "bold"))
    ggsave(file.path(dir_saida, "g18_reason_vs_accuracy.png"), g18,
           width = 12, height = 8, dpi = 300)
  }
} else {
  cat("Complete metrics not found. Skipping g18.\n")
}

### g19 - Reason x agreement heatmap
g19_data <- cruzada_df %>%
  mutate(Prop_pct = Prop * 100) %>%
  filter(Prop_pct > 0.1)

if (nrow(g19_data) > 0) {
  g19 <- ggplot(g19_data, aes(x = agreement, y = reason_cat, fill = Prop_pct)) +
    geom_tile(color = "white", linewidth = 0.5) +
    geom_text(aes(label = paste0(round(Prop_pct, 1), "%")), size = 3.5) +
    scale_fill_gradient(low = "white", high = "#440154", name = "%") +
    labs(title = "Heatmap: Reasons vs Agreement Level",
         subtitle = "Proportion of each reason-agreement combination (%)",
         x = "Agreement Level (agreement)", y = "Reason Category") +
    theme_minimal() +
    theme(axis.text.x = element_text(angle = 30, hjust = 1),
          plot.title = element_text(size = 14, face = "bold"),
          panel.grid = element_blank())
  ggsave(file.path(dir_saida, "g19_reason_agreement_heatmap.png"), g19,
         width = 11, height = 7, dpi = 300)
}



# ============================================================
# PART 12: CROSS-TABULATION AGREEMENT × trueclass
# ============================================================
library(survey)
library(dplyr)
library(tidyr)
library(ggplot2)
library(forcats)

output_dir <- "results/agreement_class_true/"
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)

area_total_km2 <- 8515767
areas_biomes <- c(Amazon = 4196943, Caatinga = 844453, Cerrado = 2036448,
                  `Atlantic Forest` = 1110182, Pampa = 176496, Pantanal = 150355)

# ============================================================
# FUNCTION 1: estimar_prop_agreement_ic
# ============================================================
estimar_prop_agreement_ic <- function(data, col_class, B = 1000) {
  set.seed(42)
  agreement_vec <- as.character(data$agreement)
  cls_vec <- as.character(data[[col_class]])
  unique_agr <- unique(agreement_vec)
  results <- list()
  idx <- 1
  for (agr in unique_agr) {
    idx_agr <- which(agreement_vec == agr)
    if (length(idx_agr) < 3) next
    unique_cls <- unique(cls_vec[idx_agr])
    for (cl in unique_cls) {
      indicador <- ifelse(cls_vec[idx_agr] == cl, 1, 0)
      sub <- data[idx_agr, ]
      sub$indicador <- indicador
      design <- svydesign(ids = ~1, data = sub)
      prop_pontual <- svymean(~indicador, design)
      prop_val <- as.numeric(prop_pontual)[1]
      ep_val <- as.numeric(SE(prop_pontual))[1]
      rep_design <- as.svrepdesign(design, type = "bootstrap", replicates = B)
      boot_est <- svymean(~indicador, rep_design)
      boot_vals <- as.matrix(boot_est)[, 1]
      ic_inf <- quantile(boot_vals, 0.025, na.rm = TRUE)
      ic_sup <- quantile(boot_vals, 0.975, na.rm = TRUE)
      results[[idx]] <- data.frame(agreement = agr, class = cl,
                                   prop = prop_val, EP = ep_val,
                                   IC_inf = ic_inf, IC_sup = ic_sup,
                                   stringsAsFactors = FALSE)
      idx <- idx + 1
    }
  }
  if (length(results) == 0) return(NULL)
  bind_rows(results)
}

# ============================================================
# FUNCTION 2: processar_regiao
# ============================================================
processar_regiao <- function(data, nome_regiao, area_km2, B = 1000) {
  if (nome_regiao != "Brazil") {
    data <- dplyr::filter(data, biome == nome_regiao)
    if (nrow(data) < 3) return(NULL)
  }
  agreement_vec <- as.character(data$agreement)
  class_vec <- as.character(data$true_class)
  tab <- table(agreement_vec, class_vec)
  
  prop_linha <- as.data.frame.matrix(prop.table(tab, 1))
  prop_linha$agreement <- rownames(prop_linha); rownames(prop_linha) <- NULL
  prop_linha <- prop_linha[, c("agreement", sort(setdiff(colnames(prop_linha), "agreement")))]
  
  prop_coluna <- as.data.frame.matrix(prop.table(tab, 2))
  prop_coluna$agreement <- rownames(prop_coluna); rownames(prop_coluna) <- NULL
  prop_coluna <- prop_coluna[, c("agreement", sort(setdiff(colnames(prop_coluna), "agreement")))]
  
  bootstrap <- estimar_prop_agreement_ic(data, "true_class", B)
  
  if (!is.null(bootstrap) && nrow(bootstrap) > 0) {
    bootstrap <- bootstrap %>%
      mutate(
        regiao = nome_regiao,
        Area_km2     = prop     * area_km2,
        Area_EP      = EP       * area_km2,
        Area_IC_inf  = IC_inf   * area_km2,
        Area_IC_sup  = IC_sup   * area_km2
      )
  }
  list(prop_linha = prop_linha, prop_coluna = prop_coluna, bootstrap = bootstrap)
}

# ============================================================
# EXECUTION
# ============================================================
resultados <- list()
resultados[["Brazil"]] <- processar_regiao(data, "Brazil", area_total_km2, 1000)
for (bio in names(areas_biomes)) {
  resultados[[bio]] <- processar_regiao(data, bio, areas_biomes[[bio]], 1000)
}

# --- prop_linha consolidated ---
prop_linha_consolidated <- bind_rows(lapply(names(resultados), function(nm) {
  r <- resultados[[nm]]
  if (!is.null(r$prop_linha))
    r$prop_linha %>% mutate(regiao = nm) %>% select(regiao, agreement, everything())
}), .id = NULL)


# --- prop_coluna consolidated ---
prop_coluna_consolidated <- bind_rows(lapply(names(resultados), function(nm) {
  r <- resultados[[nm]]
  if (!is.null(r$prop_coluna))
    r$prop_coluna %>% mutate(regiao = nm) %>% select(regiao, agreement, everything())
}), .id = NULL)

write.csv(prop_linha_consolidated,
          file.path(output_dir, "prop_agreement_consolidated.csv"),
          row.names = FALSE, fileEncoding = "UTF-8")

write.csv(prop_coluna_consolidated,
          file.path(output_dir, "prop_class_true_consolidated.csv"),
          row.names = FALSE, fileEncoding = "UTF-8")

write.csv(bootstrap_consolidated,
          file.path(output_dir, "prop_area_consolidated.csv"),
          row.names = FALSE, fileEncoding = "UTF-8")

# ============================================================
# PLOTS
# ============================================================
bootstrap_consolidated <- bootstrap_consolidated %>%
  mutate(agreement = fct_inorder(agreement))

# Brazil Heatmap
p1 <- bootstrap_consolidated %>%
  filter(regiao == "Brazil") %>%
  ggplot(aes(x = class, y = agreement, fill = prop * 100)) +
  geom_tile() +
  scale_fill_gradient(low = "white", high = "#2c3e50", name = "%") +
  labs(title = "Proportion of reference classes by agreement - Brazil",
       x = "Reference class", y = "Agreement") +
  theme_minimal() + theme(axis.text.x = element_text(angle = 45, hjust = 1))
ggsave(file.path(output_dir, "heatmap_agreement_true_Brazil.png"),
       p1, width = 12, height = 8, dpi = 300)

# Brazil Bars
p2 <- bootstrap_consolidated %>%
  filter(regiao == "Brazil") %>%
  ggplot(aes(x = class, y = prop, fill = agreement)) +
  geom_col(position = "fill") +
  scale_fill_viridis_d() +
  labs(title = "Proportion of reference classes by agreement - Brazil",
       x = "Reference class", y = "Proportion", fill = "Agreement") +
  theme_minimal() + theme(axis.text.x = element_text(angle = 45, hjust = 1))
ggsave(file.path(output_dir, "bars_agreement_true_Brazil.png"),
       p2, width = 14, height = 10, dpi = 300)

# Biome Heatmap
p3 <- bootstrap_consolidated %>%
  filter(regiao != "Brazil") %>%
  ggplot(aes(x = class, y = agreement, fill = prop * 100)) +
  geom_tile() +
  scale_fill_gradient(low = "white", high = "#2c3e50", name = "%") +
  facet_wrap(~regiao) +
  labs(title = "Proportion of reference classs by agreement - Biomes",
       x = "Reference class", y = "Agreement") +
  theme_minimal() + theme(axis.text.x = element_text(angle = 45, hjust = 1))
ggsave(file.path(output_dir, "heatmap_agreement_true_Biomes.png"),
       p3, width = 16, height = 12, dpi = 300)

# Biome Bars
p4 <- bootstrap_consolidated %>%
  filter(regiao != "Brazil") %>%
  ggplot(aes(x = class, y = prop, fill = agreement)) +
  geom_col(position = "fill") +
  scale_fill_viridis_d() +
  facet_wrap(~regiao) +
  labs(title = "Proportion of reference classs by agreement - Biomes",
       x = "Reference class", y = "Proportion", fill = "Agreement") +
  theme_minimal() + theme(axis.text.x = element_text(angle = 45, hjust = 1))
ggsave(file.path(output_dir, "bars_agreement_true_Biomes.png"),
       p4, width = 18, height = 14, dpi = 300)

print("Script executed successfully. Files generated.")

# ============================================================
# CLOSING
# ============================================================

cat("\n\n========== INTEGRATED ANALYSIS COMPLETED ==========\n")
cat("Results directory:", dir_saida, "/\n")
cat("\nSaved CSVs (values in PROPORTION 0-1):\n")
cat(" 01_proportions_consolidated.csv (Brazil + 6 biomes)\n")
cat(" 03_metrics_boot_survey_format.csv\n")
cat(" 04_agreement_simplified_consolidated.csv\n")
cat(" 05_agreement_completed_consolidated.csv\n")
cat(" 06_summary_table_prop.csv + _ic.csv\n")
cat(" 07_proportions_reason_Brazil.csv + _biomes.csv\n")
cat(" 08_reason_agreement_cruzada.csv\n")
cat(" 09_reason_decomposition_agreement.csv\n")
cat("\nPlots (all in percentages):\n")
cat(" g06 a g13 - accuracy and agreement metrics\n")
cat(" g14 a g19 - analysis of reasons for disagreement\n")
cat(" Directory:", dir_saida, "/\n")
cat("========================================\n")



