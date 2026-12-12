# rev303: cadeia completa com as duas regras do Pantanal do script oficial
for s in calculadora.py calculadora3.py calculadora4.py calculadora5.py calculadora6.py; do echo "### $s"; python $s 2>&1 | grep -v Warning | tail -4; done
echo "### calculadora6 borda"; BORDA=1 python calculadora6.py 2>&1 | tail -2
for s in calculadora7.py calculadora7_direto.py calculadora8_por_classe.py calculadora8b_por_classe_nc.py calculadora9_painel.py calculadora10_area.py; do echo "### $s"; python $s 2>&1 | grep -v Warning | tail -6; done
echo "### borda 9/10"; BORDA=1 python calculadora9_painel.py 2>&1 | tail -2; BORDA=1 python calculadora10_area.py 2>&1 | tail -2
echo FIM
