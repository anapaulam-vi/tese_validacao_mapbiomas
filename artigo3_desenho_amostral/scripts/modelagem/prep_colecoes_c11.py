# -*- coding: utf-8 -*-
"""Entrada do script de preparação (Baumann) com TODAS as inspeções humanas das coleções (col1, col3, col5).
Claude, 02/12/2026, a pedido da autora (testar a metodologia final com as tabelas por coleção em vez da harmonizada).
Base: texto3/modelagem/dados_originais/harmonizado_c11/tabela_ANO.csv (classe do mapa C11, CARTA_2, AMOSTRAS, borda final,
bioma), com os slots de intérprete substituídos pelos 9 slots das tabelas completas por coleção
(tabelas_completas_hamonizadas_tvi/por_colecao/tabela_ANO.csv, com nomes de intérpretes, não incluídas) (col1 -> 1-3, col3 -> 4-6, col5 -> 7-9; sem CLASSIFICAÇÃO AUTOMÁTICA; nomes de intérpretes
unificados). Saída: texto3/modelagem/dados_originais/colecoes_c11/tabela_ANO.csv
Uso: python prep_colecoes_c11.py 1985 2000 2018 2022 2024
"""
import os, sys
import pandas as pd
sys.stdout.reconfigure(encoding='utf-8')
HAR = r'./modelagem\dados_originais\harmonizado_c11'
COL = r'./dados_externos/por_colecao'
SAI = r'./modelagem\dados_originais\colecoes_c11'
os.makedirs(SAI, exist_ok=True)
# De-para das classes antigas (col1) definido pela autora em 02/12/2026; aplicado antes do mapear_classe do Baumann.
# OUTRA ÁREA NÃO VEGETADA (25) e NÃO OBSERVADO (27) estão em IGNORED_CLASSES do script de preparação -> descartadas lá.
# [Claude] ÁREAS ÚMIDAS NATURAIS NÃO FLORESTAIS (plural, ~8/ano) tratada como a forma singular.
DE_PARA = {
    'PASTAGEM NATURAL': 'FORMAÇÃO CAMPESTRE',
    'PASTAGEM NATIVA': 'FORMAÇÃO CAMPESTRE',
    'ÁREA ÚMIDA NATURAL NÃO FLORESTAL': 'CAMPO ALAGADO E ÁREA PANTANOSA',
    'ÁREAS ÚMIDAS NATURAIS NÃO FLORESTAIS': 'CAMPO ALAGADO E ÁREA PANTANOSA',
    'REGENERAÇÃO': 'OUTRA ÁREA NÃO VEGETADA',
    'ERRO': 'NÃO OBSERVADO',
}
SUF = {1: 'c1', 2: 'c1', 3: 'c1', 4: 'c3', 5: 'c3', 6: 'c3', 7: 'c5', 8: 'c5', 9: 'c5'}
for ano in [int(a) for a in sys.argv[1:]]:
    h = pd.read_csv(os.path.join(HAR, f'tabela_{ano}.csv'), dtype=str, keep_default_na=False, encoding='utf-8-sig')
    slot = [c for c in h.columns if c.split('_')[0] in ('user', 'time') and c.split('_')[-1] in '123'] + \
           [f'{p}_{ano}_{k}' for p in ('class', 'border') for k in '123']
    h = h.drop(columns=[c for c in slot if c in h.columns])
    c = pd.read_csv(os.path.join(COL, f'tabela_{ano}.csv'), dtype=str, keep_default_na=False, encoding='utf-8-sig')
    ren = {}
    for k, s in SUF.items():
        ren[f'user_{k}_{s}'] = f'user_{k}'
        ren[f'class_{ano}_{k}_{s}'] = f'class_{ano}_{k}'
        ren[f'border_{ano}_{k}_{s}'] = f'border_{ano}_{k}'
    c = c[['TARGETID'] + list(ren)].rename(columns=ren)
    n = len(h)
    t = h.merge(c, on='TARGETID', how='left', validate='1:1')
    assert len(t) == n
    for k in range(1, 10):
        t[f'class_{ano}_{k}'] = t[f'class_{ano}_{k}'].map(lambda x: DE_PARA.get(str(x).strip(), x))
    for k in range(1, 10):  # slot só vale com intérprete e classe
        sem = (t[f'user_{k}'].fillna('') == '') | (t[f'class_{ano}_{k}'].fillna('') == '')
        t.loc[sem, [f'user_{k}', f'class_{ano}_{k}', f'border_{ano}_{k}']] = ''
    t.to_csv(os.path.join(SAI, f'tabela_{ano}.csv'), index=False, encoding='utf-8')
    insp = sum((t[f'user_{k}'] != '').sum() for k in range(1, 10))
    harm = sum((h.get(f'user_{k}', pd.Series(dtype=str)) != '').sum() for k in range(1, 4))
    print(ano, 'pontos', n, '| inspeções coleções:', insp, {s: int(sum((t[f'user_{k}'] != '').sum() for k in SUF if SUF[k] == s)) for s in ('c1', 'c3', 'c5')})
