# -*- coding: utf-8 -*-
"""rev315 (12/12/2026), parecer crítico C1: sensibilidade da margem do novo cálculo. Igual a calculadora7_direto, mas a
componente dos intérpretes refaz, em cada réplica, a classe final por maioria ponderada pelos multiplicadores Exp(1) dos
intérpretes (voto(); empate, regra de harmonização ou classe final fora das mais votadas no cenário base -> classe final mantida)
e recalcula a acurácia com a classe consolidada, em vez de transferir o desvio da proporção individual.
rev288 (11/12/2026): margem do NOVO CÁLCULO com a componente dos intérpretes do ESTIMADOR DIRETO (Prof. Luis Baumann,
metodos_incerteza_final_L2/00_base_comum.R), decisão da autora ("Exp(1) sobre Ȳ_i"). Substitui o exp(v), v ~ N(0; 0,374), cuja
variância vinha do GLMM de 2024.
  amostragem  igual à calculadora7 (Rao-Wu nos estratos NASADEM, ponto como conglomerado, pós-estratificação em cada réplica),
              sobre o acerto do novo cálculo (classe final + regras; N1 = agregação);
  interpretes como no direto: cada intérprete recebe Exp(1) (a CLASSIFICAÇÃO AUTOMÁTICA e os slots sem usuário ficam com 1),
              o mesmo em todos os pontos e anos (conglomerado); o acerto do ponto-ano é Ȳ_i = Σ z_j Y_ij / Σ z_j sobre todas as
              interpretações acumuladas (Y_ij = rótulo do intérprete, com as regras de harmonização, igual à classe do mapa; N1:
              rótulo agregado igual ao do mapa ou acerto no N2). A componente é o desvio Â(Ȳ^z) − Â(Ȳ^1), somado ao novo cálculo;
  conjunta    na mesma réplica: Â_nc(w·a_b) + [Â(w·a_b, Ȳ^z_b) − Â(w·a_b, Ȳ^1)].
Saídas (sufixo _consenso): resultados/novo_calculo_incerteza_c11_consenso.csv, _c11_anos_consenso.csv, novo_calculo_incerteza_resumo_consenso.csv."""
import sys, os
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'calculadora3.py'), encoding='utf-8').read()
exec(src.split('ROT = {}')[0])                          # T, N2, N1, RARAS, regras, REF, R1, EXCL, pts (sem treinamento)
O = './dados_originais/gee/'
BN = {1: 'Amazônia', 2: 'Caatinga', 3: 'Cerrado', 4: 'Mata Atlântica', 5: 'Pampa', 6: 'Pantanal'}
ANTES_C7 = {'c31', 'c4', 'c41', 'c5', 'c6'}
B = int(os.environ.get("B", 300))
KK = tuple(range(1, 10))
SEM = 20261129
W4 = pd.read_csv(T + 'resultados/pesos_pos_estratificados_nasadem.csv', encoding='utf-8-sig', usecols=['TARGETID', 'k1', 'w'])
pts = pts.merge(W4, on='TARGETID')
pts['h1'] = pts.CARTA_2 + '_' + pts.k1.astype(str)
pts = pts.reset_index(drop=True)
pid = {t: i for i, t in enumerate(pts.TARGETID)}

# ---- rótulos individuais por ano
LAB = {}
for y in range(1985, 2025):
    f = T + 'modelagem/dados_originais/colecoes_c11_votos_todas/tabela_%d.csv' % y
    if not os.path.exists(f):
        continue
    h = pd.read_csv(f, low_memory=False, usecols=['TARGETID', 'CLASS_%d' % y, 'BORDA_%d' % y] +
                    ['user_%d' % k for k in KK] + ['class_%d_%d' % (y, k) for k in KK])
    h = h.rename(columns={'CLASS_%d' % y: 'ref', 'BORDA_%d' % y: 'borda'})
    h['ref'] = h.ref.astype(str).str.upper().str.strip()
    h = h[(h.borda == 0) & ~h.ref.isin(EXCL) & h.TARGETID.isin(pid)]
    h['r2f'] = h.ref.map(REF).map(N2)
    h = h[h.r2f.notna()].copy()
    for k in KK:
        h['l%d' % k] = h['class_%d_%d' % (y, k)].astype(str).str.upper().str.strip().map(REF).map(N2)
        h['u%d' % k] = h['user_%d' % k].astype(str).str.upper().str.strip()
        h['n%d' % k] = h['class_%d_%d' % (y, k)].astype(str).str.upper().str.strip().map(R1)   # rótulo no Nível 1 (como na calculadora3)
    LAB[y] = h[['TARGETID', 'ref', 'r2f'] + ['%s%d' % (p, k) for p in 'lnu' for k in KK]].reset_index(drop=True)
