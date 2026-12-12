# rev298 (11/12/2026): probabilidades de acerto previstas pelo GLMM do Artigo 2 para a nova figura (comentário da autora):
# (a) cenário | bioma e (b) cenário | classe (modelo principal, letras de Tukey), (c) intérprete | classe (intérprete fixo + intérprete:classe).
suppressMessages({library(lme4); library(emmeans); library(multcomp)})
B <- "./glmm/"
O <- "./figuras/rev298/"; dir.create(O, showWarnings=FALSE)
d <- read.csv(paste0(B,"tabelas/00_base_longa_analise_principal.csv"), encoding="UTF-8")
d$fonte <- factor(d$fonte, levels=c("Landsat","Sentinel","GE","GE_Info"))
d$bioma <- relevel(factor(d$bioma), "Amazônia"); d$true_class <- relevel(factor(d$true_class), "Tree cover")
d$interprete_uid <- factor(d$interprete_uid, levels=c("I1","I2","I3","I4","I5"))
levels(d$interprete_uid) <- c("I1","I2","I3","I4","I5"); d$fid <- factor(d$fid)
m <- readRDS(paste0(B,"modelos/modelo_principal.rds"))
emm_options(rg.limit=500000)
sai <- function(e, nome) { s <- as.data.frame(summary(e)); l <- as.data.frame(cld(e, adjust="tukey", Letters=letters, decreasing=TRUE))
  s <- merge(s, l[, c(names(l)[1:2], ".group")]); write.csv(s, paste0(O, nome), row.names=FALSE, fileEncoding="UTF-8"); print(s, digits=3) }
# pesos iguais (padrão do emmeans), como em glmm_extra.R, de onde vêm os valores do texto
sai(emmeans(m, ~ fonte | bioma, type="response"), "emm_cenario_bioma.csv")
sai(emmeans(m, ~ fonte | true_class, type="response"), "emm_cenario_classe.csv")
ctl <- glmerControl(optimizer="bobyqa", optCtrl=list(maxfun=2e5))
mFc <- glmer(acerto ~ fonte*bioma + bioma*true_class + fonte*true_class + interprete_uid + interprete_uid:true_class + (1|fid),
             data=d, family=binomial, control=ctl)
B4 <- list(bioma=c("Amazônia","Caatinga","Cerrado","Mata Atlântica"))   # como em glmm_interpretes.R (biomas com todas as classes)
sai(emmeans(m, ~ fonte | true_class, type="response", at=B4), "emm_cenario_classe_4biomas.csv")
sai(emmeans(mFc, ~ interprete_uid | true_class, type="response", at=B4), "emm_interprete_classe.csv")
