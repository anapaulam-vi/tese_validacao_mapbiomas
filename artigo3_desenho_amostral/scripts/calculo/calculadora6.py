# -*- coding: utf-8 -*-
"""Calculadora, parte 6: NOVO CÁLCULO da acurácia (todas as melhorias juntas; caminho B — peso = área, sem votos; a incerteza
dos intérpretes entra depois, pelo bootstrap do modelo misto). Coleções 3.1 a 11, Brasil e biomas, Níveis 1 e 2.
  1. pontos: 85.152 do desenho; acurácia sem treinamento, borda, rótulos excluídos e classes raras (como hoje);
  2. rótulos mais recentes compatibilizados com a legenda da coleção (Tabela 4.2: restinga herbácea antes da C7 -> 13, excluída;
     vegetação urbana -> 24); Nível 1 pela maioria dos votos agregados no Nível 1 (na falta de maioria, agregação do Nível 2);
  3. regras de harmonização explícitas (mesmas do procedimento atual); variante sem regras reportada ao lado;
  4. peso do desenho reajustado ao limite atual e à declividade NASADEM (resultados/pesos_pos_estratificados_nasadem.csv,
     coluna w; calculado nos 85.152 pontos);
  5. pós-estratificação por supercarta x classe N2 do mapa da coleção no ano: w = w4 * N_g / soma(w4) nos pontos válidos do
     pós-estrato; área de pós-estratos sem ponto válido fica fora (sensibilidade ≤ 0,01 pt, calculadora5);
  6. sem multiplicação pelos votos;
  N1 (esclarecido pela autora, 29/11/2026): a classe de referência do Nível 1 é a agregação da classe final do Nível 2; o que
     muda entre os níveis é a concordância (votos recalculados em cada nível), usada na incerteza dos intérpretes (calculadora7);
     versão com a classe do N1 pela maioria guardada em calculadora6_v2_maioriaN1.py;
  BORDA=1 (variável de ambiente): inclui os pontos de borda (sensibilidade); saídas com sufixo _borda;
  8. erro-padrão do conjunto dos anos com o ponto como conglomerado (estratos NASADEM), linearização do estimador de razão.
Comparação: ATUAL = procedimento atual reproduzido (E0: estrato original, peso x votos, regras, Nível 1 por agregação).
Saídas: resultados/novo_calculo_anos.csv, novo_calculo_biomas.csv, novo_calculo_resumo.csv, novo_calculo_ic.csv."""
import sys
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
src = open('calculadora3.py', encoding='utf-8').read()
pre = src.split('def calc(col):')[0].replace(
    "    ROT[y] = h[['TARGETID', 'r2', 'v', 'v1n', 'maj1']].dropna(subset=['TARGETID', 'r2', 'v'])",
    "    ROT[y] = h[['TARGETID', 'ref', 'r2', 'v', 'v1n', 'maj1']].dropna(subset=['TARGETID', 'r2', 'v'])")
import os
BORDA = os.environ.get('BORDA') == '1'
SUF = '_borda' if BORDA else ''
if BORDA:
    pre = pre.replace("    h = h[(h.borda == 0) & ~h.ref.isin(EXCL)]", "    h = h[~h.ref.isin(EXCL)]")
exec(pre)
O = './dados_originais/gee/'
BN = {1: 'Amazônia', 2: 'Caatinga', 3: 'Cerrado', 4: 'Mata Atlântica', 5: 'Pampa', 6: 'Pantanal'}
ANTES_C7 = {'c31', 'c4', 'c41', 'c5', 'c6'}
W4 = pd.read_csv(T + 'resultados/pesos_pos_estratificados_nasadem.csv', encoding='utf-8-sig', usecols=['TARGETID', 'k1', 'w'])
pts = pts.merge(W4, on='TARGETID', how='left')
assert pts.w.notna().all()
pts['h1'] = list(zip(pts.CARTA_2, pts.k1))


def razao(w, a, k=None):
    if k is not None:
        w, a = w[k], a[k]
    return float((w * a).sum() / w.sum())


