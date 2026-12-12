# Selecao de pontos para revisao — Nivel 2, tabelas das colecoes com de-para (v4, todos os pontos).
# Acuracia acumulada do ponto = media, entre anos, da media do acerto entre interpretes no ano.
# Incerteza do ponto = metodo delta com multiplicador Exp(1) por interprete, comum a todos os anos
#   (mesma logica do M3): g_ij = (1/T_i) sum_t (Y_ijt - ybar_it)/m_it ; EP_i = sqrt(sum_j g_ij^2).
# Quadrantes: acuracia <= P25 e EP >= P75 -> revisar serie completa. Claude, 09/12/2026.
library(data.table)
M <- "./modelagem"
O <- file.path(M, "selecao_pontos_revisao_L2_colecoes")
B <- file.path(M, "bases_com_pesos_ajustados_c11_colecoes_v4"); BS <- file.path(M, "bases_com_pesos_ajustados_c11_colecoes_v4_sem_borda")
X <- rbindlist(lapply(1985:2024, function(a) {
  d <- fread(file=file.path(B, sprintf("dados_l2_pesos_%d.csv", a)), select=c("ano","TARGETID","interprete","acerto","nome_classe","nome_classe_mapa","bioma"), encoding="UTF-8")
  s <- unique(fread(file=file.path(BS, sprintf("dados_l2_pesos_%d.csv", a)), select="TARGETID")$TARGETID)
  d[, borda := !(TARGETID %in% s)]; d }))
cat("linhas", nrow(X), "pontos", uniqueN(X$TARGETID), "\n")
# ponto-ano
X[, `:=`(m = .N, ybar = mean(acerto)), by=.(TARGETID, ano)]
moda <- function(v) names(sort(table(v), decreasing=TRUE))[1]
PA <- X[, .(m=first(m), ybar=first(ybar), ep_ano=sqrt(sum(((acerto-ybar)/m)^2)),  # (por linha; corrigido abaixo p/ interprete repetido)
            classe_mapa=first(nome_classe_mapa), classe_ref=moda(nome_classe), borda=first(borda), bioma=first(bioma)), by=.(TARGETID, ano)]
# EP ponto-ano correto agregando linhas do mesmo interprete
gj_ano <- X[, .(g=sum((acerto-ybar)/m)), by=.(TARGETID, ano, interprete)]
PA[gj_ano[, .(ep_ano=sqrt(sum(g^2))), by=.(TARGETID, ano)], ep_ano := i.ep_ano, on=.(TARGETID, ano)]
PA[, discorda := ybar > 0 & ybar < 1]
# acumulado
X[, T := uniqueN(ano), by=TARGETID]
G <- X[, .(g=sum((acerto-ybar)/m)/first(T)), by=.(TARGETID, interprete)]
EP <- G[, .(ep=sqrt(sum(g^2)), n_interpretes=.N), by=TARGETID]
P <- PA[, .(n_anos=.N, n_aval=sum(m), acc=mean(ybar), n_anos_erro=sum(ybar < 0.5), n_anos_discord=sum(discorda), anos_borda=sum(borda),
            classe_mapa_pred=moda(classe_mapa), classe_ref_pred=moda(classe_ref), n_classes_mapa=uniqueN(classe_mapa), bioma=moda(bioma)), by=TARGETID]
P <- merge(P, EP, by="TARGETID")
# coordenadas
C <- unique(rbindlist(lapply(c(1985, 2000, 2019, 2022, 2024), function(a) fread(file=file.path(M, "dados_originais/colecoes_c11", sprintf("tabela_%d.csv", a)), select=c("TARGETID","lat","lon")))), by="TARGETID")
P <- merge(P, C, by="TARGETID", all.x=TRUE); cat("sem coordenada:", P[is.na(lat), .N], "\n")
P[, `:=`(ic95_inf=pmax(0, acc-1.96*ep), ic95_sup=pmin(1, acc+1.96*ep))]
q_acc <- quantile(P$acc, 0.25, type=7); q_ep <- quantile(P$ep, 0.75, type=7)
cat("P25 acuracia =", round(q_acc,4), " P75 EP =", round(q_ep,4), "\n")
P[, baixa := acc <= q_acc]; P[, alta := ep >= q_ep & ep > 0]
P[, quadrante := fcase(baixa & alta, "1 revisar serie completa", baixa & !alta, "2 acerto baixo, interpretes concordam (provavel erro do mapa)",
                       !baixa & alta, "3 acerto alto, interpretes discordam", default="4 consistente")]
P[, escore := (1-acc)*ep]; setorder(P, quadrante, -escore); P[, rank_revisao := fifelse(quadrante %like% "^1", seq_len(.N), NA_integer_)]
fwrite(P[, .(TARGETID, lat, lon, bioma, quadrante, rank_revisao, acc=round(acc,4), ep=round(ep,4), ic95_inf=round(ic95_inf,4), ic95_sup=round(ic95_sup,4), escore=signif(escore,4),
             n_anos, n_aval, n_interpretes, n_anos_erro, n_anos_discord, anos_borda, classe_mapa_pred, classe_ref_pred, n_classes_mapa)], file.path(O, "pontos_acuracia_acumulada.csv"))
fwrite(P[quadrante %like% "^1"][order(rank_revisao), .(rank_revisao, TARGETID, lat, lon, bioma, acc=round(acc,4), ep=round(ep,4), n_anos_erro, n_anos_discord, classe_mapa_pred, classe_ref_pred, anos_borda)], file.path(O, "lista_pontos_revisar.csv"))
PA <- merge(PA, P[, .(TARGETID, quadrante)], by="TARGETID")
fwrite(PA[order(TARGETID, ano), .(TARGETID, ano, m, ybar=round(ybar,4), ep_ano=round(ep_ano,4), discorda, classe_mapa, classe_ref, borda, bioma, quadrante)], file.path(O, "pontos_por_ano.csv"))
# resumos
rc <- P[, .(n_pontos=.N, acc_media=round(mean(acc),4), ep_medio=round(mean(ep),4), n_revisar=sum(quadrante %like% "^1"), n_erro_mapa=sum(quadrante %like% "^2"), n_discord=sum(quadrante %like% "^3")), by=.(classe_mapa_pred)][, pct_revisar := round(100*n_revisar/n_pontos,1)][order(-pct_revisar)]
fwrite(rc, file.path(O, "resumo_por_classe.csv"))
ra <- PA[, .(n_pontos=.N, acc_media=round(mean(ybar),4), pct_discord=round(100*mean(discorda),2), pct_erro=round(100*mean(ybar<0.5),2), ep_medio=round(mean(ep_ano),4),
             n_revisar_presentes=sum(quadrante %like% "^1")), by=ano][order(ano)]
fwrite(ra, file.path(O, "resumo_por_ano.csv"))
rca <- PA[, .(n=.N, acc_media=round(mean(ybar),4), pct_discord=round(100*mean(discorda),2)), by=.(classe_mapa, ano)][order(classe_mapa, ano)]
fwrite(rca, file.path(O, "resumo_classe_ano.csv"))
fwrite(data.table(item=c("P25_acuracia","P75_ep","n_pontos","n_revisar"), valor=c(q_acc, q_ep, nrow(P), P[quadrante %like% "^1", .N])), file.path(O, "limiares.csv"))
print(P[, .N, by=quadrante][order(quadrante)]); print(summary(P[, .(acc, ep, n_anos, n_interpretes)])); print(rc); print(ra[ano %in% c(1985,2000,2018,2019,2021,2023,2024)])
