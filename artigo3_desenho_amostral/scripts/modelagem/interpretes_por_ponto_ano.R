library(data.table); setDTthreads(1)
a <- as.integer(commandArgs(TRUE)[1]); out <- commandArgs(TRUE)[2]
B <- "./modelagem/"
r <- rbindlist(lapply(c(harmonizado = "bases_com_pesos_ajustados_c11_v4", colecoes = "bases_com_pesos_ajustados_c11_colecoes_v4"), function(p) {
  d <- fread(sprintf("%s%s/dados_l1_pesos_%d.csv", B, p, a), select = c("TARGETID", "interprete"), encoding = "UTF-8")
  aut <- grepl("^CLASSIFICA", d$interprete)
  h <- d[!aut, .(nh = uniqueN(interprete)), by = TARGETID]
  data.table(ano = a, aut = mean(aut), pontos_sem_humano = uniqueN(d$TARGETID) - nrow(h), nh_med = mean(h$nh),
             p1 = mean(h$nh == 1), p2 = mean(h$nh == 2), p3 = mean(h$nh >= 3), n_interp = uniqueN(d$interprete[!aut]))
}), idcol = "fonte")
fwrite(r, out)
