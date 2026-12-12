#!/usr/bin/env bash
# Extrai e calcula a Alternação para várias coleções, em sequência.
# Uso: bash rodar_colecoes.sh c101 c31 c4 ...   (log em log_colecoes.txt na pasta local do usuário)
# Cada coleção: 01_extrair_pontos.py (retoma lotes já baixados) + 02_calcular.py.
# A c9 nesta rodada vai até 2023 (pontos_c9_2023), sem sobrescrever a c9 do artigo (1985–2022).
cd "$(dirname "$0")"
PY="${PY:-python}"
LOG="${LOG:-$HOME/log_colecoes_alternation.txt}"
export PYTHONIOENCODING=utf-8
for col in "$@"; do
  extra=(); rot="$col"
  if [ "$col" = "c9" ]; then extra=(--ano-final 2023); rot="c9_2023"; fi
  echo "=== $col ($(date '+%d/%m %H:%M'))" | tee -a "$LOG"
  if "$PY" -W ignore -u 01_extrair_pontos.py --colecao "$col" "${extra[@]}" >>"$LOG" 2>&1 \
     && "$PY" 02_calcular.py --colecao "$rot" >>"$LOG" 2>&1; then
    echo "ok $rot" | tee -a "$LOG"
  else
    echo "FALHOU $rot (ver $LOG)" | tee -a "$LOG"
  fi
done
