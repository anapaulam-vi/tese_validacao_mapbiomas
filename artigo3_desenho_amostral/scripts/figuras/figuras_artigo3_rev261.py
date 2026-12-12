# -*- coding: utf-8 -*-
"""rev261 (10/12/2026): figuras dos Resultados do Artigo 3 no padrão do Artigo 2 (15 cm, 8 pt, vírgula decimal, nomes de
classe como no texto). 14 -> 10 figuras: sai a composição da área (antiga 4.5); juntam-se 4.9+4.10 (concordância),
4.12+4.14 (coleções: atual, sem votos, novo cálculo) e 4.15+4.16 (incerteza). As figuras mantidas são refeitas pelos
scripts originais, com largura, fontes e saída ajustadas; as juntadas são desenhadas aqui.
Saída: texto3/figuras/rev261/ (PNG e SVG)."""
import sys, os, re, locale
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.figure
from matplotlib.lines import Line2D

T = './'
S = './scripts/figuras/'
OUT = T + 'figuras/rev261/'
os.makedirs(OUT, exist_ok=True)
LARG = 15 / 2.54
INK, INK2, GRID = '#0b0b0b', '#52514e', '#e6e5e0'
locale.setlocale(locale.LC_NUMERIC, 'Portuguese_Brazil.1252')
_lc = locale.localeconv
locale.localeconv = lambda: {**_lc(), 'thousands_sep': '', 'grouping': []}
BASE_RC = {'font.family': 'DejaVu Sans', 'font.size': 8, 'savefig.dpi': 300, 'savefig.bbox': 'tight',
           'axes.formatter.use_locale': True, 'axes.edgecolor': '#8a8984', 'axes.labelcolor': INK2,
           'xtick.color': INK2, 'ytick.color': INK2, 'axes.titlesize': 8, 'legend.fontsize': 7.5}
plt.rcParams.update(BASE_RC)

# ------------------------------------------------------------------ saída redirecionada
NOMES = {'F4_10_pontos_alteracoes': 'F4_05_alteracoes_pontos', 'F4_5_pontos_por_classe_c11': 'F4_06_pontos_por_classe_c11',
         'F4_7_origem_rotulos_por_ano': 'F4_07_origem_rotulos', 'F4_11_efeito_melhorias_acuracia': 'F4_09_efeito_biomas',
         'F4_13_alternacao_colecoes': 'F4_11_alternacao', 'F4_15_concentracao_interpretes': 'F4_13_concentracao',
         'F4_16_perfis_interpretes': 'F4_14_perfis_interpretes'}
_save = matplotlib.figure.Figure.savefig


def ajusta(fig):
    for _ in range(6):
        bw = fig.get_tightbbox(fig.canvas.get_renderer()).width
        if abs(bw - (LARG - 0.2)) < 0.02:   # savefig acrescenta 0,1 pol de cada lado
            break
        w, h = fig.get_size_inches(); fig.set_size_inches(max(w + (LARG - 0.2 - bw), 1.5), h)


def _redir(self, fname, *a, **k):
    base, ext = os.path.splitext(os.path.basename(str(fname)))
    if base not in NOMES:
        return None                     # saídas não usadas (ex.: antiga 4.14 dos erros-padrão)
    if base != 'F4_10_pontos_alteracoes':  # o mapa fica com a largura própria (proporção fixa)
        ajusta(self)
    return _save(self, OUT + NOMES[base] + ext, *a, **k)


matplotlib.figure.Figure.savefig = _redir


def fonte(m):
    v = float(m.group(2))
    return f'{m.group(1)}={min(max(v, 7.0), 8.0)}'


def largura(m):
    w, h = float(m.group(1)), float(m.group(2))
    return f'figsize=({LARG:.3f}, {h * LARG / w:.3f})'


def roda(arq, trecho=None, argv=(), troca=()):
    src = open(S + arq, encoding='utf-8').read()
    if trecho:
        src = src[:src.index(trecho[0])] + src[src.index(trecho[1]):src.index(trecho[2])]
    for a, b in troca:
        assert a in src, (arq, a[:60]); src = src.replace(a, b)
    src = re.sub(r'figsize=\(([\d.]+),\s*([\d.]+)\)', largura, src)
    src = re.sub(r'\b(fontsize|title_fontsize)=([\d.]+)', fonte, src)
    src = src.replace("'font.size': 8,", "'font.size': 8, 'axes.formatter.use_locale': True,")
    sys.argv = [arq] + list(argv)
    plt.rcParams.update(BASE_RC)
    exec(compile(src, arq, 'exec'), {'__name__': '__main__'})
    plt.close('all')
    print('ok', arq)


