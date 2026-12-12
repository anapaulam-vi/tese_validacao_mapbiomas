# -*- coding: utf-8 -*-
# rev279 (11/12/2026): Figura 4.11 refeita com as tabelas do painel (sem borda), Nível 1, Mha; 15 cm, Times 8 pt, vírgula decimal.
import sys; sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Patch
plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 8})
T = './'
c = pd.read_csv(T + 'resultados/alternacao_painel_componentes.csv', encoding='utf-8-sig')
c = c[(c.regiao == 'Brasil') & (c.nivel == 1)]
ORD = ['c31', 'c4', 'c41', 'c5', 'c6', 'c7', 'c71', 'c8', 'c9', 'c10', 'c101', 'c11']
NOM = dict(zip(ORD, ['3.1', '4', '4.1', '5', '6', '7', '7.1', '8', '9', '10', '10.1', '11']))
CM, CR = '#D85A30', '#185FA5'
fig, axs = plt.subplots(1, 2, figsize=(15 / 2.54, 7 / 2.54), sharey=True)
pers = [p for p in c.periodo.unique() if p != 'Série completa'] + ['Série completa']
for ax, per, tit in zip(axs, pers, ('(a) Período comum, 1985–2017', '(b) Série completa de cada coleção')):
    s = c[c.periodo == per]
    m = s[s.serie == 'Mapa'].set_index('colecao').reindex(ORD); r = s[s.serie == 'Referência'].set_index('colecao').reindex(ORD)
    x = np.arange(len(ORD))
    ax.bar(x - .2, m.alternacao, .38, color=CM); ax.bar(x + .2, r.alternacao, .38, color=CR)
    for xi, v in zip(x, m.alternacao):
        ax.text(xi - .2, v + 15, f'{v:.0f}', ha='center', va='bottom', fontsize=7, rotation=90)
    lab = [NOM[k] if per != 'Série completa' else '%s\n(%s)' % (NOM[k], a.split('–')[1][2:]) for k, a in zip(ORD, m.anos)]
    ax.set_xticks(x); ax.set_xticklabels(lab, fontsize=7)
    ax.set_xlabel('Coleção do MapBiomas' + ('' if per != 'Série completa' else ' (último ano)'))
    ax.set_title(tit, fontsize=8, loc='left')
    for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
axs[0].set_ylabel('Alternação, Nível 1 (Mha)'); axs[0].set_ylim(0, 1100)
axs[0].set_yticks(range(0, 1001, 200)); axs[0].set_yticklabels([f'{v:,}'.replace(',', '.') for v in range(0, 1001, 200)])
fig.legend([Patch(color=CM), Patch(color=CR)], ['Mapa', 'Referência'], loc='lower center', ncol=2, frameon=False, fontsize=8)
fig.subplots_adjust(left=.09, right=.99, top=.92, bottom=.3, wspace=.06)
for ext in ('png', 'svg'): fig.savefig(T + 'figuras/F4_11_alternacao_painel.' + ext, dpi=300)
print('ok', c.anos[c.periodo == 'Série completa'].unique()[:3])
