# -*- coding: utf-8 -*-
"""Calculadora, parte 5: melhoria (2) do desenho amostral — pós-estratificação pelas classes do mapa de cada coleção.
Pós-estratos g = supercarta x classe de Nível 2 do mapa (no ano). Totais N_g = pixels de 900 m2 de cada classe do mapa na
supercarta (artigo3_gee/01_pixels_classe_mapa.py). Peso de desenho d = N_h / n_h no estrato original supercarta x declividade,
com n_h contado nos 85.152 pontos (treinamento incluído); exclusões (treinamento, borda, rótulos excluídos, classes raras) só
no cálculo da acurácia.
  E0   procedimento atual (peso do desenho x votos, ajustado ao total do estrato original);
  E1   E0 sem votos;
  P0   pós-estratificado pela classe do mapa, com votos: w = v d N_g / soma(v d) no pós-estrato;
  P1   idem sem votos;
  P0c/P1c  idem, mas a área de pós-estratos sem ponto válido recebe a estimativa da supercarta (colapso), em vez de sair.
Saídas: resultados/calculadora_posestrato_mapa.csv (coleção x ano), _resumo.csv (média por coleção), _biomas_c11.csv."""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
src = open('calculadora3.py', encoding='utf-8').read()
exec(src.split('def calc(col):')[0])   # pts (sem treinamento), ROT, N2, N1, RARAS, regras, NH0
O = './dados_originais/gee/'
BN = {1: 'Amazônia', 2: 'Caatinga', 3: 'Cerrado', 4: 'Mata Atlântica', 5: 'Pampa', 6: 'Pantanal'}

todos = pd.read_csv(T + 'dados_originais/mapbiomas_85k_col5_points_w_edge_and_edited_v3.csv', low_memory=False,
                    usecols=['TARGETID', 'CARTA_2', 'DECLIVIDAD'])
todos['h0'] = list(zip(todos.CARTA_2, todos.DECLIVIDAD.str[1].astype(int)))
nh = todos.h0.value_counts()
pts['d'] = [NH0[h] / nh[h] for h in pts.h0]
print('pontos do desenho:', len(todos), '| fora do treinamento:', len(pts))


