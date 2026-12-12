#!/bin/bash
# Uso: cadeia_c11_v4.sh v4 | v4_sem_borda  -> modelos anuais (2024 primeiro) e, com o modelo 2024 pronto, incerteza V8 2024
v=$1
S="./scripts/modelagem"
A="./modelagem/modelos_binomiais/anuais_1985_2024"
RS="${RS:-Rscript}"  # caminho do Rscript, se não estiver no PATH
N="$A/M1_GLMM_L1_normalizacao_anual_c11_$v"; I="$A/M1_GLMM_L1_incerteza_V8_completo_c11_$v"
mkdir -p "$N" "$I"; cd "$S"
echo "[$v] modelos anuais inicio $(date)"
"$RS" normalizacao_anual_c11_$v.R > "$N/log_normalizacao_anual_c11_$v.txt" 2>&1 &
NP=$!
while [ ! -f "$N/ano_2024/M1_2024_modelo_glmmTMB.rds" ]; do
  if ! kill -0 $NP 2>/dev/null; then echo "[$v] normalizacao terminou sem modelo 2024"; tail -15 "$N/log_normalizacao_anual_c11_$v.txt"; exit 1; fi
  sleep 60
done
sleep 30
echo "[$v] modelo 2024 ok; V8 inicio $(date)"
"$RS" V8_completo_2024_c11_$v.R > "$I/log_V8_completo_2024_c11_$v.txt" 2>&1
echo "[$v] V8 fim codigo $? $(date)"; tail -4 "$I/log_V8_completo_2024_c11_$v.txt"
wait $NP; echo "[$v] modelos anuais fim codigo $? $(date)"; tail -3 "$N/log_normalizacao_anual_c11_$v.txt"
