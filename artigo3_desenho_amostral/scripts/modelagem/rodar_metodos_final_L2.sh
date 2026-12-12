#!/bin/bash
# [NIVEL 2] Roda os scripts finais (algoritmos/metodos_incerteza_final_original, sem alteracao) para um caso.
# Uso: rodar_metodos_final.sh <fonte: harmonizado|colecoes> <versao: v4|v4_sem_borda> <ano>
# Claude, 02/12/2026; copia para L2 em 04/12/2026.
set -e
F=$1; V=$2; A=$3
M="./modelagem"
RS="${RS:-Rscript}"  # caminho do Rscript, se não estiver no PATH
if [ "$F" = harmonizado ]; then BASE="$M/bases_com_pesos_ajustados_c11_$V"; else BASE="$M/bases_com_pesos_ajustados_c11_colecoes_$V"; fi
D="$M/metodos_incerteza_final_L2/${F}_${V}/$A"
mkdir -p "$D"; cp "$M/algoritmos/metodos_incerteza_final_original/"*.R "$D/"
cd "$D"
export ARQUIVO="$BASE/dados_l2_pesos_$A.csv"
for s in 01_bootstrap_shapley 02_bootstrap_cruzado 03_taylor_delta 04_comparar; do
  "$RS" $s.R > log_$s.txt 2>&1 || { echo "FALHA $F $V $A $s"; tail -5 log_$s.txt; exit 1; }
done
echo "OK $F $V $A"
