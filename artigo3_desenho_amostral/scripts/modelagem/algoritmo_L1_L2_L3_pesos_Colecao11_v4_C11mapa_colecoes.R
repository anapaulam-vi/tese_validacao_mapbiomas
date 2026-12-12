# ============================================================
# COPIA PARA TESTE COM TODAS AS INSPECOES DAS COLECOES (Claude, 02/12/2026)
# Base: algoritmo_L1_L2_L3_pesos_Colecao11_v4_C11mapa.R. Mudancas apenas:
#  - entrada dados_originais/colecoes_c11/ (prep_colecoes_c11.py: 9 slots de interprete, col1 1-3, col3 4-6, col5 7-9)
#  - leitura de user_1..9 e class_ANO_1..9 (antes 1..3)
#  - anos de teste 1985, 2000, 2018, 2022, 2024
#  - saidas em bases_*_c11_colecoes_v4 e bases_*_c11_colecoes_v4_sem_borda
# Regras de classe, filtros, pesos e pos-estratificacao inalterados.
# ============================================================
# ============================================================
# COPIA ADAPTADA (Claude, 01/12/2026) de algoritmo_L1_L2_L3_pesos_Colecao11_v4.R (Baumann).
# O original esta inalterado em texto3/modelagem/algoritmos/. Alteracoes:
#  - diretorio_base: ./modelagem
#  - entrada harmonizado_c11/ (tabelas harmonizadas + classe do mapa C11 + AMOSTRAS)
#  - classe MapBiomas = coluna classe_mapa_c11 (antes: CLASS_ano = consenso da referencia)
#  - dicionario ALL_CLASSES_C11.xlsx (77 continua incluida pelo proprio script)
#  - saidas em bases_*_c11_v4 e bases_*_c11_v4_sem_borda (nada e sobrescrito)
#  - supercarta da pos-estratificacao = CARTA_2 (localizacao do ponto), nao o prefixo de strata_id
#  - linha da pos-estratificacao: [ano == ..ano] trocado por variavel auxiliar (erro "..ano nao encontrado" no data.table 1.18)
# ============================================================
# ============================================================
# PREPARACAO DAS BASES L1, L2 E L3
# VERSAO V4: POS-ESTRATIFICACAO C11 COM CHAVE MAPBIOMAS ORIGINAL
# GLMM BINOMIAL DE CONCORDANCIA COM MAPBIOMAS
#
# Periodo: 1985-2024
#
# Unidade amostral: TARGETID
# Unidade de observacao: avaliacao individual de interprete
#
# Resposta:
#   acerto = 1: classe do interprete == classe MapBiomas
#   acerto = 0: classe do interprete != classe MapBiomas
#
# Estrutura de entrada:
# dados/
#   dados_originais/
#     tabela_amostra_original.xlsx
#     tabela_populacao_original.xlsx
#     totais_estratos_nasadem.csv
#     ALL_CLASSES.xlsx
#     contagens_colecao_supercarta_ano_classe.csv
#     harmonizado/tabela_1985.csv ... tabela_2024.csv
#
# Saidas:
#   bases_por_nivel_legenda/dados_l1.csv
#   bases_por_nivel_legenda/dados_l2.csv
#   bases_por_nivel_legenda/dados_l3.csv
#
#   bases_com_pesos_ajustados/dados_l1_pesos.csv
#   bases_com_pesos_ajustados/dados_l2_pesos.csv
#   bases_com_pesos_ajustados/dados_l3_pesos.csv
#
#   Bases anuais, para cada nivel:
#   bases_com_pesos_ajustados/dados_l1_pesos_1985.csv ... dados_l1_pesos_2024.csv
#   bases_com_pesos_ajustados/dados_l2_pesos_1985.csv ... dados_l2_pesos_2024.csv
#   bases_com_pesos_ajustados/dados_l3_pesos_1985.csv ... dados_l3_pesos_2024.csv
#
# IMPORTANTE SOBRE OS PESOS:
# - points_strata.csv relaciona TARGETID a strata_id.
# - strata_id e usado para relacionar as bases anuais as planilhas
#   originais e a tabela NASADEM.
# - totais_estratos_nasadem.csv e convertido para formato longo;
#   codigo + declividade gera a chave strata_id.
# - tabela_amostra_original.xlsx fornece n_h_original.
# - tabela_populacao_original.xlsx fornece N_h_original.
# - totais_estratos_nasadem.csv fornece N_h_atual.
# - Estratos com n_h_original = N_h_original = 0 so sao excluidos
#   apos confirmar n_h_atual = 0 em todos os anos.
# - n_h_atual e calculado por ano, estrato e nivel de legenda,
#   contando TARGETID distintos com ao menos uma avaliacao valida
#   apos todos os filtros, harmonizacao e mapeamento daquele nivel.
# - w_original = N_h_original / n_h_original.
# - fator_ajuste_populacional = N_h_atual / N_h_original.
# - fator_ajuste_amostral = n_h_original / n_h_atual.
# - w_ajustado = w_original * fator_ajuste_populacional *
#   fator_ajuste_amostral = N_h_atual / n_h_atual.
# - O peso ajustado e inicialmente definido na unidade TARGETID/ano.
# - O peso-base e calculado separadamente em L1/L2/L3 para ajustar
#   nao resposta/inelegibilidade no nivel correspondente.
# - Em cada nivel, o peso do ponto e rateado pelo numero total de
#   avaliacoes validas daquele TARGETID/ano/nivel.
# - A soma dos pesos rateados das avaliacoes de um ponto recupera
#   o peso-base do ponto; a soma dos pesos-base por estrato recupera N_h_atual.
# - Apos o ajuste por carta x declividade, os pesos sao calibrados
#   por pos-estratificacao usando Colecao 11, supercarta x classe
#   MapBiomas de L1/L2/L3 x ano. A populacao e associada ao dicionario
#   pela classe original antes das recodificacoes MapBiomas-only.
# - A tabela populacional nao contem declividade; portanto, a segunda
#   etapa calibra margens por supercarta x categoria, sem reconstruir
#   totais conjuntos por carta x declividade x categoria.
# - A amostra usa reference_original e as mesmas recodificacoes
#   MapBiomas-only (50 -> 12 e 6 -> 3) da populacao para a margem.
#   Transformacoes dependentes de classification, de pares de classes ou
#   de bioma pertencem a harmonizacao da concordancia; nao alteram a
#   distribuicao marginal MapBiomas usada na pos-estratificacao.
# - peso_amostral_ajustado preserva o peso anterior a pos-estratificacao.
# - peso_amostral e o peso final, apos todos os ajustes.
# - Celulas populacionais sem amostra sao diagnosticadas e nao recebem
#   fator artificial; a cobertura populacional e reportada.
# - O uso desses pesos no GLMM nao incorpora automaticamente
#   o desenho amostral complexo.
# ============================================================


# ============================================================
# 1. CONFIGURACOES
# ============================================================

suppressPackageStartupMessages({
  library(data.table)
  library(readxl)
})

options(scipen = 999)

# Para reduzir overhead em computadores com muitos nucleos, data.table
# usa um numero moderado de threads. Ajuste conforme a maquina.
N_THREADS <- max(1L, min(4L, parallel::detectCores(logical = TRUE) - 1L))
data.table::setDTthreads(N_THREADS)

anos <- 1985L:2024L  # colecoes, todos os anos (Claude 03/12/2026; teste anterior: 1985, 2000, 2018, 2022, 2024)
semente <- 2026L
centro_ano <- mean(anos)

set.seed(semente)

# Caminho-base da pasta dados.
diretorio_base <-
  "./modelagem"

diretorio_originais <- file.path(
  diretorio_base,
  "dados_originais"
)

diretorio_harmonizado <- file.path(
  diretorio_originais,
  "colecoes_c11"
)

diretorio_bases_legenda <- file.path(
  diretorio_base,
  "bases_por_nivel_legenda_c11_colecoes_v4"
)

diretorio_bases_pesos <- file.path(
  diretorio_base,
  "bases_com_pesos_ajustados_c11_colecoes_v4"
)

# Arquivos de entrada.
arquivo_points_strata <- file.path(
  diretorio_originais,
  "points_strata.csv"
)

arquivo_amostra_original <- file.path(
  diretorio_originais,
  "tabela_amostra_original.xlsx"
)

arquivo_populacao_original <- file.path(
  diretorio_originais,
  "tabela_populacao_original.xlsx"
)

arquivo_populacao <- file.path(
  diretorio_originais,
  "totais_estratos_nasadem.csv"
)

arquivo_classes <- file.path(
  diretorio_originais,
  "ALL_CLASSES_C11.xlsx"
)

arquivo_pos_estratificacao <- file.path(
  diretorio_originais,
  "contagens_colecao_supercarta_ano_classe.csv"
)

MODO_SEM_BORDA <- identical(Sys.getenv("MODO_SEM_BORDA"), "1")

# Criar diretorios de saida.
dir.create(
  diretorio_bases_legenda,
  recursive = TRUE,
  showWarnings = FALSE
)

dir.create(
  diretorio_bases_pesos,
  recursive = TRUE,
  showWarnings = FALSE
)


# Diretorios independentes para a versao sem pontos de borda.
# A estrutura e criada somente quando essa versao estiver em execucao.
if (MODO_SEM_BORDA) {
  diretorio_bases_legenda <- file.path(
    diretorio_base, "bases_por_nivel_legenda_c11_colecoes_v4_sem_borda"
  )
  diretorio_bases_pesos <- file.path(
    diretorio_base, "bases_com_pesos_ajustados_c11_colecoes_v4_sem_borda"
  )
  dir.create(diretorio_bases_legenda, recursive = TRUE, showWarnings = FALSE)
  dir.create(diretorio_bases_pesos, recursive = TRUE, showWarnings = FALSE)
}

# Classes excluidas da analise.
IGNORED_CLASSES <- c(
  0, 5, 23, 25, 27, 29, 30, 31, 32, 75, 84, 91
)

# Se AMOSTRAS nao existir em determinada tabela anual,
# o filtro nao sera aplicado naquele ano.
APLICAR_FILTRO_TREINAMENTO <- TRUE

# Coluna de bioma preferencial. O script tenta BIOMA_500K
# e, na ausencia dela, BIOMA_250K.
COLUNA_BIOMA_PREFERENCIAL <- "BIOMA_500K"


# ------------------------------------------------------------
# EXECUCAO EM DUAS VERSOES
# ------------------------------------------------------------
# A primeira execucao gera as bases originais (com todos os pontos).
# Ao final, o proprio script executa novamente em modo sem borda.
# As saidas sem borda ficam em diretorios proprios, sem sobrescrever
# qualquer arquivo da execucao original.
#
# Para executar somente uma versao:
#   EXECUTAR_DUAS_VERSOES <- FALSE
#   MODO_SEM_BORDA <- FALSE ou TRUE
# ------------------------------------------------------------
EXECUTAR_DUAS_VERSOES <- TRUE
converter_border_final <- function(x, ano, origem = "arquivo anual") {
  z <- toupper(trimws(as.character(x)))
  invalidos <- is.na(z) | !z %in% c("TRUE", "FALSE")
  if (any(invalidos)) {
    exemplos <- unique(z[invalidos])
    exemplos <- if (length(exemplos)) paste(head(exemplos, 10), collapse = ", ") else "NA"
    stop(
      "A coluna border_", ano, "_f contem valores ausentes ou invalidos em ",
      origem, ". Valores encontrados: ", exemplos,
      ". Sao aceitos exclusivamente TRUE e FALSE."
    )
  }
  z == "TRUE"
}


# ============================================================
# 2. VALIDACAO DOS DIRETORIOS E ARQUIVOS
# ============================================================

arquivos_obrigatorios <- c(
  arquivo_points_strata,
  arquivo_amostra_original,
  arquivo_populacao_original,
  arquivo_populacao,
  arquivo_classes,
  arquivo_pos_estratificacao
)

if (!dir.exists(diretorio_harmonizado)) {
  stop(
    "Diretorio harmonizado nao encontrado: ",
    diretorio_harmonizado
  )
}