def estilo(ax, tit=None):
    ax.grid(axis='y', color=GRID, lw=0.6); ax.set_axisbelow(True)
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    if tit:
        ax.set_title(tit, fontsize=8, color=INK, loc='left')


def salva(fig, nome):
    ajusta(fig)
    for ext in ('png', 'svg'):
        _save(fig, OUT + nome + '.' + ext)
    plt.close(fig)
    print('ok', nome)


def sc(nome):  # nomes de classe como no texto (só a inicial maiúscula)
    return nome[:1].upper() + nome[1:].lower()


# ================================================================== figuras mantidas (refeitas pelos scripts originais)
roda('rodada_07-11/fig_pontos_alteracoes.py')                                                   # 4.5
roda('rodada_07-11/figs_melhorias_amostragem.py',                                                # 4.6
     trecho=('# ---------------------------------------------------------------- F4_3',
             '# ---------------------------------------------------------------- F4_5',
             '# ---------------------------------------------------------------- F4_4'),
     troca=(("ax.set_yticks(y, cont.index)", "ax.set_yticks(y, [n[:1] + n[1:].lower() for n in cont.index])"),
            ("cont.to_csv(", "(lambda *a, **k: None)(")))
roda('rodada_01-12/fig4_7_interpretacoes_rev200.py')                                             # 4.7
roda('rodada_07-11/fig_efeito_melhorias.py',
     troca=(
            ("loc='lower center', ncol=2, frameon=False, fontsize=7, bbox_to_anchor=(0.5, -0.06))", "loc='lower center', ncol=1, frameon=False, fontsize=7, bbox_to_anchor=(0.5, -0.13))"),))                                                     # 4.9
roda('rodada_07-11/fig_alternacao_colecoes.py',
     troca=(("plt.subplots(1, 2, figsize=(7.0, 3.0), sharey=True)", "plt.subplots(2, 1, figsize=(7.0, 5.4), sharey=True)"),
            ("axs[0].set_ylabel('Alternação, Nível 1 (Mha)')", "[a.set_ylabel('Alternação, Nível 1 (Mha)') for a in axs]"),
            ("fig.subplots_adjust(wspace=0.08, bottom=0.27)", "fig.subplots_adjust(hspace=0.62, bottom=0.14)"),
            ("bbox_to_anchor=(0.5, -0.08))", "bbox_to_anchor=(0.5, -0.02))")))                                                  # 4.11
roda('rodada_01-12/figs_incerteza_rev199.py',                                                    # 4.13 e 4.14
     troca=(("fig.legend(ref, ['5% da componente', '20%', '45%'], loc='lower center', ncol=3,",
             "ref = [Line2D([], [], marker='o', ls='', color=C_A, markersize=6), Line2D([], [], marker='o', ls='', color=C_I, markersize=6)] + ref\n"
             "fig.legend(ref, ['Acerto acima dos demais', 'Acerto abaixo dos demais', '5% da componente', '20%', '45%'], loc='lower center', ncol=3, columnspacing=1.2, handletextpad=0.4,"),
            ("ax.set_xlabel('Interpretações do ano (%)')", "ax.set_xlabel('')"),
            ("fig.subplots_adjust(wspace=0.12, bottom=0.28)\nfor ext in ('png', 'svg'): fig.savefig(T + 'figuras/F4_16",
             "fig.supxlabel('Interpretações do ano (%)', fontsize=8, color=INK2, y=0.13)\nfig.subplots_adjust(wspace=0.12, bottom=0.3)\nfor ext in ('png', 'svg'): fig.savefig(T + 'figuras/F4_16"),
            ("bbox_to_anchor=(0.5, -0.1))\nfig.supxlabel", "bbox_to_anchor=(0.5, -0.2))\nfig.supxlabel"),))

# ================================================================== 4.8 concordância: votos por classe + votos por nível
# rev262, opção (b): votos dos intérpretes HUMANOS da coleção de pontos do rótulo final (2 ou 3), tabelas por coleção
sys.path.insert(0, './scripts/calculo/')
from votos_humanos import validos, categoria
pts = pd.read_csv(T + 'dados_originais/mapbiomas_85k_col5_points_w_edge_and_edited_v3.csv', low_memory=False,
                  usecols=['TARGETID', 'AMOSTRAS'])
hv = pd.read_csv(T + 'modelagem/dados_originais/colecoes_c11_votos/tabela_2015.csv', low_memory=False,
                 usecols=['TARGETID', 'CLASS_2015'] + ['class_2015_%d' % k for k in (1, 2, 3)])