def calc(col, biomas=False):
    m = pd.read_csv(T + 'resultados/mapa_pontos/mapa_pontos_%s.csv' % col)
    px = pd.read_csv(O + 'pixels_classe_mapa_%s.csv' % col)
    px['m2'] = px.classe.map(N2)
    out, bio = [], []
    for c in [c for c in m.columns if c.startswith('classification_')]:
        y = int(c[-4:])
        if y not in ROT:
            continue
        d = pts.merge(ROT[y], on='TARGETID').merge(m[['TARGETID', c]].rename(columns={c: 'cls'}), on='TARGETID')
        d['m2'] = d.cls.map(N2)
        d = d[~d.m2.isin(RARAS | {27}) & ~d.r2.isin(RARAS) & d.m2.notna() & d.r2.notna()].copy()
        d['r2'] = regras(d)
        d['m1'] = d.m2.map(N1); d['r1'] = d.r2.map(N1)
        d['a1'] = (d.m1 == d.r1).astype(float); d['a2'] = (d.m2 == d.r2).astype(float)
        Ng = px[(px.ano == y) & px.m2.notna() & ~px.m2.isin(RARAS | {27})].groupby(['codigo', 'm2']).pixels_900m2.sum()
        r = dict(colecao=col, ano=y, pontos=len(d))
        for nome, vc in (('0', 'v'), ('1', None)):
            v = d.v if vc else 1.0
            d['_u'] = v * d.d
            # E: procedimento atual (estrato original, ajustado ao total)
            wE = d._u * np.array([NH0[h] for h in d.h0]) / d.groupby('h0')._u.transform('sum')
            # P: pós-estrato supercarta x classe do mapa
            mi = pd.MultiIndex.from_arrays([d.CARTA_2, d.m2])
            sg = d._u.groupby([d.CARTA_2, d.m2]).transform('sum')
            ng = Ng.reindex(mi).fillna(0.0).values
            wP = d._u * ng / sg
            cel = set(zip(d.CARTA_2, d.m2))
            dentro = np.array([g in cel for g in Ng.index])
            cob = Ng[dentro].sum() / Ng.sum()
            for niv in ('1', '2'):
                a = d['a' + niv]
                r['E%s_l%s' % (nome, niv)] = float((wE * a).sum() / wE.sum())
                r['P%s_l%s' % (nome, niv)] = float((wP * a).sum() / wP.sum())
                # colapso: pós-estratos vazios recebem a razão da supercarta
                pg = (d._u * a).groupby([d.CARTA_2, d.m2]).sum() / d._u.groupby([d.CARTA_2, d.m2]).sum()
                ps = (d._u * a).groupby(d.CARTA_2).sum() / d._u.groupby(d.CARTA_2).sum()
                est = pg.reindex(Ng.index).values
                fb = ps.reindex(Ng.index.get_level_values(0)).values
                est = np.where(np.isnan(est), fb, est)
                ok = ~np.isnan(est)
                r['P%sc_l%s' % (nome, niv)] = float((Ng.values[ok] * est[ok]).sum() / Ng.values[ok].sum())
            r['cobertura_area'] = float(cob)
            if biomas and nome == '0':
                for b, nb in BN.items():
                    k = (d.BioNB == b)
                    bio.append(dict(ano=y, bioma=nb, E0_l1=float((wE * d.a1)[k].sum() / wE[k].sum()),
                                    P0_l1=float((wP * d.a1)[k].sum() / wP[k].sum()),
                                    E0_l2=float((wE * d.a2)[k].sum() / wE[k].sum()),
                                    P0_l2=float((wP * d.a2)[k].sum() / wP[k].sum())))
        r['celulas_pontos'] = len(cel); r['celulas_area'] = int(len(Ng))
        out.append(r)
    return out, bio


COLS = ['c31', 'c4', 'c41', 'c5', 'c6', 'c7', 'c71', 'c8', 'c9', 'c10', 'c101', 'c11']
res, BIO = [], []
for col in COLS:
    o, b = calc(col, biomas=(col == 'c11'))
    res += o; BIO += b
    print(col, flush=True)
R = pd.DataFrame(res)
R.to_csv(T + 'resultados/calculadora_posestrato_mapa.csv', index=False, encoding='utf-8-sig')
V = [c for c in R.columns if c[0] in 'EP' and '_l' in c]
G = R.groupby('colecao', sort=False)[V + ['cobertura_area']].mean().reindex(COLS) * 100
G = G.round(2)
for niv in ('1', '2'):
    for p in ('P0', 'P0c'):
        G['d%s_l%s' % (p, niv)] = (G['%s_l%s' % (p, niv)] - G['E0_l%s' % niv]).round(2)
    G['dP1_l%s' % niv] = (G['P1_l%s' % niv] - G['E1_l%s' % niv]).round(2)
G.to_csv(T + 'resultados/calculadora_posestrato_mapa_resumo.csv', encoding='utf-8-sig')
print(G[['E0_l1', 'P0_l1', 'P0c_l1', 'dP0_l1', 'dP0c_l1', 'dP1_l1', 'E0_l2', 'P0_l2', 'dP0_l2', 'dP0c_l2', 'dP1_l2', 'cobertura_area']].to_string())
Bd = pd.DataFrame(BIO)
Bd.to_csv(T + 'resultados/calculadora_posestrato_mapa_biomas_c11.csv', index=False, encoding='utf-8-sig')
Bm = (100 * Bd.groupby('bioma')[['E0_l1', 'P0_l1', 'E0_l2', 'P0_l2']].mean()).round(2)
Bm['d_l1'] = Bm.P0_l1 - Bm.E0_l1; Bm['d_l2'] = Bm.P0_l2 - Bm.E0_l2
print(Bm.round(2).to_string())