arquivos_ausentes <- arquivos_obrigatorios[
  !file.exists(arquivos_obrigatorios)
]

if (length(arquivos_ausentes) > 0L) {
  stop(
    "Arquivos obrigatorios nao encontrados:\n",
    paste(arquivos_ausentes, collapse = "\n")
  )
}

message("Arquivos de entrada encontrados.")


# ============================================================
# 3. FUNCOES AUXILIARES
# ============================================================

limpar_texto <- function(x) {
  x <- trimws(as.character(x))
  x[x == ""] <- NA_character_
  x
}

normalizar_nome <- function(x) {
  x <- iconv(
    as.character(x),
    from = "",
    to = "ASCII//TRANSLIT"
  )
  toupper(trimws(x))
}

verificar_colunas <- function(dados, colunas, nome) {
  faltantes <- setdiff(colunas, names(dados))

  if (length(faltantes) > 0L) {
    stop(
      "Colunas ausentes em ", nome, ": ",
      paste(faltantes, collapse = ", ")
    )
  }

  invisible(TRUE)
}

primeira_coluna_existente <- function(dados, candidatas, nome_objeto) {
  encontrada <- candidatas[candidatas %in% names(dados)]

  if (length(encontrada) == 0L) {
    stop(
      "Nao foi encontrada a coluna de ", nome_objeto,
      ". Colunas procuradas: ",
      paste(candidatas, collapse = ", "),
      ". Colunas disponiveis: ",
      paste(names(dados), collapse = ", ")
    )
  }

  encontrada[1L]
}

padronizar_bioma <- function(x) {
  x_original <- limpar_texto(x)
  x_norm <- normalizar_nome(x_original)

  mapa <- c(
    "1" = "Amazônia",
    "2" = "Mata Atlântica",
    "3" = "Pantanal",
    "4" = "Cerrado",
    "5" = "Caatinga",
    "6" = "Pampa",
    "AMAZONIA" = "Amazônia",
    "MATA ATLANTICA" = "Mata Atlântica",
    "PANTANAL" = "Pantanal",
    "CERRADO" = "Cerrado",
    "CAATINGA" = "Caatinga",
    "PAMPA" = "Pampa"
  )

  resultado <- unname(mapa[x_norm])
  resultado[is.na(resultado)] <- x_original[is.na(resultado)]
  resultado
}


# ============================================================
# 4. DICIONARIO DE CLASSES
# ============================================================

ALL_CLASSES_df <- as.data.table(
  read_excel(arquivo_classes)
)

verificar_colunas(
  ALL_CLASSES_df,
  c("ID", "l1_val", "l1", "l2_val", "l2", "l3_val", "l3"),
  "ALL_CLASSES_C11.xlsx"
)

ALL_CLASSES_df[, ID := as.integer(ID)]

if (anyDuplicated(ALL_CLASSES_df$ID)) {
  stop("O dicionario ALL_CLASSES.xlsx possui IDs duplicados.")
}

# Garantir que os codigos dos niveis sejam numericos quando possivel.
for (coluna in c("l1_val", "l2_val", "l3_val")) {
  ALL_CLASSES_df[
    ,
    (coluna) := suppressWarnings(as.integer(get(coluna)))
  ]
}

# Classe 77 da Colecao 11: Formacao Herbacea e Arbustiva.
# O dicionario ALL_CLASSES fornecido nao inclui o codigo 77.
# Mantem-se 77 como categoria propria em L2/L3 e no grupo 10 em L1.
# A correspondencia segue a legenda oficial MapBiomas Colecao 11.
if (!77L %in% ALL_CLASSES_df$ID) {
  ALL_CLASSES_df <- rbind(
    ALL_CLASSES_df,
    data.table(
      ID = 77L,
      l1_val = 10L,
      l1 = "2. Formação Natural não Florestal",
      l2_val = 77L,
      l2 = "2.2. Formação Herbácea e Arbustiva",
      l3_val = 77L,
      l3 = "2.2. Formação Herbácea e Arbustiva"
    ),
    fill = TRUE
  )
}
if (anyDuplicated(ALL_CLASSES_df$ID)) {
  stop("O dicionario de trabalho possui IDs duplicados apos incluir a classe 77.")
}

# Harmonizacao MapBiomas-only da margem populacional, definida antes
# da preparacao dos totais da Colecao 11.
harmonizar_reference_populacao <- function(classe) {
  classe <- as.integer(classe)
  data.table::fifelse(
    classe == 50L, 12L,
    data.table::fifelse(classe == 6L, 3L, classe)
  )
}

# ------------------------------------------------------------
# TOTAIS POPULACIONAIS PARA POS-ESTRATIFICACAO - COLECAO 11
# ------------------------------------------------------------
# Primeiro associa-se cada total populacional a classe ORIGINAL no
# dicionario. Depois, a chave MapBiomas da margem recebe apenas as
# recodificacoes globais e deterministicas 50 -> 12 e 6 -> 3.
# As regras de config_class() que dependem de classification, de pares
# interprete-reference ou de bioma sao regras da harmonizacao da concordancia.
# Nao podem ser aplicadas aos totais agregados por classe MapBiomas, pois a
# tabela populacional nao contem classification nem bioma. Nao se replica
# nem reparte pixels por avaliacao individual.

contagens_pos <- fread(
  arquivo_pos_estratificacao,
  encoding = "UTF-8",
  showProgress = FALSE
)

verificar_colunas(
  contagens_pos,
  c("colecao", "supercarta", "ano", "classe", "pixels"),
  "contagens_colecao_supercarta_ano_classe.csv"
)

contagens_pos[, `:=`(
  colecao = tolower(trimws(as.character(colecao))),
  supercarta = trimws(as.character(supercarta)),
  ano = suppressWarnings(as.integer(ano)),
  classe = suppressWarnings(as.integer(classe)),
  pixels = suppressWarnings(as.numeric(pixels))
)]

contagens_pos <- contagens_pos[
  colecao == "c11" & ano %in% anos
]

if (nrow(contagens_pos) == 0L) {
  stop("A tabela de contagens nao possui registros da colecao c11 entre ",
       min(anos), " e ", max(anos), ".")
}

if (anyNA(contagens_pos[, .(supercarta, ano, classe, pixels)]) ||
    any(!is.finite(contagens_pos$pixels)) || any(contagens_pos$pixels < 0)) {
  stop("A tabela da Colecao 11 possui chaves ausentes ou pixels invalidos/negativos.")
}

if (anyDuplicated(contagens_pos[, .(supercarta, ano, classe)])) {
  stop("Existem duplicatas em supercarta x ano x classe na Colecao 11.")
}

# Excluir todas as classes ignoradas antes de validar o dicionario.
contagens_pos <- contagens_pos[!classe %in% IGNORED_CLASSES]

if (nrow(contagens_pos) == 0L) {
  stop("Nenhuma classe elegivel permaneceu na populacao apos IGNORED_CLASSES.")
}

# Primeiro merge: preservar a correspondencia da classe original para
# auditoria. Isso tambem identifica explicitamente codigos sem dicionario.
mapa_classes_original <- copy(ALL_CLASSES_df[, .(
  ID,
  l1_original = l1_val,
  l2_original = l2_val,
  l3_original = l3_val
)])

contagens_pos <- merge(
  contagens_pos,
  mapa_classes_original,
  by.x = "classe",
  by.y = "ID",
  all.x = TRUE,
  sort = FALSE
)

classes_sem_dicionario <- sort(setdiff(
  unique(contagens_pos$classe), ALL_CLASSES_df$ID
))

if (length(classes_sem_dicionario) > 0L) {
  fwrite(
    contagens_pos[classe %in% classes_sem_dicionario,
                  .(supercarta, ano, classe, pixels)],
    file.path(diretorio_bases_pesos,
              "classes_Colecao11_sem_correspondencia_ALL_CLASSES.csv"),
    bom = TRUE
  )
  stop(
    "Classes da Colecao 11 sem correspondencia em ALL_CLASSES.xlsx, ",
    "apos excluir IGNORED_CLASSES: ",
    paste(classes_sem_dicionario, collapse = ", "),
    ". Consulte classes_Colecao11_sem_correspondencia_ALL_CLASSES.csv. ",
    "Nao excluir ou recodificar automaticamente sem confirmar o significado."
  )
}

# Transformar a classe populacional como 'reference' (MapBiomas).
contagens_pos[, classe_pos_harmonizada :=
                harmonizar_reference_populacao(classe)]

# Segundo merge: recuperar as categorias do dicionario para a classe
# ja harmonizada. O mapeamento de L1/L2/L3 ocorre depois da transformacao.
mapa_classes_harmonizadas <- copy(ALL_CLASSES_df[, .(
  classe_pos_harmonizada = ID,
  l1_val, l2_val, l3_val
)])

contagens_pos <- merge(
  contagens_pos,
  mapa_classes_harmonizadas,
  by = "classe_pos_harmonizada",
  all.x = TRUE,
  sort = FALSE
)

for (nivel_pos in c("l1", "l2", "l3")) {
  coluna_categoria <- paste0(nivel_pos, "_val")
  classes_sem_categoria <- sort(unique(
    contagens_pos[is.na(get(coluna_categoria)), classe_pos_harmonizada]
  ))
  if (length(classes_sem_categoria) > 0L) {
    stop("Classes sem categoria em ", toupper(nivel_pos), ": ",
         paste(classes_sem_categoria, collapse = ", "))
  }
}

# Arquivo de auditoria: mostra como cada classe original da Colecao 11
# foi associada a classe MapBiomas da margem e as categorias L1/L2/L3.
crosswalk_pos <- unique(contagens_pos[, .(
  classe_original = classe,
  classe_pos_harmonizada,
  l1_val, l2_val, l3_val
)])
setorder(crosswalk_pos, classe_original)
fwrite(
  crosswalk_pos,
  file.path(diretorio_bases_pesos,
            "crosswalk_classes_pos_estratificacao_Colecao11.csv"),
  bom = TRUE
)

# Agregar pixels por supercarta x ano x categoria harmonizada.
pop_pos_estratos <- list()
for (nivel_pos in c("l1", "l2", "l3")) {
  coluna_categoria <- paste0(nivel_pos, "_val")
  pop_nivel <- contagens_pos[
    ,
    .(N_pos_estrato = sum(pixels)),
    by = .(supercarta, ano,
           classe_pos_estrato = get(coluna_categoria))
  ]
  setorder(pop_nivel, ano, supercarta, classe_pos_estrato)

  if (anyDuplicated(pop_nivel[, .(supercarta, ano, classe_pos_estrato)])) {
    stop("Duplicidade nas celulas populacionais de pos-estratificacao em ",
         toupper(nivel_pos), ".")
  }
  if (any(!is.finite(pop_nivel$N_pos_estrato)) ||
      any(pop_nivel$N_pos_estrato <= 0)) {
    stop("Totais populacionais invalidos em ", toupper(nivel_pos), ".")
  }

  pop_pos_estratos[[nivel_pos]] <- pop_nivel
}

rm(contagens_pos, mapa_classes_original, mapa_classes_harmonizadas)
invisible(gc(verbose = FALSE))

# Correspondencia entre os nomes presentes nas tabelas anuais
# e os IDs do dicionario MapBiomas.
#
# A lista deve ser revisada se aparecerem novas classes no
# arquivo classes_textuais_sem_mapeamento.csv.