hv = hv.rename(columns={'class_2015_%d' % k: 'v%d' % k for k in (1, 2, 3)})
hv = hv[hv.TARGETID.isin(pts.loc[pts.AMOSTRAS.isna(), 'TARGETID'])]
for c in ('v1', 'v2', 'v3', 'CLASS_2015'):
    hv[c] = hv[c].str.upper().str.strip()
ROTS = {r: i for i, r in enumerate(sorted(set(hv[['v1', 'v2', 'v3']].stack().dropna().astype(str))))}
p = validos(hv, ROTS).copy()
p['COUNT_2015'] = categoria(p, ROTS)
NOVO = {'Infraestrutura urbana': 'Área urbanizada', 'Floresta plantada': 'Silvicultura', 'Floresta inundável': 'Floresta alagável'}
p['cl'] = p.CLASS_2015.str.capitalize().replace(NOVO)
g = p.groupby('cl').COUNT_2015.value_counts().unstack(fill_value=0)
g = g[g.sum(axis=1) >= 100]
print('4.8a: pontos', len(p), '| unanimidade %.1f%% maioria %.1f%% sem maioria %.1f%%' % tuple((p.COUNT_2015 == k).mean() * 100 for k in (3, 2, 1)))
print((g.div(g.sum(axis=1), axis=0)[3] * 100).round(1).sort_values().to_string())
pc = (g.div(g.sum(axis=1), axis=0) * 100).reindex(columns=[3, 2, 1]).fillna(0).sort_values(3)
# tabela de colecoes_rev262/fig_sankey_votos.py (tabelas por coleção, intérpretes humanos, opção b)
ct = pd.read_csv(T + 'resultados/votos_n2_x_n1_2015.csv', encoding='utf-8-sig', index_col=0)
ct.columns = ct.columns.astype(int)
niv = pd.DataFrame({'Nível 2': ct.sum(axis=1), 'Nível 1': ct.sum(axis=0)}).T.reindex(columns=[3, 2, 1]).fillna(0)
nivp = niv.div(niv.sum(axis=1), axis=0) * 100
COR3 = {3: '#16427a', 2: '#2a78d6', 1: '#9ec2ee'}
LAB3 = {3: 'Unanimidade', 2: 'Maioria (2 de 3)', 1: 'Sem maioria'}
fig, axs = plt.subplots(2, 1, figsize=(LARG, 5.0), gridspec_kw={'height_ratios': [len(pc), 2.6], 'hspace': 0.3})
for ax, dados, rot in ((axs[0], pc, [f'{c} (n = ' + f'{int(n):,}'.replace(',', '.') + ')' for c, n in zip(pc.index, g.loc[pc.index].sum(axis=1))]),
                       (axs[1], nivp, [f'{i} (n = {int(niv.loc[i].sum()):,})'.replace(',', '.') for i in nivp.index])):
    left = np.zeros(len(dados))
    for v in (3, 2, 1):
        ax.barh(range(len(dados)), dados[v], left=left, color=COR3[v], edgecolor='white', lw=0.5, height=0.72, label=LAB3[v])
        if ax is axs[1]:
            for i, (l, w) in enumerate(zip(left, dados[v])):
                if w >= 8:
                    ax.text(l + w / 2, i, f'{w:.1f}'.replace('.', ',') + '%', ha='center', va='center', fontsize=7,
                            color='white' if v != 1 else INK)
        left += dados[v].values
    ax.set_yticks(range(len(dados)), rot); ax.set_xlim(0, 100)
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
axs[0].set_title('(a) Por classe de referência, 2015', fontsize=8, color=INK, loc='left')
axs[1].set_title('(b) Por nível da legenda, 2015', fontsize=8, color=INK, loc='left')
axs[1].invert_yaxis()
axs[1].set_xlabel('% dos pontos')
h, l = axs[0].get_legend_handles_labels()
fig.legend(h, l, frameon=False, ncol=3, loc='upper center', bbox_to_anchor=(0.5, 0.0), fontsize=7.5,
           title='Concordância entre os intérpretes', title_fontsize=7.5)
salva(fig, 'F4_08_concordancia')