INT = sorted(set(map(str, np.concatenate([np.concatenate([L['u%d' % k].values for k in KK]) for L in LAB.values()]))))
iid = {u: i for i, u in enumerate(INT)}
print('anos', len(LAB), '| intérpretes', len(INT), flush=True)

# ---- multiplicadores (mesmos para todas as coleções)
rng = np.random.default_rng(SEM)
ATIVO = np.array([('AUTOM' not in u.upper()) and (u.lower() != 'nan') for u in INT])
MI = np.where(ATIVO[None, :], rng.exponential(1.0, size=(B, len(INT))), 1.0)
print('intérpretes perturbados:', int(ATIVO.sum()), 'de', len(INT), flush=True)
hcode, hidx = np.unique(pts.h1.values, return_inverse=True)
MP = np.ones((B, len(pts)))
for g in range(len(hcode)):
    ids = np.where(hidx == g)[0]; n = len(ids)
    if n < 2:
        continue
    for b in range(B):
        c = np.bincount(rng.integers(0, n, size=n - 1), minlength=n)
        MP[b, ids] = c * n / (n - 1)


def voto(L, m):
    """classe de maior soma de multiplicadores entre os rótulos; empate -> classe final; final fora dos mais votados no
    cenário base (todos = 1) -> mantida."""
    lab = np.stack(L, 1)                                     # n x K (NaN = sem voto)
    ok = ~np.isnan(lab)
    sc = np.zeros(lab.shape)
    for k in range(lab.shape[1]):
        same = (lab == lab[:, [k]]) & ok
        sc[:, k] = np.where(ok[:, k], (same * m).sum(1), -1)
    best = sc.max(1, keepdims=True)
    top = (sc >= best - 1e-12) & ok
    return lab, top