mapa_texto_id <- c(
  "FORMACAO FLORESTAL" = 3,
  "FORMACAO SAVANICA" = 4,
  "MANGUE" = 5,
  "FLORESTA INUNDAVEL" = 6,
  "FLORESTA ALAGAVEL" = 6,
  "FLORESTA PLANTADA" = 9,
  "CAMPO ALAGADO E AREA PANTANOSA" = 11,
  "FORMACAO CAMPESTRE" = 12,
  "OUTRA FORMACAO NATURAL NAO FLORESTAL" = 13,
  "PASTAGEM" = 15,
  "LAVOURA TEMPORARIA" = 19,
  "CANA" = 20,
  "MOSAICO DE OCUPACAO" = 21,
  "MOSAICO DE USOS" = 21,
  "PRAIA E DUNA" = 23,
  "INFRAESTRUTURA URBANA" = 24,
  "VEGETACAO URBANA" = 25,
  "OUTRA AREA NAO VEGETADA" = 25,
  "NAO OBSERVADO" = 27,
  "AFLORAMENTO ROCHOSO" = 29,
  "MINERACAO" = 30,
  "AQUICULTURA" = 31,
  "APICUM" = 32,
  "RIO, LAGO E OCEANO" = 33,
  "LAVOURA PERENE" = 36,
  "RESTINGA FLORESTAL" = 49,
  "RESTINGA HERBACEA" = 50,
  "RESTINGA HERBACEA/ARBUSTIVA" = 50,
  "FORMACAO HERBACEA E ARBUSTIVA" = 77,
  "FORMACAO HERBACEO ARBUSTIVA" = 77,
  "VEGETACAO HERBACEA E ARBUSTIVA" = 77
)

mapear_classe <- function(x) {
  x_original <- limpar_texto(x)
  x_normalizado <- normalizar_nome(x_original)

  resultado <- unname(
    mapa_texto_id[x_normalizado]
  )

  # Preservar valores numericos quando ja forem IDs.
  numerico <- suppressWarnings(
    as.integer(x_original)
  )

  usar_numerico <- is.na(resultado) & !is.na(numerico)
  resultado[usar_numerico] <- numerico[usar_numerico]

  as.integer(resultado)
}


# ============================================================
# 5. HARMONIZACAO DAS CLASSES
# ============================================================

# Mantidas as regras de harmonizacao fornecidas no script.
# classification = classe atribuida pelo interprete.
# reference = classe MapBiomas.
#
# ATENCAO: essas regras alteram classes antes da comparacao.
# Elas devem corresponder ao protocolo metodologico adotado.

config_class <- function(df) {

  # Geral (Brasil): transformacoes da classe atribuida pelo interprete.
  df[, classification := fifelse(
    classification %in% c(20, 39, 40, 41, 62), 19L, classification
  )]
  df[, classification := fifelse(
    classification %in% c(46, 47, 48, 35), 36L, classification
  )]
  df[, classification := fifelse(classification == 49, 3L, classification)]
  df[, classification := fifelse(classification == 50, 12L, classification)]
  df[, reference := fifelse(reference == 50, 12L, reference)]
  df[, classification := fifelse(classification == 6, 3L, classification)]
  df[, reference := fifelse(reference == 6, 3L, reference)]
  df[, reference := fifelse(
    classification == 21 & reference %in% c(15, 19, 20, 36),
    21L, reference
  )]

  # Pampa.
  df[bioma == "Pampa" & reference == 15, reference := 21L]
  df[bioma == "Pampa" & classification == 25 & reference == 23,
     reference := 25L]
  df[bioma == "Pampa" & classification == 23 & reference == 25,
     reference := 23L]
  df[bioma == "Pampa" & reference == 4, reference := 12L]

  # Mata Atlantica.
  df[bioma == "Mata Atlântica" & classification == 12 & reference == 15,
     reference := 12L]

  # Pantanal.
  df[bioma == "Pantanal" & classification == 11 & reference == 12,
     reference := 11L]
  df[bioma == "Pantanal" & classification == 11 & reference == 33,
     reference := 11L]
  df[bioma == "Pantanal" & classification == 12 & reference == 33,
     reference := 12L]
  df[bioma == "Pantanal" & classification == 12 & reference == 11,
     reference := 12L]
  df[bioma == "Pantanal" & classification == 33 & reference == 11,
     classification := 11L]
  df[bioma == "Pantanal" & classification == 33 & reference == 12,
     classification := 12L]
  df[bioma == "Pantanal" & classification == 7 &
       reference %in% c(11, 4, 33), reference := 7L]

  # Amazônia.
  df[bioma == "Amazônia" & classification == 6 & reference == 3,
     reference := 3L]
  df[bioma == "Amazônia" & classification == 3 & reference == 6,
     reference := 3L]

  # Cerrado.
  df[bioma == "Cerrado" & classification == 25 & reference == 23,
     reference := 25L]
  df[bioma == "Cerrado" & classification == 23 & reference == 25,
     reference := 23L]
  df[bioma == "Cerrado" & classification == 50 & reference == 12,
     reference := 12L]

  # Caatinga.
  df[bioma == "Caatinga" & reference == 11, reference := 12L]
  df[bioma == "Caatinga" & classification == 13 &
       reference %in% c(12, 4), reference := 13L]
  df[bioma == "Caatinga" & classification == 77 &
       reference %in% c(12, 4), reference := 77L]

  df
}

# A chave da margem populacional e independente da classe do interprete
# e do bioma: representa a distribuicao da classe MapBiomas original.


# Converte classification/reference para a hierarquia do nivel solicitado.
# Retorna uma lista: [[1]] = dados classificados; [[2]] = mapa utilizado.
get_classes <- function(df, level) {
  level <- tolower(as.character(level)[1L])
  if (!level %in% c("l1", "l2", "l3")) {
    stop("level deve ser l1, l2 ou l3.")
  }

  coluna_valor <- paste0(level, "_val")
  coluna_nome <- level
  mapa <- ALL_CLASSES_df[, .(
    ID,
    classe_nivel = get(coluna_valor),
    nome_nivel = get(coluna_nome)
  )]
  mapa <- mapa[!is.na(classe_nivel)]

  if (anyDuplicated(mapa$ID)) {
    stop("IDs duplicados no mapeamento ", toupper(level), ".")
  }

  idx_i <- match(df$classification, mapa$ID)
  idx_m <- match(df$reference, mapa$ID)
  idx_p <- match(df$reference_pos_estrato, mapa$ID)

  df[, classe := as.integer(mapa$classe_nivel[idx_i])]
  df[, classe_mapa := as.integer(mapa$classe_nivel[idx_m])]
  df[, nome_classe := as.character(mapa$nome_nivel[idx_i])]
  df[, nome_classe_mapa := as.character(mapa$nome_nivel[idx_m])]
  df[, classe_pos_estrato := as.integer(mapa$classe_nivel[idx_p])]
  df[, nome_classe_pos_estrato := as.character(mapa$nome_nivel[idx_p])]

  list(
    df[!is.na(classe) & !is.na(classe_mapa) &
         !is.na(classe_pos_estrato)],
    mapa
  )
}

# ============================================================
# 6. LEITURA E PREPARACAO DAS INFORMACOES AMOSTRAIS
# ============================================================

points_strata <- fread(
  arquivo_points_strata,
  colClasses = list(character = "strata_id"),
  encoding = "UTF-8",
  showProgress = FALSE
)

verificar_colunas(
  points_strata,
  c("TARGETID", "strata_id"),
  "points_strata.csv"
)

points_strata[, TARGETID := as.character(TARGETID)]
points_strata[, strata_id := limpar_texto(strata_id)]

if (anyNA(points_strata$TARGETID) ||
    anyNA(points_strata$strata_id)) {
  stop("points_strata.csv possui TARGETID ou strata_id ausentes.")
}

if (anyDuplicated(points_strata$TARGETID)) {
  duplicados_points <- points_strata[
    , .N, by = TARGETID
  ][N > 1L]

  stop(
    "points_strata.csv possui TARGETID duplicados. Exemplos: ",
    paste(head(duplicados_points$TARGETID, 10), collapse = ", ")
  )
}

# Validar o padrao do identificador completo do estrato.
if (any(!grepl("_D[1-6]$", points_strata$strata_id))) {
  stop(
    "Ha strata_id em points_strata.csv fora do padrao CARTA_D1...D6."
  )
}

amostra_original <- as.data.table(
  read_excel(arquivo_amostra_original)
)

populacao_original <- as.data.table(
  read_excel(arquivo_populacao_original)
)

populacao_atual <- fread(
  arquivo_populacao,
  encoding = "UTF-8",
  showProgress = FALSE
)

# ------------------------------------------------------------
# As planilhas de dimensao estao em formato largo:
# codigo, D1, D2, D3, D4, D5, D6.
# O estrato e construido como codigo + '_' + declividade.
# Exemplo: SF-23-Z + D1 = SF-23-Z_D1.
# ------------------------------------------------------------

organizar_tabela_estratos <- function(
    dados,
    nome_valor,
    nome_arquivo
) {

  dados <- as.data.table(copy(dados))

  colunas_necessarias <- c("codigo", paste0("D", 1:6))
  ausentes <- setdiff(colunas_necessarias, names(dados))

  if (length(ausentes) > 0L) {
    stop(
      "A planilha ", nome_arquivo,
      " nao possui as colunas necessarias: ",
      paste(ausentes, collapse = ", "),
      ". Colunas encontradas: ",
      paste(names(dados), collapse = ", ")
    )
  }

  dados[, codigo := limpar_texto(codigo)]

  dados_long <- melt(
    dados,
    id.vars = "codigo",
    measure.vars = paste0("D", 1:6),
    variable.name = "declividade",
    value.name = nome_valor,
    variable.factor = FALSE
  )

  dados_long[, codigo := limpar_texto(codigo)]
  dados_long[, declividade := as.character(declividade)]
  dados_long[, strata_id := paste(codigo, declividade, sep = "_")]
  dados_long[, (nome_valor) := suppressWarnings(as.numeric(get(nome_valor)))]

  dados_long <- dados_long[
    !is.na(codigo) & !is.na(strata_id) & !is.na(get(nome_valor))
  ]

  if (anyDuplicated(dados_long$strata_id)) {
    stop(
      "Identificadores de estrato duplicados em ",
      nome_arquivo, "."
    )
  }

  saida <- dados_long[, c("strata_id", nome_valor), with = FALSE]
  return(saida)
}

# Amostra original: n_h_original.
amostra_original <- organizar_tabela_estratos(
  amostra_original,
  "n_h_original",
  "tabela_amostra_original.xlsx"
)

# Populacao original: N_h_original.
populacao_original <- organizar_tabela_estratos(
  populacao_original,
  "N_h_original",
  "tabela_populacao_original.xlsx"
)

# ------------------------------------------------------------
# Populacao atualizada NASADEM: N_h_atual.
#
# Transformar D1-D6 em formato longo e construir a mesma chave
# usada em points_strata e nas planilhas originais:
#   strata_id = codigo + "_" + declividade
# O merge e feito diretamente por strata_id.
# ------------------------------------------------------------

verificar_colunas(
  populacao_atual,
  c("codigo", paste0("D", 1:6)),
  "totais_estratos_nasadem.csv"
)

populacao_atual[, codigo := limpar_texto(codigo)]

populacao_atual_long <- melt(
  populacao_atual,
  id.vars = "codigo",
  measure.vars = paste0("D", 1:6),
  variable.name = "declividade",
  value.name = "N_h_atual",
  variable.factor = FALSE
)

populacao_atual_long[
  ,
  `:=`(
    codigo = limpar_texto(codigo),
    declividade = as.character(declividade),
    N_h_atual = suppressWarnings(as.numeric(N_h_atual))
  )
]

populacao_atual_long[
  ,
  strata_id := paste(codigo, declividade, sep = "_")
]

if (anyDuplicated(populacao_atual_long$strata_id)) {
  stop(
    "totais_estratos_nasadem.csv possui strata_id duplicados ",
    "apos a transformacao para formato longo."
  )
}

# Associar N_h_atual aos estratos por meio da chave completa.
populacao_atual <- populacao_atual_long[
  ,
  .(strata_id, N_h_atual)
]

# Consolidar os tres componentes da dimensao dos estratos.
dimensao_estratos <- Reduce(
  function(x, y) merge(
    x,
    y,
    by = "strata_id",
    all = TRUE
  ),
  list(
    amostra_original[, .(strata_id, n_h_original)],
    populacao_original[, .(strata_id, N_h_original)],
    populacao_atual[, .(strata_id, N_h_atual)]
  )
)

if (anyDuplicated(dimensao_estratos$strata_id)) {
  stop("A tabela consolidada de dimensao dos estratos possui duplicatas.")
}


