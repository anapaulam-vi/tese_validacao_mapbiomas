set -e
for s in calculadora3.py calculadora4.py calculadora5.py calculadora6.py; do echo "### $s"; python $s 2>&1 | grep -v Warning | tail -6; done
echo "### calculadora6 borda"; BORDA=1 python calculadora6.py 2>&1 | tail -3
for s in calculadora7.py calculadora8_por_classe.py funil_e_niveis.py concord_origem.py fig_sankey_votos.py; do echo "### $s"; python $s 2>&1 | grep -v Warning | tail -8; done
echo FIM