def calc(col):
    m = pd.read_csv(T + 'resultados/mapa_pontos/mapa_pontos_%s.csv' % col)
    px = pd.read_csv(O + 'pixels_classe_mapa_%s.csv' % col)
    px['m2'] = px.classe.map(N2)
    lin, bio, base = [], [], []
    for c in [c for c in m.columns if c.startswith('classification_')]:
        y = int(c[-4:])
        if y not in ROT:
            continue
        d0 = pts.merge(ROT[y], on='TARGETID').merge(m[['TARGETID', c]].rename(columns={c: 'cls'}), on='TARGETID')
        d0['m2'] = d0.cls.map(N2)
        # ---- ATUAL (E0)
        a = d0[~d0.m2.isin(RARAS | {27}) & ~d0.r2.isin(RARAS) & d0.m2.notna() & d0.r2.notna()].copy()
        a['r2'] = regras(a)
        wA = a.v * np.array([NH0[h] for h in a.h0]) / a.groupby('h0').v.transform('sum')
        aA1 = (a.m2.map(N1) == a.r2.map(N1)).astype(float); aA2 = (a.m2 == a.r2).astype(float)
        # ---- NOVO
        d = d0.copy()
        if col in ANTES_C7:
            d.loc[d.ref == 'RESTINGA HERBÁCEA', 'r2'] = 13
        d.loc[d.ref == 'VEGETAÇÃO URBANA', 'r2'] = 24
        d = d[~d.m2.isin(RARAS | {27}) & ~d.r2.isin(RARAS) & d.m2.notna() & d.r2.notna()].copy()
        r2_sem = d.r2.copy()
        d['r2'] = regras(d)
        d['m1'] = d.m2.map(N1)
        r1_agreg = d.r2.map(N1)
        # maioria no Nível 1; as regras de harmonização que mudam o Nível 1 continuam valendo
        muda_n1 = r2_sem.map(N1) != r1_agreg
        d['r1'] = r1_agreg
        r1_sem = r2_sem.map(N1)
        Ng = px[(px.ano == y) & px.m2.notna() & ~px.m2.isin(RARAS | {27})].groupby(['codigo', 'm2']).pixels_900m2.sum()
        mi = pd.MultiIndex.from_arrays([d.CARTA_2, d.m2])
        sg = d.w.groupby([d.CARTA_2, d.m2]).transform('sum')
        wN = d.w * Ng.reindex(mi).fillna(0.0).values / sg
        n2 = (d.m2 == d.r2).astype(float); n1 = ((d.m1 == d.r1) | (n2 == 1)).astype(float)
        s2 = (d.m2 == r2_sem).astype(float); s1 = ((d.m1 == r1_sem) | (s2 == 1)).astype(float)
        lin.append(dict(colecao=col, ano=y, pontos_atual=len(a), pontos_novo=int((wN > 0).sum()),
                        atual_l1=razao(wA, aA1), atual_l2=razao(wA, aA2), novo_l1=razao(wN, n1), novo_l2=razao(wN, n2),
                        novo_sem_regras_l1=razao(wN, s1), novo_sem_regras_l2=razao(wN, s2)))
        for b, nb in BN.items():
            kA = (a.BioNB == b).values; kN = (d.BioNB == b).values
            bio.append(dict(colecao=col, ano=y, bioma=nb, atual_l1=razao(wA, aA1, kA), atual_l2=razao(wA, aA2, kA),
                            novo_l1=razao(wN, n1, kN), novo_l2=razao(wN, n2, kN)))
        base.append(pd.DataFrame({'TARGETID': d.TARGETID.values, 'h': d.h1.values, 'w': wN.values, 'a1': n1.values,
                                  'a2': n2.values, 'ano': y}))
        base.append(pd.DataFrame({'TARGETID': a.TARGETID.values, 'h': a.h0.values, 'w': wA.values, 'a1': aA1.values,
                                  'a2': aA2.values, 'ano': -y}))   # ano negativo = atual
    return lin, bio, pd.concat(base)


def ep(A, acol):
    """EP da razão para o conjunto dos anos; ponto como conglomerado dentro do estrato; linearização."""
    A = A[A.w > 0]
    Ry = (A.w * A[acol]).groupby(A.ano).transform('sum') / A.w.groupby(A.ano).transform('sum')
    Z = A.assign(z=A.w * (A[acol] - Ry)).groupby(['h', 'TARGETID'], as_index=False).z.sum()
    g = Z.groupby('h').z
    n = g.transform('size'); zb = g.transform('mean')
    # cada ano entra com peso 1/(nº de anos) para que a estimativa seja a média anual
    return float(np.sqrt(((Z.z - zb) ** 2 * n / (n - 1)).where(n > 1, 0).sum()) / A.w.sum())


COLS = ['c31', 'c4', 'c41', 'c5', 'c6', 'c7', 'c71', 'c8', 'c9', 'c10', 'c101', 'c11']
L, B, IC = [], [], []
for col in COLS:
    l, b, A = calc(col)
    L += l; B += b
    ny = A.ano.abs().nunique()
    for nome, sel in (('novo', A.ano > 0), ('atual', A.ano < 0)):
        X = A[sel].copy()
        X['w'] = X.w / X.groupby('ano').w.transform('sum')   # média anual: cada ano soma 1
        IC.append(dict(colecao=col, calculo=nome, ic95_l1=196 * ep(X, 'a1'), ic95_l2=196 * ep(X, 'a2')))
    print(col, flush=True)
L, B, IC = pd.DataFrame(L), pd.DataFrame(B), pd.DataFrame(IC)
L.to_csv(T + 'resultados/novo_calculo_anos' + SUF + '.csv', index=False, encoding='utf-8-sig')
B.to_csv(T + 'resultados/novo_calculo_biomas' + SUF + '.csv', index=False, encoding='utf-8-sig')
IC.to_csv(T + 'resultados/novo_calculo_ic' + SUF + '.csv', index=False, encoding='utf-8-sig')
V = ['atual_l1', 'novo_l1', 'novo_sem_regras_l1', 'atual_l2', 'novo_l2', 'novo_sem_regras_l2']
G = (L.groupby('colecao', sort=False)[V].mean() * 100).reindex(COLS)
G['dif_l1'] = G.novo_l1 - G.atual_l1; G['dif_l2'] = G.novo_l2 - G.atual_l2
G = G.join(IC.pivot(index='colecao', columns='calculo', values=['ic95_l1', 'ic95_l2']).set_axis(
    ['ic_atual_l1', 'ic_novo_l1', 'ic_atual_l2', 'ic_novo_l2'], axis=1))
G.round(2).to_csv(T + 'resultados/novo_calculo_resumo' + SUF + '.csv', encoding='utf-8-sig')
print(G.round(2).to_string())
L17 = L[L.ano <= 2017].groupby('colecao', sort=False)[V].mean().reindex(COLS) * 100
print('\n1985–2017:'); print(L17.round(2).to_string())
Bc = B[B.colecao == 'c11'].groupby('bioma')[['atual_l1', 'novo_l1', 'atual_l2', 'novo_l2']].mean() * 100
Bc['d1'] = Bc.novo_l1 - Bc.atual_l1; Bc['d2'] = Bc.novo_l2 - Bc.atual_l2
print('\nC11 por bioma:'); print(Bc.round(2).to_string())