# ------------------------------------------------------------
# DIAGNOSTICO COMPLETO DOS TAMANHOS AMOSTRAIS E POPULACIONAIS
#
# Componentes avaliados:
#   n_h_original: tabela_amostra_original.xlsx
#   N_h_original: tabela_populacao_original.xlsx
#   n_h_atual: TARGETID distintos por strata_id e ano
#   N_h_atual: totais_estratos_nasadem.csv
#
# O diagnostico inclui todos os estratos, inclusive os que
# posteriormente possam ser classificados como vazios.
# ------------------------------------------------------------

diagnosticos_nh_atual <- list()

anos_para_diagnostico <- anos[
  file.exists(
    file.path(
      diretorio_harmonizado,
      paste0("tabela_", anos, ".csv")
    )
  )
]

for (ano_diag in anos_para_diagnostico) {

  arquivo_diag <- file.path(
    diretorio_harmonizado,
    paste0("tabela_", ano_diag, ".csv")
  )

  colunas_diag <- names(
    fread(arquivo_diag, nrows = 0, showProgress = FALSE)
  )

  colunas_leitura <- "TARGETID"
  coluna_border_diag <- paste0("border_", ano_diag, "_f")
  if (MODO_SEM_BORDA) {
    if (!coluna_border_diag %in% colunas_diag) {
      stop("Coluna obrigatoria ausente para a versao sem borda: ",
           coluna_border_diag, " no arquivo ", arquivo_diag)
    }
    colunas_leitura <- c(colunas_leitura, coluna_border_diag)
  }
  if (APLICAR_FILTRO_TREINAMENTO) {
    if (!"AMOSTRAS" %in% colunas_diag) {
      stop(
        "A coluna AMOSTRAS nao existe no arquivo do ano ",
        ano_diag, ". O filtro de treinamento e obrigatorio."
      )
    }
    colunas_leitura <- c(colunas_leitura, "AMOSTRAS")
  }

  dados_diag <- fread(
    arquivo_diag,
    select = colunas_leitura,
    colClasses = list(character = "TARGETID"),
    encoding = "UTF-8",
    showProgress = FALSE
  )

  if (APLICAR_FILTRO_TREINAMENTO && "AMOSTRAS" %in% names(dados_diag)) {
    dados_diag <- dados_diag[
      is.na(AMOSTRAS) |
        normalizar_nome(AMOSTRAS) != "TREINAMENTO"
    ]
  }

  if (MODO_SEM_BORDA) {
    dados_diag[, border_final := converter_border_final(
      get(coluna_border_diag), ano_diag, arquivo_diag
    )]
    dados_diag <- dados_diag[border_final == FALSE]
  }

  dados_diag[, TARGETID := as.character(TARGETID)]

  dados_diag <- merge(
    dados_diag,
    points_strata[, .(TARGETID, strata_id)],
    by = "TARGETID",
    all.x = TRUE,
    sort = FALSE
  )

  if (anyNA(dados_diag$strata_id)) {
    ids_sem_estrato <- unique(dados_diag[is.na(strata_id), TARGETID])
    stop(
      "TARGETID sem correspondencia em points_strata.csv no ano ",
      ano_diag, ": ",
      paste(head(ids_sem_estrato, 10), collapse = ", ")
    )
  }

  nh_ano <- dados_diag[
    ,
    .(n_h_atual = uniqueN(TARGETID)),
    by = strata_id
  ]

  diagnostico_ano <- merge(
    dimensao_estratos,
    nh_ano,
    by = "strata_id",
    all = TRUE
  )

  diagnostico_ano[
    is.na(n_h_atual),
    n_h_atual := 0L
  ]

  diagnostico_ano[, ano := as.integer(ano_diag)]

  # Indicadores explícitos para facilitar a auditoria.
  diagnostico_ano[
    ,
    `:=`(
      zero_n_h_original = !is.na(n_h_original) & n_h_original == 0,
      zero_N_h_original = !is.na(N_h_original) & N_h_original == 0,
      zero_n_h_atual = n_h_atual == 0,
      zero_N_h_atual = !is.na(N_h_atual) & N_h_atual == 0,
      ausente_n_h_original = is.na(n_h_original),
      ausente_N_h_original = is.na(N_h_original),
      ausente_N_h_atual = is.na(N_h_atual)
    )
  ]

  diagnosticos_nh_atual[[as.character(ano_diag)]] <-
    diagnostico_ano
}

diagnostico_completo_nh_Nh <- rbindlist(
  diagnosticos_nh_atual,
  use.names = TRUE,
  fill = TRUE
)

setcolorder(
  diagnostico_completo_nh_Nh,
  c(
    "ano", "strata_id",
    "n_h_original", "N_h_original",
    "n_h_atual", "N_h_atual",
    setdiff(
      names(diagnostico_completo_nh_Nh),
      c(
        "ano", "strata_id",
        "n_h_original", "N_h_original",
        "n_h_atual", "N_h_atual"
      )
    )
  )
)

setorder(diagnostico_completo_nh_Nh, ano, strata_id)

fwrite(
  diagnostico_completo_nh_Nh,
  file.path(
    diretorio_bases_pesos,
    "diagnostico_completo_nh_Nh_original_atual.csv"
  ),
  bom = TRUE
)

# Resumo dos zeros, ausências e valores negativos por componente.
resumo_diagnostico_nh_Nh <- diagnostico_completo_nh_Nh[
  ,
  .(
    n_estratos = uniqueN(strata_id),
    n_zero_n_h_original = uniqueN(strata_id[zero_n_h_original]),
    n_zero_N_h_original = uniqueN(strata_id[zero_N_h_original]),
    n_zero_n_h_atual = uniqueN(strata_id[zero_n_h_atual]),
    n_zero_N_h_atual = uniqueN(strata_id[zero_N_h_atual]),
    n_ausente_n_h_original = uniqueN(strata_id[ausente_n_h_original]),
    n_ausente_N_h_original = uniqueN(strata_id[ausente_N_h_original]),
    n_ausente_N_h_atual = uniqueN(strata_id[ausente_N_h_atual]),
    n_negativo_n_h_original = uniqueN(strata_id[!is.na(n_h_original) & n_h_original < 0]),
    n_negativo_N_h_original = uniqueN(strata_id[!is.na(N_h_original) & N_h_original < 0]),
    n_negativo_n_h_atual = uniqueN(strata_id[!is.na(n_h_atual) & n_h_atual < 0]),
    n_negativo_N_h_atual = uniqueN(strata_id[!is.na(N_h_atual) & N_h_atual < 0])
  ),
  by = ano
]

fwrite(
  resumo_diagnostico_nh_Nh,
  file.path(
    diretorio_bases_pesos,
    "resumo_diagnostico_nh_Nh_original_atual.csv"
  ),
  bom = TRUE
)

message(
  "Diagnostico completo de nh e Nh (originais e atuais) salvo em: ",
  file.path(
    diretorio_bases_pesos,
    "diagnostico_completo_nh_Nh_original_atual.csv"
  )
)

# Identificar estratos teoricos vazios nas duas tabelas originais.
# Esses estratos possuem n_h_original = 0 e N_h_original = 0.
zeros_amostra <- amostra_original[n_h_original == 0, strata_id]
zeros_pop_original <- populacao_original[N_h_original == 0, strata_id]

zeros_nao_coincidentes <- setdiff(
  union(zeros_amostra, zeros_pop_original),
  intersect(zeros_amostra, zeros_pop_original)
)

if (length(zeros_nao_coincidentes) > 0L) {
  stop(
    "Foram encontrados estratos com zero em apenas um dos componentes ",
    "originais (n_h_original ou N_h_original). Verifique: ",
    paste(zeros_nao_coincidentes, collapse = ", ")
  )
}

estratos_vazios_originais <- intersect(
  zeros_amostra,
  zeros_pop_original
)

# Verificar compatibilidade entre as tres fontes de dimensao.
chaves_amostra <- amostra_original$strata_id
chaves_populacao <- populacao_original$strata_id
chaves_atual <- populacao_atual$strata_id

faltam_na_populacao_original <- setdiff(
  chaves_amostra,
  chaves_populacao
)
faltam_na_amostra_original <- setdiff(
  chaves_populacao,
  chaves_amostra
)
# A tabela atualizada pode nao listar estratos teoricos vazios.
faltam_na_populacao_atual <- setdiff(
  setdiff(union(chaves_amostra, chaves_populacao), estratos_vazios_originais),
  chaves_atual
)

if (length(faltam_na_populacao_original) > 0L ||
    length(faltam_na_amostra_original) > 0L ||
    length(faltam_na_populacao_atual) > 0L) {
  stop(
    "Incompatibilidade entre os codigos de estratos das tabelas de dimensao.\n",
    "Na tabela_amostra_original.xlsx, mas ausentes na tabela_populacao_original.xlsx: ",
    paste(faltam_na_populacao_original, collapse = ", "), "\n",
    "Na tabela_populacao_original.xlsx, mas ausentes na tabela_amostra_original.xlsx: ",
    paste(faltam_na_amostra_original, collapse = ", "), "\n",
    "Ausentes em totais_estratos_nasadem.csv: ",
    paste(faltam_na_populacao_atual, collapse = ", ")
  )
}

# ------------------------------------------------------------
# Classificacao e exclusao de estratos estruturalmente vazios.
#
# A classificacao inicial e feita pelas tabelas originais:
# n_h_original = 0 e N_h_original = 0.
# O diagnostico completo acima verifica n_h_atual em TODOS os
# anos e registra N_h_atual, sem usar N_h_atual isoladamente
# para decidir se o estrato sera excluido.
# ------------------------------------------------------------

if (length(estratos_vazios_originais) > 0L) {

  diagnostico_vazios <- diagnostico_completo_nh_Nh[
    strata_id %in% estratos_vazios_originais
  ]

  fwrite(
    diagnostico_vazios,
    file.path(
      diretorio_bases_pesos,
      "diagnostico_estratos_vazios_todos_componentes.csv"
    ),
    bom = TRUE
  )

  estratos_vazios_com_nh_atual <- diagnostico_vazios[
    n_h_atual > 0,
    .(
      anos_com_pontos = paste(sort(unique(ano)), collapse = ", "),
      maior_n_h_atual = max(n_h_atual, na.rm = TRUE)
    ),
    by = strata_id
  ]

  if (nrow(estratos_vazios_com_nh_atual) > 0L) {
    print(estratos_vazios_com_nh_atual)

    stop(
      "O diagnostico encontrou n_h_atual > 0 em estratos com ",
      "n_h_original = 0 e N_h_original = 0. Verifique a associacao ",
      "TARGETID-strata_id e os arquivos anuais. Consulte os arquivos de ",
      "diagnostico completo."
    )
  }

  message(
    "Os ", length(estratos_vazios_originais),
    " estratos com n_h_original = 0 e N_h_original = 0 ",
    "tambem apresentam n_h_atual = 0 em todos os anos. ",
    "Serão excluidos da dimensao analitica."
  )

  dimensao_estratos <- dimensao_estratos[
    !strata_id %in% estratos_vazios_originais
  ]
}

# Apos a exclusao dos estratos vazios, todos os componentes
# remanescentes devem ser estritamente positivos.
if (
  any(dimensao_estratos$n_h_original <= 0, na.rm = TRUE) ||
  any(dimensao_estratos$N_h_original <= 0, na.rm = TRUE) ||
  any(dimensao_estratos$N_h_atual <= 0, na.rm = TRUE)
) {
  stop(
    "Ainda existem tamanhos amostrais ou populacionais nao positivos ",
    "nos estratos nao vazios. Verifique a dimensao dos estratos."
  )
}

# Manter as tabelas componentes sincronizadas com a dimensao valida.
amostra_original <- dimensao_estratos[
  , .(strata_id, n_h_original)
]
populacao_original <- dimensao_estratos[
  , .(strata_id, N_h_original)
]
populacao_atual <- dimensao_estratos[
  , .(strata_id, N_h_atual)
]

# Peso original e fator de ajuste populacional.
dimensao_estratos[
  ,
  w_original := N_h_original / n_h_original
]