# ================================================================== 4.10 coleções: atual, sem votos, novo cálculo (1985–2017)
COLS = ['c31', 'c4', 'c41', 'c5', 'c6', 'c7', 'c71', 'c8', 'c9', 'c10', 'c101', 'c11']
NOM = ['3.1', '4', '4.1', '5', '6', '7', '7.1', '8', '9', '10', '10.1', '11']
A = pd.read_csv(T + 'resultados/novo_calculo_anos.csv', encoding='utf-8-sig')
A = A[A.ano <= 2017].groupby('colecao').mean(numeric_only=True).reindex(COLS) * 100
R = pd.read_csv(T + 'resultados/calculadora_todas_colecoes.csv', encoding='utf-8-sig')
R = R[R.ano <= 2017].groupby('colecao').mean(numeric_only=True).reindex(COLS) * 100
C_AT, C_SV, C_NV = '#1d56a0', '#eb6834', '#0f7a66'
fig, axs = plt.subplots(1, 2, figsize=(LARG, 2.9))
x = np.arange(len(COLS))
for ax, n, tit in ((axs[0], 'l1', '(a) Nível 1'), (axs[1], 'l2', '(b) Nível 2')):
    at, sv, nv = A['atual_' + n], R['E1_' + n], A['novo_' + n]
    ax.vlines(x, nv, at, color='#c9c8c3', lw=1.1, zorder=1)
    ax.scatter(x, at, s=16, color=C_AT, zorder=3)
    ax.scatter(x, sv, s=16, color=C_SV, zorder=3)
    ax.scatter(x, nv, s=16, color=C_NV, zorder=3)
    ax.set_xticks(x, NOM, fontsize=7, rotation=45)
    ax.set_xlabel('Coleção do MapBiomas'); estilo(ax, tit)
    print(n, 'atual C3.1/C11', round(at.iloc[0], 2), round(at.iloc[-1], 2), 'novo', round(nv.iloc[0], 2), round(nv.iloc[-1], 2))
axs[0].set_ylabel('Acurácia global média, 1985–2017 (%)')
fig.legend([Line2D([], [], marker='o', ls='', color=c, markersize=5) for c in (C_AT, C_SV, C_NV)],
           ['Procedimento atual', 'Sem multiplicação do peso pelos votos', 'Novo cálculo'],
           loc='lower center', ncol=3, frameon=False, fontsize=7.5, bbox_to_anchor=(0.5, -0.08))
fig.subplots_adjust(wspace=0.28, bottom=0.3)
salva(fig, 'F4_10_colecoes')

# ================================================================== 4.12 incerteza: proporção de acerto ± margem e erros-padrão
M = T + 'modelagem/'
C_A, C_I, C_COL = '#2a6fb4', '#b4532a', '#0f7a66'
fig, axs = plt.subplots(2, 2, figsize=(LARG, 4.4), sharex=True)
for j, (n, pasta) in enumerate((('Nível 1', 'metodos_incerteza_final'), ('Nível 2', 'metodos_incerteza_final_L2'))):
    d = pd.read_csv(M + pasta + '/comparacao_harmonizado_colecoes.csv')
    d = d[(d.metodo == 'M2') & (d.versao == 'v4_sem_borda') & (d.fonte == 'colecoes_depara')].sort_values('ano')
    a, e = d.acuracia * 100, 1.96 * d.EP * 100
    ax = axs[0, j]
    ax.fill_between(d.ano, a - e, a + e, color=C_COL, alpha=0.25, lw=0); ax.plot(d.ano, a, color=C_COL, lw=1.4)
    ax = axs[1, j]
    ax.plot(d.ano, np.sqrt(d.VA) * 100, color=C_A, lw=1.4); ax.plot(d.ano, np.sqrt(d.VI) * 100, color=C_I, lw=1.4)
    ax.set_ylim(0, 0.34); ax.set_xlabel('Ano')
    for i, letra in ((0, 'abcd'[j]), (1, 'abcd'[j + 2])):
        estilo(axs[i, j], f'({letra}) {n}')
        for xv in (2018.5, 2020.5):
            axs[i, j].axvline(xv, color='#b9b8b3', lw=0.7, ls=':')
        axs[i, j].set_xlim(1984, 2025); axs[i, j].set_xticks([1985, 1995, 2005, 2015, 2024])
    print(n, 'acerto', round(a.min(), 1), round(a.max(), 1), 'margem', round(e.min(), 2), round(e.max(), 2))
axs[0, 0].set_ylabel('Proporção de acerto (%)')
axs[1, 0].set_ylabel('Erro-padrão (ponto percentual)')
fig.legend([Line2D([], [], color=C_COL, lw=6, alpha=0.3), Line2D([], [], color=C_A, lw=1.4), Line2D([], [], color=C_I, lw=1.4)],
           ['Margem de erro de 95%', 'Componente de amostragem', 'Componente dos intérpretes'],
           loc='lower center', ncol=3, frameon=False, fontsize=7.5, bbox_to_anchor=(0.5, -0.05))
fig.subplots_adjust(hspace=0.38, wspace=0.28, bottom=0.14)
salva(fig, 'F4_12_incerteza')
print('fim:', sorted(os.listdir(OUT)))
