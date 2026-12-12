# -*- coding: utf-8 -*-
"""rev300 (11/12/2026), TESTE (não altera saídas): reprodução E0 da Coleção 11 por bioma com as regras da Tabela 4.2 (como hoje)
e com as regras do script oficial que faltavam (c110_final_col11_com_regras.R, config_class): Pantanal mapa 11/12 x ref 33 -> mapa;
mapa savana alagada (7) x ref 11/4/33 -> mapa; Caatinga mapa 77 x ref 12/4 -> mapa. Compara com a estimativa oficial por bioma."""
import sys; sys.stdout.reconfigure(encoding='utf-8')
src = open('calculadora3.py', encoding='utf-8').read().split('COLS = [')[0]
exec(src)
regras_tab = regras
def regras_of(df):
    r = regras_tab(df); m, b, c = df.m2, df.BioNB, df.cls
    r[(b == 6) & m.isin([11, 12]) & (df.r2 == 33)] = m
    r[(b == 6) & (c == 7) & df.r2.isin([11, 4, 33])] = m
    r[(b == 2) & (c == 77) & df.r2.isin([12, 4])] = m
    return r
NB = {1: 'Amazônia', 2: 'Caatinga', 3: 'Cerrado', 4: 'Mata Atlântica', 5: 'Pampa', 6: 'Pantanal'}
m = pd.read_csv(T + 'resultados/mapa_pontos/mapa_pontos_c11.csv')
out = []
for c in [c for c in m.columns if c.startswith('classification_')]:
    y = int(c[-4:])
    if y not in ROT: continue
    d0 = pts.merge(ROT[y], on='TARGETID').merge(m[['TARGETID', c]].rename(columns={c: 'cls'}), on='TARGETID')
    d0['m2'] = d0.cls.map(N2)
    d0 = d0[~d0.m2.isin(RARAS | {27}) & ~d0.r2.isin(RARAS) & d0.m2.notna() & d0.r2.notna()].copy()
    for nome, f in (('tabela', regras_tab), ('oficial', regras_of)):
        d = d0.copy(); d['r2'] = f(d); d['m1'] = d.m2.map(N1); d['r1'] = d.r2.map(N1)
        d['w'] = d.v * np.array([NH0[h] for h in d.h0]) / d.groupby('h0').v.transform('sum')
        for bi, g in [(0, d)] + [(k, d[d.BioNB == k]) for k in NB]:
            out.append(dict(ano=y, regras=nome, bioma=NB.get(bi, 'Brasil'), l1=(g.w * (g.m1 == g.r1)).sum() / g.w.sum(),
                            l2=(g.w * (g.m2 == g.r2)).sum() / g.w.sum(), n_mudou=int((d.r2 != d0.r2).sum()) if bi == 0 else None))
R = pd.DataFrame(out)
o = pd.read_csv(T + 'dados_originais/acuracia_oficial_c11/acc_c11_85k_col5_v3_info.csv', low_memory=False, dtype={'year': str})
o = o[(o.id_class_ref == 'Total') & (o.year != 'Total')]
o = o.groupby(['territory', 'level']).GlobalAccuracy.mean().unstack()
S = R.groupby(['bioma', 'regras'])[['l1', 'l2']].mean().unstack() * 100
S[('of', 'l1')] = [o.loc[b, 'l1'] * 100 if b in o.index else np.nan for b in S.index]
S[('of', 'l2')] = [o.loc[b, 'l2'] * 100 if b in o.index else np.nan for b in S.index]
print(S.round(2).to_string()); print(o.index.tolist())
R.to_csv(T + 'resultados/teste_regras_oficiais_c11.csv', index=False, encoding='utf-8-sig')