dimensao_estratos[
  ,
  fator_ajuste_populacional := N_h_atual / N_h_original
]

# n_h_atual e o fator de ajuste amostral serao calculados
# separadamente para cada ano durante o processamento.


# ============================================================
# 7. DIAGNOSTICO DOS ARQUIVOS ANUAIS
# ============================================================

anos_validos <- integer()
diagnosticos_arquivos <- list()

for (ano in anos) {

  arquivo_ano <- file.path(
    diretorio_harmonizado,
    paste0("tabela_", ano, ".csv")
  )

  if (!file.exists(arquivo_ano)) {
    warning("Arquivo anual ausente: ", arquivo_ano)
    next
  }

  cabecalho <- names(
    fread(
      arquivo_ano,
      nrows = 0,
      showProgress = FALSE
    )
  )

  if (
    APLICAR_FILTRO_TREINAMENTO &&
      !"AMOSTRAS" %in% cabecalho
  ) {
    stop(
      "A coluna AMOSTRAS nao existe no arquivo do ano ",
      ano, ". O filtro de treinamento e obrigatorio."
    )
  }

  coluna_bioma <- if (
    COLUNA_BIOMA_PREFERENCIAL %in% cabecalho
  ) {
    COLUNA_BIOMA_PREFERENCIAL
  } else if ("BIOMA_250K" %in% cabecalho) {
    "BIOMA_250K"
  } else {
    NA_character_
  }

  necessarias <- c(
    "TARGETID",
    paste0("user_", 1:9),
    paste0("class_", ano, "_", 1:9),
    "classe_mapa_c11"
  )

  if (MODO_SEM_BORDA) {
    necessarias <- c(necessarias, paste0("border_", ano, "_f"))
  }

  faltantes <- setdiff(necessarias, cabecalho)

  if (is.na(coluna_bioma)) {
    faltantes <- c(faltantes, "BIOMA_500K ou BIOMA_250K")
  }

  if (length(faltantes) > 0L) {
    stop(
      "Arquivo do ano ", ano,
      " possui colunas obrigatorias ausentes: ",
      paste(faltantes, collapse = ", "),
      ". Arquivo: ", arquivo_ano
    )
  }

  anos_validos <- c(anos_validos, ano)

  diagnosticos_arquivos[[as.character(ano)]] <- data.table(
    ano = ano,
    arquivo = basename(arquivo_ano),
    possui_AMOSTRAS = "AMOSTRAS" %in% cabecalho,
    coluna_bioma = coluna_bioma
  )
}

if (length(anos_validos) == 0L) {
  stop("Nenhum arquivo anual valido foi encontrado.")
}

diagnostico_arquivos <- rbindlist(
  diagnosticos_arquivos,
  use.names = TRUE,
  fill = TRUE
)

# O mapeamento TARGETID -> strata_id sera validado durante a leitura
# principal de cada ano, evitando uma segunda leitura integral dos arquivos.
diagnostico_mapeamento_anuais <- list()



# ============================================================
# V4 - PROCESSAMENTO INCREMENTAL POR ANO E NIVEL
# ============================================================
# Nao acumula os 40 anos em memoria.
# Cada ano e lido uma vez, transformado em formato longo e
# processado sequencialmente em L1, L2 e L3.
# Cada produto anual e exportado imediatamente.
# ============================================================

niveis <- c("l1", "l2", "l3")

# Controle de saidas: evita misturar resultados de execucoes anteriores.
# Se desejar retomar uma execucao interrompida, altere LIMPAR_SAIDAS para FALSE
# e utilize apenas anos ainda nao processados, verificando os arquivos existentes.
LIMPAR_SAIDAS <- TRUE

if (LIMPAR_SAIDAS) {
  arquivos_controlados <- c(
    file.path(diretorio_bases_legenda, paste0("dados_", niveis, ".csv")),
    file.path(diretorio_bases_pesos, paste0("dados_", niveis, "_pesos.csv")),
    file.path(diretorio_bases_legenda, paste0("resumo_", niveis, ".csv")),
    file.path(diretorio_bases_legenda, paste0("resumo_anual_", niveis, ".csv")),
    file.path(diretorio_bases_legenda, paste0("concordancia_bioma_ano_", niveis, ".csv")),
    file.path(diretorio_bases_legenda, paste0("concordancia_interprete_", niveis, ".csv")),
    file.path(diretorio_bases_legenda, paste0("concordancia_interprete_ano_", niveis, ".csv")),
    file.path(diretorio_bases_pesos, paste0("diagnostico_pesos_estrato_", niveis, ".csv")),
    file.path(diretorio_bases_pesos, paste0("diagnostico_rateio_pesos_", niveis, ".csv")),
    file.path(diretorio_bases_legenda, c(
      "diagnostico_anual.csv", "diagnostico_arquivos_anuais.csv",
      "classes_textuais_sem_mapeamento.csv", "resumo_comparativo_l1_l2_l3.csv"
    )),
    file.path(diretorio_bases_pesos, c(
      "diagnostico_mapeamento_TARGETID_strata.csv",
      "indice_bases_pesos_anuais.csv"
    ))
  )
  arquivos_controlados <- unlist(arquivos_controlados, use.names = FALSE)
  unlink(arquivos_controlados[file.exists(arquivos_controlados)])
  arquivos_pos_antigos <- list.files(
    diretorio_bases_pesos,
    pattern = "^(diagnostico_pos_estratificacao_|celulas_populacionais_sem_amostra_|erro_celulas_amostrais_sem_populacao_)",
    full.names = TRUE
  )
  if (length(arquivos_pos_antigos)) unlink(arquivos_pos_antigos)
}

# Estruturas pequenas: armazenam somente resumos e diagnosticos agregados.
resumos_anuais <- setNames(vector("list", length(niveis)), niveis)
concordancias_bioma <- setNames(vector("list", length(niveis)), niveis)
concordancias_interprete <- setNames(vector("list", length(niveis)), niveis)
diagnosticos_pesos <- setNames(vector("list", length(niveis)), niveis)
diagnosticos_rateio <- setNames(vector("list", length(niveis)), niveis)
diagnosticos_pos <- setNames(vector("list", length(niveis)), niveis)
diagnosticos_pos_sem_amostra <- setNames(vector("list", length(niveis)), niveis)
indice_arquivos <- list()
diagnosticos_anuais <- list()
diagnosticos_mapeamento <- list()
classes_nao_mapeadas_lista <- list()

# Acumuladores para resumos gerais, sem guardar as bases completas.
acumuladores <- setNames(vector("list", length(niveis)), niveis)
for (nv in niveis) {
  acumuladores[[nv]] <- list(
    n_registros = 0,
    n_TARGETID_ano = 0,
    n_interpretes = character(),
    n_biomas = character(),
    n_classes_interprete = integer(),
    n_classes_mapbiomas = integer(),
    n_concordancias = 0,
    n_discordancias = 0,
    soma_acerto = 0,
    soma_peso = 0,
    n_com_peso = 0,
    peso_minimo = Inf,
    peso_maximo = -Inf
  )
}

# Exportacao incremental: primeiro ano cria o arquivo; anos seguintes
# acrescentam linhas sem repetir o cabecalho.
exportar_incremental <- function(x, arquivo) {
  if (nrow(x) == 0L) return(invisible(NULL))
  fwrite(
    x,
    arquivo,
    bom = !file.exists(arquivo),
    append = file.exists(arquivo),
    col.names = !file.exists(arquivo)
  )
  invisible(NULL)
}

# Identifica colunas de saida sem manter objetos auxiliares grandes.
colunas_prioritarias <- c(
  "ano", "ano_c", "registro_id", "id_avaliacao", "TARGETID",
  "ponto_ano", "ponto_ano_interprete", "posicao", "interprete",
  "bioma", "AMOSTRAS", "nivel_legenda", "classe_original",
  "classe_mapa_original", "classe_final", "classification_original",
  "reference_original", "reference_pos_estrato", "classe_pos_estrato",
  "nome_classe_pos_estrato", "classe", "classe_mapa",
  "nome_classe", "nome_classe_mapa", "acerto", "strata_id",
  "n_h_original", "n_h_atual", "N_h_original", "N_h_atual",
  "w_original", "fator_ajuste_populacional",
  "fator_ajuste_amostral", "w_ajustado", "peso_recalculado",
  "supercarta", "N_pos_estrato",
  "soma_pesos_pos_estrato", "fator_pos_estratificacao",
  "peso_amostral_ponto", "n_interpretes_ponto",
  "n_avaliacoes_ponto", "n_avaliacoes_interprete_ponto",
  "peso_amostral_ajustado", "peso_amostral"
)

colunas_peso <- c(
  "n_h_original", "n_h_atual", "N_h_original", "N_h_atual",
  "w_original", "fator_ajuste_populacional",
  "fator_ajuste_amostral", "w_ajustado", "peso_recalculado",
  "N_pos_estrato",
  "soma_pesos_pos_estrato", "fator_pos_estratificacao",
  "peso_amostral_ponto", "n_interpretes_ponto",
  "n_avaliacoes_ponto", "n_avaliacoes_interprete_ponto",
  "peso_amostral_ajustado", "peso_amostral"
)

if (!exists("pop_pos_estratos", inherits = TRUE) ||
    !is.list(pop_pos_estratos) ||
    !all(c("l1", "l2", "l3") %in% names(pop_pos_estratos))) {
  stop(
    "pop_pos_estratos nao foi preparado corretamente. Execute o script " ,
    "completo desde o inicio; a tabela populacional deve ser preparada " ,
    "antes do loop anual."
  )
}