def calc(col):
    m = pd.read_csv(T + 'resultados/mapa_pontos/mapa_pontos_%s.csv' % col)
    px = pd.read_csv(O + 'pixels_classe_mapa_%s.csv' % col)
    px['m2'] = px.classe.map(N2)
    anos, res = [], {f: np.zeros((B, 0)) for f in ('amostragem', 'interpretes', 'conjunta')}
    acc = {f: [] for f in res}; base = []
    for c in [c for c in m.columns if c.startswith('classification_')]:
        y = int(c[-4:])
        if y not in LAB:
            continue
        d = LAB[y].merge(m[['TARGETID', c]].rename(columns={c: 'cls'}), on='TARGETID')
        d['m2'] = d.cls.map(N2)
        r2f = d.r2f.copy()
        if col in ANTES_C7:
            r2f[d.ref == 'RESTINGA HERBÁCEA'] = 13
        r2f[d.ref == 'VEGETAÇÃO URBANA'] = 24
        d['r2f'] = r2f
        d = d[~d.m2.isin(RARAS | {27}) & ~d.r2f.isin(RARAS) & d.m2.notna()].reset_index(drop=True)
        if col in ANTES_C7:
            for k in KK:
                d.loc[d['l%d' % k].notna() & (d.ref == 'RESTINGA HERBÁCEA'), 'l%d' % k] = np.nan
        for k in KK:                                   # rótulos de classes raras/excluídas não votam
            d.loc[d['l%d' % k].isin(RARAS | {27}), 'l%d' % k] = np.nan
        ix = np.array([pid[t] for t in d.TARGETID])
        P = pts.iloc[ix]
        d['CARTA_2'] = P.CARTA_2.values; d['BioNB'] = P.BioNB.values
        w = P.w.values
        L = [d['l%d' % k].values.astype(float) for k in KK]
        L1n = [pd.to_numeric(d['n%d' % k], errors='coerce').values.astype(float) for k in KK]
        U = np.stack([[iid[str(u)] for u in d['u%d' % k]] for k in KK], 1)
        lab, top1 = voto(L, np.ones(U.shape))
        fin = d.r2f.values
        # classe final mantida quando não está entre as mais votadas no cenário base
        def empate(lb, tp):
            v = np.where(tp, lb, np.nan)
            mx, mn = np.nanmax(v, 1), np.nanmin(v, 1)
            return mx != mn                                   # mais de uma classe entre as mais votadas
        fixa = ~((lab == fin[:, None]) & top1).any(1) | empate(lab, top1)
        gk = pd.factorize(pd.Series(list(zip(d.CARTA_2, d.m2))))[0]
        Ng_tab = px[(px.ano == y) & px.m2.notna() & ~px.m2.isin(RARAS | {27})].groupby(['codigo', 'm2']).pixels_900m2.sum()
        Ngi = Ng_tab.reindex(pd.MultiIndex.from_arrays([d.CARTA_2, d.m2])).fillna(0.0).values
        Ng_g = np.zeros(gk.max() + 1); Ng_g[gk] = Ngi
        m2 = d.m2.values; m1 = pd.Series(m2).map(N1).values

        e0 = pd.DataFrame({'m2': m2, 'r2': fin, 'BioNB': d.BioNB.values, 'cls': d.cls.values})
        r1_base = pd.Series(regras(e0).values).map(N1).values.astype(float)      # N1 = agregação da classe final
        muda_base = pd.Series(fin).map(N1).values != r1_base
        lab1b, top1b = voto(L1n, np.ones(U.shape))
        fixa1 = ~((lab1b == r1_base[:, None]) & top1b).any(1) | empate(lab1b, top1b)

        def ref_rep(mult):
            if mult is None:
                r2 = fin.copy()
            else:
                labr, top = voto(L, mult)
                tie_fin = ((labr == fin[:, None]) & top).any(1)
                kmax = np.argmax(np.where(top, 1, 0), 1)
                r2 = np.where(tie_fin | fixa, fin, labr[np.arange(len(fin)), kmax])
            e = pd.DataFrame({'m2': m2, 'r2': r2, 'BioNB': d.BioNB.values, 'cls': d.cls.values})
            r2_sem = e.r2.copy()
            r2r = regras(e).values
            if mult is None:
                r1 = r1_base
            else:   # Nível 1: classe mais votada (pesos) entre os rótulos agregados no N1; empate, regra ou supervisão -> base
                labr1, topr1 = voto(L1n, mult)
                tie1 = ((labr1 == r1_base[:, None]) & topr1).any(1)
                k1 = np.argmax(np.where(topr1, 1, 0), 1)
                r1 = np.where(tie1 | fixa1 | muda_base, r1_base, labr1[np.arange(len(r1_base)), k1])
            return r2r, r1

        def oa(wrep, r2, r1):
            sg = np.bincount(gk, weights=wrep, minlength=len(Ng_g))
            wn = np.where(sg[gk] > 0, wrep * Ng_g[gk] / np.where(sg[gk] > 0, sg[gk], 1), 0)
            a2 = (m2 == r2); a1 = (m1 == r1) | a2          # acerto no N2 implica acerto no N1 (regra da autora, 29/11)
            out = [(wn * a1).sum() / wn.sum(), (wn * a2).sum() / wn.sum()]
            for b in range(1, 7):
                k = d.BioNB.values == b
                out += [(wn[k] * a1[k]).sum() / wn[k].sum(), (wn[k] * a2[k]).sum() / wn[k].sum()]
            return out

        r2b, r1b = ref_rep(None)

        def oa_y(wrep, y1, y2):
            sg = np.bincount(gk, weights=wrep, minlength=len(Ng_g))
            wn = np.where(sg[gk] > 0, wrep * Ng_g[gk] / np.where(sg[gk] > 0, sg[gk], 1), 0)
            out = [(wn * y1).sum() / wn.sum(), (wn * y2).sum() / wn.sum()]
            for b in range(1, 7):
                k = d.BioNB.values == b
                out += [(wn[k] * y1[k]).sum() / wn[k].sum(), (wn[k] * y2[k]).sum() / wn[k].sum()]
            return np.array(out)

        a2b = (m2 == r2b).astype(float); a1b = ((m1 == r1b) | (m2 == r2b)).astype(float)
        # acerto de cada interpretação (Y_ij), com as regras de harmonização
        V = np.stack([~np.isnan(x) for x in L], 1)
        Y2 = np.zeros(V.shape); Y1 = np.zeros(V.shape)
        for j, k in enumerate(KK):
            lk = np.where(V[:, j], L[j], np.nan)
            e = pd.DataFrame({'m2': m2, 'r2': lk, 'BioNB': d.BioNB.values, 'cls': d.cls.values})
            rr = pd.Series(regras(e).values).values
            y2 = (rr == m2) & V[:, j]
            n1 = L1n[j]
            y1 = ((n1 == m1) & ~np.isnan(n1)) | y2
            Y2[:, j] = y2; Y1[:, j] = y1 & V[:, j]
        temv = V.any(1)

        def ybar(z):
            zz = np.where(V, z, 0.0); den = zz.sum(1)
            den = np.where(den > 0, den, 1)
            return (zz * Y1).sum(1) / den, (zz * Y2).sum(1) / den

        y1u, y2u = ybar(np.ones(U.shape))
        base_nc = oa_y(w, a1b, a2b); base.append(list(base_nc))
        dlt0 = oa_y(w, y1u, y2u)
        for f in acc:
            rows = []
            for b in range(B):
                wr = w * MP[b, ix] if f != 'interpretes' else w
                v = oa_y(wr, a1b, a2b) if f != 'interpretes' else base_nc.copy()
                if f != 'amostragem':          # C1: classe final refeita por voto ponderado pelos multiplicadores
                    r2z, r1z = ref_rep(MI[b][U])
                    a2z = (m2 == r2z).astype(float); a1z = ((m1 == r1z) | (m2 == r2z)).astype(float)
                    v = oa_y(wr, a1z, a2z)
                rows.append(list(v))
            acc[f].append(rows)
        anos.append(y)
        print(col, y, 'sem rótulo válido:', int((~temv).sum()), flush=True)
    cols = ['brasil_l1', 'brasil_l2'] + ['%s_l%d' % (BN[b], n) for b in range(1, 7) for n in (1, 2)]
    est = pd.Series(np.mean(base, 0), index=cols)
    out = []
    for f in acc:
        A = np.mean(np.array(acc[f]), 0)                      # B x estatísticas (média dos anos)
        for b in range(B):
            out.append(dict(colecao=col, fonte=f, replicacao=b + 1, **dict(zip(cols, A[b]))))
    pa = []
    for f in acc:
        A3 = np.array(acc[f])                                  # anos x B x estatísticas
        for i, y in enumerate(anos):
            for b in range(B):
                pa.append(dict(colecao=col, fonte=f, ano=y, replicacao=b + 1, **dict(zip(cols, A3[i, b]))))
    for i, y in enumerate(anos):
        pa.append(dict(colecao=col, fonte='base', ano=y, replicacao=0, **dict(zip(cols, base[i]))))
    pd.DataFrame(pa).to_csv(T + 'resultados/novo_calculo_incerteza_%s_anos_consenso.csv' % col, index=False, encoding='utf-8-sig')
    return est, pd.DataFrame(out)


resumo = []
for col in (sys.argv[1:] or ['c11']):
    est, R = calc(col)
    R.to_csv(T + 'resultados/novo_calculo_incerteza_%s_consenso.csv' % col, index=False, encoding='utf-8-sig')
    for f, g in R.groupby('fonte'):
        for k in est.index:
            v = g[k].values
            resumo.append(dict(colecao=col, fonte=f, estatistica=k, estimativa=100 * est[k], ep=100 * v.std(ddof=1),
                               ic_inf=100 * np.percentile(v, 2.5), ic_sup=100 * np.percentile(v, 97.5)))
S = pd.DataFrame(resumo)
arq = T + 'resultados/novo_calculo_incerteza_resumo_consenso.csv'
if os.path.exists(arq):
    S = pd.concat([pd.read_csv(arq, encoding='utf-8-sig').query('colecao not in @S.colecao.unique()'), S])
S.round(4).to_csv(arq, index=False, encoding='utf-8-sig')
print(S[S.estatistica.isin(['brasil_l1', 'brasil_l2'])].round(3).to_string(index=False))
