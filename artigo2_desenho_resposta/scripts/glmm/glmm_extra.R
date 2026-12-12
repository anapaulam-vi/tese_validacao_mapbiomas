suppressMessages({library(lme4); library(emmeans)})
d <- "./glmm/modelos/"
m <- readRDS(paste0(d,"modelo_principal.rds")); m0 <- readRDS(paste0(d,"modelo_sem_interprete.rds"))
# R2 Nakagawa (logit, distribuicao latente)
vf <- var(as.vector(model.matrix(m)[, names(fixef(m))] %*% fixef(m)))
vc <- as.data.frame(VarCorr(m)); vp <- vc$vcov[vc$grp=="fid"]; vi <- vc$vcov[vc$grp=="interprete_uid"]; ve <- pi^2/3
tot <- vf+vp+vi+ve
cat(sprintf("Var fixos=%.3f ponto=%.3f interprete=%.3f residual=%.3f\n",vf,vp,vi,ve))
cat(sprintf("R2 marginal=%.3f  R2 condicional=%.3f\n", vf/tot, (vf+vp+vi)/tot))
cat(sprintf("Proporcao: fixos=%.1f%% ponto=%.1f%% interprete=%.1f%% residual=%.1f%%\n",100*vf/tot,100*vp/tot,100*vi/tot,100*ve/tot))
cat(sprintf("Entre efeitos aleatorios: ponto=%.1f%% interprete=%.1f%%\n",100*vp/(vp+vi),100*vi/(vp+vi)))
print(anova(m0,m))
mf <- model.frame(m); X <- model.matrix(~ fonte * bioma + bioma * true_class + fonte * true_class, mf); cat("colunas removidas:", setdiff(colnames(X), names(fixef(m))), "
")
print(ranef(m)$interprete_uid)
emm_options(rg.limit=200000)
e1 <- emmeans(m, ~ fonte, type="response"); print(summary(e1)); print(pairs(e1, adjust="tukey"))
e2 <- emmeans(m, ~ fonte | bioma, type="response"); print(summary(e2))
print(pairs(e2, adjust="tukey"), digits=3)
e3 <- emmeans(m, ~ fonte | true_class, type="response"); print(summary(e3))
print(pairs(e3, adjust="tukey"), digits=3)