for (ano in anos_validos) {

  tempo_inicio <- Sys.time()
  cat("\n============================================================\n")
  cat("PROCESSANDO ANO:", ano, "\n")
  cat("============================================================\n")

  arquivo_ano <- file.path(
    diretorio_harmonizado,
    paste0("tabela_", ano, ".csv")
  )

  # ----------------------------------------------------------
  # A. LEITURA SELETIVA DO ANO
  # ----------------------------------------------------------
  cabecalho_ano <- names(fread(
    arquivo_ano, nrows = 0L, showProgress = FALSE
  ))

  coluna_bioma <- if (COLUNA_BIOMA_PREFERENCIAL %in% cabecalho_ano) {
    COLUNA_BIOMA_PREFERENCIAL
  } else {
    "BIOMA_250K"
  }

  colunas_leitura <- intersect(
    unique(c(
      "TARGETID", paste0("user_", 1:9),
      paste0("class_", ano, "_", 1:9),
      "classe_mapa_c11", paste0("class_", ano, "_f"),
      "AMOSTRAS", "CARTA_2", coluna_bioma,
      if (MODO_SEM_BORDA) paste0("border_", ano, "_f")
    )),
    cabecalho_ano
  )

  dados <- fread(
    arquivo_ano,
    select = colunas_leitura,
    colClasses = "character",
    encoding = "UTF-8",
    showProgress = FALSE
  )

  dados[, registro_id := .I]
  n_antes_filtro <- nrow(dados)

  n_pontos_antes_borda <- uniqueN(dados$TARGETID)
  n_pontos_borda_removidos <- 0L
  n_avaliacoes_borda_removidas <- 0L

  if (MODO_SEM_BORDA) {
    coluna_border <- paste0("border_", ano, "_f")
    dados[, border_final := converter_border_final(
      get(coluna_border), ano, arquivo_ano
    )]
    n_pontos_borda_removidos <- uniqueN(dados[border_final == TRUE, TARGETID])
    n_avaliacoes_borda_removidas <- sum(dados$border_final == TRUE)
    dados <- dados[border_final == FALSE]
    dados[, border_final := NULL]
  }

  if (APLICAR_FILTRO_TREINAMENTO) {
    if (!"AMOSTRAS" %in% names(dados)) {
      stop("Coluna AMOSTRAS ausente no ano ", ano)
    }
    dados <- dados[
      is.na(AMOSTRAS) |
        normalizar_nome(AMOSTRAS) != "TREINAMENTO"
    ]
  } else if (!"AMOSTRAS" %in% names(dados)) {
    dados[, AMOSTRAS := NA_character_]
  }

  n_depois_filtro <- nrow(dados)

  dados[, TARGETID := limpar_texto(TARGETID)]
  dados[, bioma := padronizar_bioma(get(coluna_bioma))]
  dados <- dados[!is.na(TARGETID)]

  if (anyDuplicated(dados$TARGETID)) {
    stop("TARGETID duplicado na tabela anual de ", ano)
  }

  # ----------------------------------------------------------
  # B. MAPEAMENTO DAS CLASSES E DOS ESTRATOS
  # ----------------------------------------------------------
  coluna_mapa <- "classe_mapa_c11"
  colunas_classes <- paste0("class_", ano, "_", 1:9)

  dados[, classe_mapa_original := limpar_texto(get(coluna_mapa))]
  dados[, classe_mapa_id := mapear_classe(classe_mapa_original)]

  for (j in 1:9) {
    dados[, paste0("classe_id_", j) := mapear_classe(get(colunas_classes[j]))]
  }

  coluna_final <- paste0("class_", ano, "_f")
  if (coluna_final %in% names(dados)) {
    dados[, classe_final := limpar_texto(get(coluna_final))]
  } else {
    dados[, classe_final := NA_character_]
  }

  textos_classes <- unique(unlist(
    c(
      list(dados$classe_mapa_original),
      lapply(colunas_classes, function(z) limpar_texto(dados[[z]]))
    ),
    use.names = FALSE
  ))
  sem_mapa <- textos_classes[
    !is.na(textos_classes) & is.na(mapear_classe(textos_classes))
  ]
  if (length(sem_mapa)) {
    classes_nao_mapeadas_lista[[as.character(ano)]] <- data.table(
      ano = as.integer(ano),
      classe_original = unique(sem_mapa)
    )
  }

  dados[, strata_id := points_strata$strata_id[
    match(TARGETID, points_strata$TARGETID)
  ]]

  if (anyNA(dados$strata_id)) {
    ids <- unique(dados[is.na(strata_id), TARGETID])
    stop(
      "TARGETID sem strata_id em ", ano, ": ",
      paste(head(ids, 10), collapse = ", ")
    )
  }

  # Correcao Claude (01/12/2026): supercarta da pos-estratificacao = CARTA_2
  # (carta 1:1.000.000 onde o ponto esta), a mesma geografia das contagens
  # populacionais. O prefixo de strata_id difere da CARTA_2 em ~29% dos pontos.
  # strata_id continua sendo usado no peso de desenho N_h/n_h.
  if (!"CARTA_2" %in% names(dados)) stop("Coluna CARTA_2 ausente no ano ", ano)
  dados[, supercarta := limpar_texto(CARTA_2)]
  if (anyNA(dados$supercarta)) stop("CARTA_2 vazia em ", ano)

  if (length(estratos_vazios_originais)) {
    dados <- dados[!strata_id %in% estratos_vazios_originais]
  }

  if (nrow(dados) == 0L) {
    warning("Nenhum registro permaneceu no ano ", ano)
    next
  }

  diagnosticos_mapeamento[[as.character(ano)]] <- dados[, .(
    ano = as.integer(ano),
    n_TARGETID = uniqueN(TARGETID),
    n_strata_id = uniqueN(strata_id)
  )]

  # ----------------------------------------------------------
  # C. FORMATO LONGO: NO MAXIMO UM ANO NA MEMORIA
  # ----------------------------------------------------------
  lista_avaliacoes <- vector("list", 9L)
  for (j in 1:9) {
    lista_avaliacoes[[j]] <- data.table(
      ano = as.integer(ano),
      registro_id = dados$registro_id,
      TARGETID = dados$TARGETID,
      bioma = dados$bioma,
      AMOSTRAS = dados$AMOSTRAS,
      posicao = as.integer(j),
      interprete = limpar_texto(dados[[paste0("user_", j)]]),
      classe_original = limpar_texto(dados[[colunas_classes[j]]]),
      classe_id = dados[[paste0("classe_id_", j)]],
      classe_mapa_original = dados$classe_mapa_original,
      classe_mapa_id = dados$classe_mapa_id,
      classe_final = dados$classe_final,
      strata_id = dados$strata_id,
      supercarta = dados$supercarta
    )
  }

  base_ano <- rbindlist(lista_avaliacoes, use.names = TRUE)
  rm(lista_avaliacoes, dados)
  base_ano <- base_ano[
    !is.na(interprete) & !is.na(classe_id)
  ]

  if (nrow(base_ano) == 0L) {
    warning("Nenhuma avaliacao individual valida no ano ", ano)
    rm(base_ano)
    gc(verbose = FALSE)
    next
  }

  base_ano[, id_avaliacao := paste(ano, registro_id, posicao, sep = "_")]
  base_ano[, ponto_ano := paste(TARGETID, ano, sep = "__")]
  base_ano[, ponto_ano_interprete := paste(TARGETID, ano, interprete, sep = "__")]
  base_ano[, ano_c := (ano - centro_ano) / 10]

  # Verificacoes de invariancia por ponto no ano.
  if (base_ano[, any(uniqueN(strata_id) > 1L), by = TARGETID][, any(V1)]) {
    stop("TARGETID associado a mais de um estrato no ano ", ano)
  }
  if (base_ano[, any(uniqueN(bioma[!is.na(bioma)]) > 1L), by = TARGETID][, any(V1)]) {
    stop("TARGETID associado a mais de um bioma no ano ", ano)
  }
  if (anyDuplicated(base_ano$id_avaliacao)) {
    stop("id_avaliacao duplicado no ano ", ano)
  }

  diagnosticos_anuais[[as.character(ano)]] <- data.table(
    ano = as.integer(ano),
    registros_antes_filtro = n_antes_filtro,
    registros_apos_filtro = n_depois_filtro,
    registros_removidos = n_antes_filtro - n_depois_filtro,
    pontos_antes_filtro_borda = n_pontos_antes_borda,
    pontos_borda_removidos = n_pontos_borda_removidos,
    avaliacoes_borda_removidas = n_avaliacoes_borda_removidas,
    n_TARGETID = uniqueN(base_ano$TARGETID),
    n_avaliacoes_validas = nrow(base_ano),
    n_interpretes = uniqueN(base_ano$interprete),
    n_biomas = uniqueN(base_ano$bioma)
  )

  # ----------------------------------------------------------
  # D. PROCESSAR L1, L2 E L3 SEQUENCIALMENTE
  # ----------------------------------------------------------
  for (nivel in niveis) {

    cat("\nAno ", ano, " | nivel ", toupper(nivel), "\n", sep = "")
    dados_nivel <- copy(base_ano)

    dados_nivel[, classification := as.integer(classe_id)]
    dados_nivel[, classification_original := as.integer(classe_id)]
    dados_nivel[, reference_original := as.integer(classe_mapa_id)]

    # A chave da pos-estratificacao e criada da classe MapBiomas ORIGINAL,
    # antes das transformacoes condicionadas a classe do interprete.
    # A mesma funcao e aplicada a tabela populacional.
    dados_nivel[, reference_pos_estrato :=
                  harmonizar_reference_populacao(reference_original)]

    # Harmonizacao completa para a comparacao interprete x MapBiomas.
    dados_nivel[, reference := reference_original]
    if (nrow(dados_nivel) > 0L) {
      dados_nivel <- config_class(dados_nivel)
    }

    # Filtros depois da harmonizacao. A chave de pos-estrato tambem e
    # verificada para manter a mesma populacao elegivel.
    dados_nivel <- dados_nivel[
      !is.na(classification) & !is.na(reference) &
        !is.na(reference_pos_estrato)
    ]
    dados_nivel <- dados_nivel[
      !classification %in% IGNORED_CLASSES &
        !reference %in% IGNORED_CLASSES &
        !reference_pos_estrato %in% IGNORED_CLASSES
    ]

    if (nrow(dados_nivel) > 0L) {
      resultado_classes <- get_classes(dados_nivel, level = nivel)
      dados_nivel <- resultado_classes[[1L]]
      rm(resultado_classes)
    }

    if (nrow(dados_nivel) == 0L) {
      warning("Sem observacoes elegiveis em ", toupper(nivel), " no ano ", ano)
      rm(dados_nivel)
      next
    }

    # --------------------------------------------------------
    # D1. DENOMINADOR DE NAO RESPOSTA ESPECIFICO DO NIVEL
    # --------------------------------------------------------
    # Cada TARGETID elegivel e contado uma unica vez por estrato.
    n_h_nivel <- unique(
      dados_nivel[, .(TARGETID, strata_id)]
    )[, .(n_h_atual = uniqueN(TARGETID)), by = strata_id]

    n_h_nivel <- merge(
      n_h_nivel,
      dimensao_estratos[, .(
        strata_id, n_h_original, N_h_original, N_h_atual,
        w_original, fator_ajuste_populacional
      )],
      by = "strata_id",
      all.x = TRUE,
      sort = FALSE
    )

    if (anyNA(n_h_nivel$N_h_atual) ||
        anyNA(n_h_nivel$n_h_original) ||
        any(n_h_nivel$n_h_atual <= 0L)) {
      stop("Dimensao amostral/populacional inconsistente em ",
           toupper(nivel), " no ano ", ano)
    }

    n_h_nivel[, fator_ajuste_amostral := n_h_original / n_h_atual]
    n_h_nivel[, w_ajustado := w_original *
                fator_ajuste_populacional *
                fator_ajuste_amostral]
    n_h_nivel[, peso_recalculado := N_h_atual / n_h_atual]

    erro_formula <- max(abs(n_h_nivel$w_ajustado -
                              n_h_nivel$peso_recalculado))
    if (!is.finite(erro_formula) || erro_formula > 1e-8) {
      stop("Falha na identidade dos pesos em ", toupper(nivel),
           ", ano ", ano)
    }

    # Valida soma dos pesos-base no nivel populacional observado.
    n_h_nivel[, soma_pesos_estrato := n_h_atual * peso_recalculado]
    n_h_nivel[, erro_Nh := soma_pesos_estrato - N_h_atual]

    if (any(abs(n_h_nivel$erro_Nh) > pmax(1e-6, 1e-10 * n_h_nivel$N_h_atual))) {
      stop("Soma dos pesos nao recupera N_h em ", toupper(nivel),
           ", ano ", ano)
    }

    dados_nivel <- merge(
      dados_nivel,
      n_h_nivel[, .(
        strata_id, n_h_atual, n_h_original, N_h_original, N_h_atual,
        w_original, fator_ajuste_populacional,
        fator_ajuste_amostral, w_ajustado, peso_recalculado
      )],
      by = "strata_id",
      all.x = TRUE,
      sort = FALSE
    )

    if (anyNA(dados_nivel$peso_recalculado)) {
      stop("Unidades sem peso-base em ", toupper(nivel), ", ano ", ano)
    }

    dados_nivel[, peso_amostral_ponto := as.numeric(peso_recalculado)]

    # --------------------------------------------------------
    # D2. RATEIO DO PESO ENTRE AVALIACOES VALIDAS
    # --------------------------------------------------------
    dados_nivel[, n_interpretes_ponto := uniqueN(interprete),
                by = .(TARGETID, ano)]
    dados_nivel[, n_avaliacoes_ponto := .N,
                by = .(TARGETID, ano)]
    dados_nivel[, n_avaliacoes_interprete_ponto := .N,
                by = .(TARGETID, ano, interprete)]

    # Preservar o peso anterior a pos-estratificacao.
    dados_nivel[, peso_amostral_ajustado :=
                  peso_amostral_ponto / n_avaliacoes_ponto]

    validacao_rateio <- dados_nivel[, .(
      n_avaliacoes = .N,
      n_pesos_ponto = uniqueN(peso_amostral_ponto),
      peso_ponto = first(peso_amostral_ponto),
      soma_pesos = sum(peso_amostral_ajustado)
    ), by = .(TARGETID, ano)]

    if (any(validacao_rateio$n_pesos_ponto != 1L) ||
        any(abs(validacao_rateio$soma_pesos -
                  validacao_rateio$peso_ponto) > 1e-8)) {
      stop("Falha na conservacao do peso por TARGETID em ",
           toupper(nivel), ", ano ", ano)
    }

    # --------------------------------------------------------
    # D2.1 POS-ESTRATIFICACAO: COLECAO 11
    # --------------------------------------------------------
    # Calibracao nas margens supercarta x categoria x ano.
    # O denominador soma os pesos ajustados rateados; assim, cada
    # TARGETID contribui com seu peso-base uma unica vez no total.

    ano_sel_pos <- ano  # correcao Claude: "..ano" no i falha no data.table 1.18
    pop_ano_nivel <- pop_pos_estratos[[nivel]][ano == ano_sel_pos]
    if (nrow(pop_ano_nivel) == 0L) {
      stop("Nao ha totais populacionais da Colecao 11 para ",
           toupper(nivel), " no ano ", ano)
    }

    soma_pos <- dados_nivel[, .(
      soma_pesos_pos_estrato = sum(peso_amostral_ajustado),
      n_TARGETID_pos = uniqueN(TARGETID),
      n_avaliacoes_pos = .N
    ), by = .(supercarta, ano, classe_pos_estrato)]

    pos_comparacao <- merge(
      soma_pos,
      pop_ano_nivel,
      by = c("supercarta", "ano", "classe_pos_estrato"),
      all.x = TRUE,
      sort = FALSE
    )

    celulas_sem_total <- pos_comparacao[
      is.na(N_pos_estrato) | N_pos_estrato <= 0
    ]
    if (nrow(celulas_sem_total) > 0L) {
      fwrite(
        celulas_sem_total,
        file.path(diretorio_bases_pesos,
                  paste0("erro_celulas_amostrais_sem_populacao_", nivel,
                         "_", ano, ".csv")),
        bom = TRUE
      )
      stop("Existem celulas amostrais sem total populacional positivo na ",
           "Colecao 11 em ", toupper(nivel), ", ano ", ano,
           ". Consulte o arquivo erro_celulas_amostrais_sem_populacao.")
    }

    pos_comparacao[, fator_pos_estratificacao :=
                     N_pos_estrato / soma_pesos_pos_estrato]
    pos_comparacao[, erro_calibracao_esperado :=
                     soma_pesos_pos_estrato * fator_pos_estratificacao -
                     N_pos_estrato]

    if (any(!is.finite(pos_comparacao$fator_pos_estratificacao)) ||
        any(pos_comparacao$fator_pos_estratificacao <= 0)) {
      stop("Fator de pos-estratificacao invalido em ",
           toupper(nivel), ", ano ", ano)
    }

    # Identificar celulas populacionais sem unidade amostral.
    sem_amostra <- pop_ano_nivel[
      !soma_pos,
      on = .(supercarta, ano, classe_pos_estrato)
    ]
    if (nrow(sem_amostra) > 0L) {
      sem_amostra[, `:=`(nivel = nivel, ano = as.integer(ano))]
      diagnosticos_pos_sem_amostra[[nivel]][[as.character(ano)]] <- sem_amostra
    }

    dados_nivel <- merge(
      dados_nivel,
      pos_comparacao[, .(
        supercarta, ano, classe_pos_estrato,
        N_pos_estrato, soma_pesos_pos_estrato,
        fator_pos_estratificacao
      )],
      by = c("supercarta", "ano", "classe_pos_estrato"),
      all.x = TRUE,
      sort = FALSE
    )

    if (anyNA(dados_nivel$fator_pos_estratificacao)) {
      stop("Avaliacoes sem fator de pos-estratificacao em ",
           toupper(nivel), ", ano ", ano)
    }

    # Nome padronizado consumido pelos algoritmos posteriores:
    # peso_amostral e sempre o peso FINAL.
    dados_nivel[, peso_amostral :=
                  peso_amostral_ajustado * fator_pos_estratificacao]

    validacao_pos <- dados_nivel[, .(
      soma_pesos_calibrados = sum(peso_amostral),
      N_pos_estrato = first(N_pos_estrato),
      fator_pos_estratificacao = first(fator_pos_estratificacao),
      n_TARGETID = uniqueN(TARGETID),
      n_avaliacoes = .N
    ), by = .(supercarta, ano, classe_pos_estrato)]
    validacao_pos[, erro_calibracao :=
                    soma_pesos_calibrados - N_pos_estrato]

    tolerancia_pos <- pmax(1e-6, 1e-10 * validacao_pos$N_pos_estrato)
    if (any(abs(validacao_pos$erro_calibracao) > tolerancia_pos)) {
      stop("A soma dos pesos finais nao recupera os totais populacionais ",
           "em ", toupper(nivel), ", ano ", ano)
    }

    diagnosticos_pos[[nivel]][[as.character(ano)]] <- pos_comparacao[, .(
      ano = as.integer(ano), nivel = nivel, supercarta,
      classe_pos_estrato, n_TARGETID_pos, n_avaliacoes_pos,
      soma_pesos_pos_estrato, N_pos_estrato,
      fator_pos_estratificacao, erro_calibracao_esperado
    )]

    dados_nivel[, acerto := as.integer(classe == classe_mapa)]
    dados_nivel[, nivel_legenda := nivel]
    dados_nivel[, bioma := factor(bioma)]
    dados_nivel[, interprete := factor(interprete)]
    dados_nivel[, ano := as.integer(ano)]
    dados_nivel[, strata_id := as.character(strata_id)]
    dados_nivel[, TARGETID := as.character(TARGETID)]
    dados_nivel[, supercarta := as.character(supercarta)]
    dados_nivel[, peso_amostral_ajustado := as.numeric(peso_amostral_ajustado)]
    dados_nivel[, peso_amostral := as.numeric(peso_amostral)]

    # --------------------------------------------------------
    # D3. ORDENAR E EXPORTAR IMEDIATAMENTE
    # --------------------------------------------------------
    ordem <- intersect(colunas_prioritarias, names(dados_nivel))
    setcolorder(dados_nivel, c(ordem, setdiff(names(dados_nivel), ordem)))

    arquivo_sem_peso <- file.path(
      diretorio_bases_legenda, paste0("dados_", nivel, ".csv")
    )
    arquivo_com_peso <- file.path(
      diretorio_bases_pesos, paste0("dados_", nivel, "_pesos.csv")
    )

    sem_peso <- copy(dados_nivel)
    cols_remover <- intersect(colunas_peso, names(sem_peso))
    if (length(cols_remover)) sem_peso[, (cols_remover) := NULL]

    exportar_incremental(sem_peso, arquivo_sem_peso)
    exportar_incremental(dados_nivel, arquivo_com_peso)

    arquivo_anual <- file.path(
      diretorio_bases_pesos,
      paste0("dados_", nivel, "_pesos_", ano, ".csv")
    )
    fwrite(dados_nivel, arquivo_anual, bom = TRUE)

    indice_arquivos[[paste(nivel, ano, sep = "_")]] <- data.table(
      nivel = nivel,
      ano = as.integer(ano),
      arquivo = basename(arquivo_anual),
      n_registros = nrow(dados_nivel),
      n_TARGETID = uniqueN(dados_nivel$TARGETID),
      n_interpretes = uniqueN(dados_nivel$interprete)
    )

    # --------------------------------------------------------
    # D4. RESUMOS E DIAGNOSTICOS AGREGADOS
    # --------------------------------------------------------
    modelo <- dados_nivel[
      !is.na(acerto) & !is.na(interprete) & !is.na(bioma) &
        !is.na(ano_c) & !is.na(TARGETID)
    ]
    modelo_peso <- modelo[
      is.finite(peso_amostral) & !is.na(peso_amostral) &
        peso_amostral > 0
    ]

    resumos_anuais[[nivel]][[as.character(ano)]] <- data.table(
      nivel = nivel,
      ano = as.integer(ano),
      n_registros = nrow(dados_nivel),
      n_registros_modelo = nrow(modelo),
      n_registros_modelo_com_peso = nrow(modelo_peso),
      n_TARGETID = uniqueN(modelo$TARGETID),
      n_interpretes = uniqueN(modelo$interprete),
      n_biomas = uniqueN(modelo$bioma),
      n_classes_interprete = uniqueN(modelo$classe),
      n_classes_mapbiomas = uniqueN(modelo$classe_mapa),
      n_concordancias = sum(modelo$acerto == 1L),
      n_discordancias = sum(modelo$acerto == 0L),
      concordancia_bruta = if (nrow(modelo)) mean(modelo$acerto) else NA_real_,
      concordancia_ponderada = if (sum(modelo$peso_amostral, na.rm = TRUE) > 0)
        weighted.mean(modelo$acerto, modelo$peso_amostral, na.rm = TRUE) else NA_real_,
      percentual_com_peso = if (nrow(modelo)) mean(is.finite(modelo$peso_amostral)) * 100 else NA_real_,
      peso_minimo = if (nrow(modelo_peso)) min(modelo_peso$peso_amostral) else NA_real_,
      peso_maximo = if (nrow(modelo_peso)) max(modelo_peso$peso_amostral) else NA_real_
    )

    concordancias_bioma[[nivel]][[as.character(ano)]] <- modelo[, .(
      n_avaliacoes = .N,
      n_TARGETID = uniqueN(TARGETID),
      n_concordancias = sum(acerto == 1L),
      n_discordancias = sum(acerto == 0L),
      concordancia = mean(acerto)
    ), by = .(bioma, ano)]

    concordancias_interprete[[nivel]][[as.character(ano)]] <- modelo[, .(
      n_avaliacoes = .N,
      n_TARGETID = uniqueN(TARGETID),
      n_concordancias = sum(acerto == 1L),
      n_discordancias = sum(acerto == 0L),
      concordancia = mean(acerto)
    ), by = .(ano, interprete)]

    diagnosticos_pesos[[nivel]][[as.character(ano)]] <- n_h_nivel[, .(
      ano = as.integer(ano),
      nivel = nivel,
      strata_id,
      n_h_original,
      n_h_atual,
      N_h_original,
      N_h_atual,
      w_original,
      fator_ajuste_populacional,
      fator_ajuste_amostral,
      w_ajustado,
      peso_recalculado,
      soma_pesos_estrato,
      erro_Nh
    )]

    diagnosticos_rateio[[nivel]][[as.character(ano)]] <- validacao_rateio[, .(
      ano = as.integer(ano),
      nivel = nivel,
      n_TARGETID = .N,
      n_avaliacoes = sum(n_avaliacoes),
      maior_erro_absoluto = max(abs(soma_pesos - peso_ponto))
    )]

    # Atualizar acumuladores simples para o resumo final.
    ac <- acumuladores[[nivel]]
    ac$n_registros <- ac$n_registros + nrow(modelo)
    ac$n_TARGETID_ano <- ac$n_TARGETID_ano + uniqueN(modelo$TARGETID)
    ac$n_interpretes <- union(ac$n_interpretes, as.character(modelo$interprete))
    ac$n_biomas <- union(ac$n_biomas, as.character(modelo$bioma))
    ac$n_classes_interprete <- union(ac$n_classes_interprete, modelo$classe)
    ac$n_classes_mapbiomas <- union(ac$n_classes_mapbiomas, modelo$classe_mapa)
    ac$n_concordancias <- ac$n_concordancias + sum(modelo$acerto == 1L)
    ac$n_discordancias <- ac$n_discordancias + sum(modelo$acerto == 0L)
    ac$soma_acerto <- ac$soma_acerto + sum(
      modelo$acerto * modelo$peso_amostral, na.rm = TRUE
    )
    ac$soma_peso <- ac$soma_peso + sum(modelo$peso_amostral, na.rm = TRUE)
    ac$n_com_peso <- ac$n_com_peso + sum(is.finite(modelo$peso_amostral))
    if (nrow(modelo_peso)) {
      ac$peso_minimo <- min(ac$peso_minimo, min(modelo_peso$peso_amostral))
      ac$peso_maximo <- max(ac$peso_maximo, max(modelo_peso$peso_amostral))
    }
    acumuladores[[nivel]] <- ac

    cat(
      "  ", toupper(nivel), ": ", format(nrow(dados_nivel), big.mark = "."),
      " avaliacoes; ", uniqueN(dados_nivel$TARGETID), " TARGETID.\n",
      sep = ""
    )

    rm(
      dados_nivel, sem_peso, modelo, modelo_peso,
      n_h_nivel, validacao_rateio,
      pop_ano_nivel, soma_pos, pos_comparacao,
      celulas_sem_total, sem_amostra, validacao_pos
    )
    invisible(gc(verbose = FALSE))
  }

  # ----------------------------------------------------------
  # E. DIAGNOSTICO DO ANO E LIBERACAO TOTAL
  # ----------------------------------------------------------
  cat(
    "\nAno ", ano, " concluido em ",
    round(as.numeric(difftime(Sys.time(), tempo_inicio, units = "mins")), 2),
    " minuto(s).\n", sep = ""
  )

  rm(base_ano, dados, textos_classes, sem_mapa)
  invisible(gc(verbose = FALSE))
}

# ============================================================
# 9. EXPORTAR DIAGNOSTICOS GERAIS
# ============================================================

diagnostico_anual <- rbindlist(diagnosticos_anuais, fill = TRUE)
fwrite(
  diagnostico_anual,
  file.path(diretorio_bases_legenda, "diagnostico_anual.csv"),
  bom = TRUE
)

fwrite(
  diagnostico_arquivos,
  file.path(diretorio_bases_legenda, "diagnostico_arquivos_anuais.csv"),
  bom = TRUE
)

diagnostico_mapeamento_TARGETID_strata <- rbindlist(
  diagnosticos_mapeamento, fill = TRUE
)
fwrite(
  diagnostico_mapeamento_TARGETID_strata,
  file.path(diretorio_bases_pesos, "diagnostico_mapeamento_TARGETID_strata.csv"),
  bom = TRUE
)

if (length(classes_nao_mapeadas_lista)) {
  fwrite(
    rbindlist(classes_nao_mapeadas_lista, fill = TRUE),
    file.path(diretorio_bases_legenda, "classes_textuais_sem_mapeamento.csv"),
    bom = TRUE
  )
}

# ============================================================
# 10. CONSOLIDAR SOMENTE OS DIAGNOSTICOS PEQUENOS
# ============================================================

resumo_final_lista <- list()

for (nivel in niveis) {
  resumo_ano <- rbindlist(resumos_anuais[[nivel]], fill = TRUE)
  fwrite(
    resumo_ano,
    file.path(diretorio_bases_legenda, paste0("resumo_anual_", nivel, ".csv")),
    bom = TRUE
  )

  ac <- acumuladores[[nivel]]
  resumo_final_lista[[nivel]] <- data.table(
    nivel = nivel,
    n_registros_modelo = ac$n_registros,
    n_TARGETID_soma_anos = ac$n_TARGETID_ano,
    n_interpretes = length(ac$n_interpretes),
    n_biomas = length(ac$n_biomas),
    n_classes_interprete = length(ac$n_classes_interprete),
    n_classes_mapbiomas = length(ac$n_classes_mapbiomas),
    n_concordancias = ac$n_concordancias,
    n_discordancias = ac$n_discordancias,
    concordancia_bruta = if (ac$n_registros > 0)
      ac$n_concordancias / ac$n_registros else NA_real_,
    concordancia_ponderada = if (ac$soma_peso > 0)
      ac$soma_acerto / ac$soma_peso else NA_real_,
    n_avaliacoes_com_peso = ac$n_com_peso,
    peso_minimo = if (is.finite(ac$peso_minimo)) ac$peso_minimo else NA_real_,
    peso_maximo = if (is.finite(ac$peso_maximo)) ac$peso_maximo else NA_real_
  )

  fwrite(
    resumo_final_lista[[nivel]],
    file.path(diretorio_bases_legenda, paste0("resumo_", nivel, ".csv")),
    bom = TRUE
  )

  fwrite(
    rbindlist(concordancias_bioma[[nivel]], fill = TRUE),
    file.path(diretorio_bases_legenda, paste0("concordancia_bioma_ano_", nivel, ".csv")),
    bom = TRUE
  )

  concordancia_interprete_nivel <- rbindlist(
    concordancias_interprete[[nivel]], fill = TRUE
  )
  fwrite(
    concordancia_interprete_nivel,
    file.path(diretorio_bases_legenda, paste0("concordancia_interprete_", nivel, ".csv")),
    bom = TRUE
  )
  fwrite(
    concordancia_interprete_nivel,
    file.path(diretorio_bases_legenda, paste0("concordancia_interprete_ano_", nivel, ".csv")),
    bom = TRUE
  )

  fwrite(
    rbindlist(diagnosticos_pesos[[nivel]], fill = TRUE),
    file.path(diretorio_bases_pesos, paste0("diagnostico_pesos_estrato_", nivel, ".csv")),
    bom = TRUE
  )

  fwrite(
    rbindlist(diagnosticos_rateio[[nivel]], fill = TRUE),
    file.path(diretorio_bases_pesos, paste0("diagnostico_rateio_pesos_", nivel, ".csv")),
    bom = TRUE
  )

  fwrite(
    rbindlist(diagnosticos_pos[[nivel]], fill = TRUE),
    file.path(diretorio_bases_pesos,
              paste0("diagnostico_pos_estratificacao_", nivel, ".csv")),
    bom = TRUE
  )

  sem_amostra_nivel <- if (length(diagnosticos_pos_sem_amostra[[nivel]])) {
    rbindlist(diagnosticos_pos_sem_amostra[[nivel]], fill = TRUE)
  } else {
    data.table(
      supercarta = character(), ano = integer(),
      classe_pos_estrato = integer(), N_pos_estrato = numeric(),
      nivel = character()
    )
  }
  fwrite(
    sem_amostra_nivel,
    file.path(diretorio_bases_pesos,
              paste0("celulas_populacionais_sem_amostra_", nivel, ".csv")),
    bom = TRUE
  )
}

resumo_final <- rbindlist(resumo_final_lista, fill = TRUE)
fwrite(
  resumo_final,
  file.path(diretorio_bases_legenda, "resumo_comparativo_l1_l2_l3.csv"),
  bom = TRUE
)

indice_bases_pesos_anuais <- rbindlist(indice_arquivos, fill = TRUE)
setorder(indice_bases_pesos_anuais, nivel, ano)
fwrite(
  indice_bases_pesos_anuais,
  file.path(diretorio_bases_pesos, "indice_bases_pesos_anuais.csv"),
  bom = TRUE
)

cat("\n============================================================\n")
cat(
  if (MODO_SEM_BORDA) "PREPARACAO INCREMENTAL V4 CONCLUIDA - SEM BORDA\n"
  else "PREPARACAO INCREMENTAL V4 CONCLUIDA - COM TODOS OS PONTOS\n"
)
cat("============================================================\n")
cat("Anos processados:\n")
print(anos_validos)
cat("\nResumo comparativo:\n")
print(resumo_final)
cat("\nBases consolidadas sem pesos:\n")
cat(normalizePath(diretorio_bases_legenda, winslash = "/", mustWork = FALSE), "\n")
cat("\nBases consolidadas com pesos:\n")
cat(normalizePath(diretorio_bases_pesos, winslash = "/", mustWork = FALSE), "\n")
cat("\nObservacoes metodologicas:\n")
cat("- Cada linha representa uma avaliacao individual.\n")
cat("- A unidade amostral e TARGETID.\n")
cat("- O denominador n_h e especifico por ano e nivel de legenda.\n")
cat("- O ajuste de nao resposta e realizado dentro dos estratos.\n")
cat("- O peso-base e rateado entre as avaliacoes validas do ponto/ano/nivel.\n")
cat("- peso_amostral_ajustado preserva o peso antes da pos-estratificacao.\n")
cat("- peso_amostral e o peso final apos calibracao pela Colecao 11.\n")
cat("- A pos-estratificacao utiliza supercarta x categoria x ano.\n")
cat("- Celulas populacionais sem amostra sao diagnosticadas separadamente.\n")
cat("- acerto representa concordancia com MapBiomas, nao verdade de campo.\n")
cat("- O uso de pesos no GLMM nao incorpora automaticamente o desenho amostral complexo.\n")
cat("============================================================\n")


# ============================================================
# 11. EXECUTAR AUTOMATICAMENTE A VERSAO SEM BORDA
# ============================================================
# A versao original ja foi concluida. Agora o mesmo algoritmo e
# executado novamente, com exclusao de border_ANO_f == TRUE.
# O ambiente MODO_SEM_BORDA=1 direciona todas as saidas para
# diretorios separados e ativa a filtragem estrita.
#
# O caminho do script e obtido tanto quando executado por Rscript
# quanto quando aberto via source() no RStudio.
# ============================================================

if (EXECUTAR_DUAS_VERSOES && !MODO_SEM_BORDA) {

  # Tentar identificar o arquivo por diferentes meios:
  # 1. Rscript (--file)
  # 2. source() (sys.frames)
  # 3. Documento ativo no RStudio (inclusive quando executado por selecao)
  arquivo_script <- NULL

  argumentos <- commandArgs(trailingOnly = FALSE)
  argumento_file <- grep("^--file=", argumentos, value = TRUE)

  if (length(argumento_file)) {
    candidato <- sub("^--file=", "", argumento_file[1L])
    if (nzchar(candidato) && file.exists(candidato)) {
      arquivo_script <- candidato
    }
  }

  if (is.null(arquivo_script)) {
    frames_source <- sys.frames()
    arquivos_source <- vapply(
      frames_source,
      function(fr) {
        if (!is.null(fr$ofile)) as.character(fr$ofile) else NA_character_
      },
      character(1)
    )
    arquivos_source <- arquivos_source[!is.na(arquivos_source)]

    if (length(arquivos_source)) {
      candidato <- tail(arquivos_source, 1L)
      if (file.exists(candidato)) {
        arquivo_script <- candidato
      }
    }
  }

  if (is.null(arquivo_script) &&
      requireNamespace("rstudioapi", quietly = TRUE) &&
      rstudioapi::isAvailable()) {
    contexto <- tryCatch(
      rstudioapi::getActiveDocumentContext(),
      error = function(e) NULL
    )

    if (!is.null(contexto) &&
        !is.null(contexto$path) &&
        nzchar(contexto$path) &&
        file.exists(contexto$path)) {
      arquivo_script <- contexto$path
    }
  }

  if (is.null(arquivo_script)) {
    stop(
      paste0(
        "Nao foi possivel identificar o caminho do script para iniciar ",
        "a segunda execucao. No RStudio, salve o arquivo e execute o ",
        "script completo pelo botao Source. Alternativamente, execute ",
        "source('caminho/completo/preparacao_bases_L1_L2_L3_com_e_sem_borda.R')."
      )
    )
  }

  arquivo_script <- normalizePath(
    arquivo_script,
    winslash = "/",
    mustWork = TRUE
  )

  message("\nIniciando a segunda execucao: versao SEM pontos de borda.")

  # Garantir que a variavel de ambiente seja restaurada mesmo se
  # a segunda execucao produzir algum erro.
  valor_anterior_modo <- Sys.getenv("MODO_SEM_BORDA", unset = NA_character_)
  Sys.setenv(MODO_SEM_BORDA = "1")

  tryCatch(
    source(arquivo_script, local = .GlobalEnv, encoding = "UTF-8"),
    finally = {
      if (is.na(valor_anterior_modo)) {
        Sys.unsetenv("MODO_SEM_BORDA")
      } else {
        Sys.setenv(MODO_SEM_BORDA = valor_anterior_modo)
      }
    }
  )

  cat("\n============================================================\n")
  cat("AS DUAS VERSOES FORAM PROCESSADAS.\n")
  cat("Com todos os pontos: bases_por_nivel_legenda/ e bases_com_pesos_ajustados/\n")
  cat("Sem borda: bases_por_nivel_legenda_sem_borda/ e bases_com_pesos_ajustados_sem_borda/\n")
  cat("============================================================\n")
}
