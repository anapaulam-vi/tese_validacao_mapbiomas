# -*- coding: utf-8 -*-
# rev307 (11/12/2026): valores com as regras do Pantanal (rev303). Base: rev278 (11/12/2026): figura de abertura dos Resultados do Artigo 3 — efeito de cada melhoria sobre a acurácia global média
# 1985–2024 da Coleção 11 (Brasil) e sobre a margem de erro. Valores da Tabela 4.6 do texto (sem novo cálculo).
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 8})
OUT = './figuras/F4_efeitos_melhorias_c11'
vir = lambda v, n=2: f'{v:+.{n}f}'.replace('.', ',').replace('-', '−')
AM, ES, NC = '#1D9E75', '#534AB7', '#444441'
efe = [  # rótulo, N1, N2, cor
    ('A1  Declividade e limite recalculados', 0.01, 0.04, AM),
    ('A2  Pós-estratificação pela classe do mapa', -0.55, -0.74, AM),
    ('E1  Rótulos compatibilizados com a legenda', -0.01, -0.01, ES),
    ('E1  Sem as regras de harmonização', -0.55, -1.80, ES),
    ('E2  Peso sem multiplicação pelos votos', -1.03, -1.51, ES),
    ('Novo cálculo', -1.26, -1.74, NC),
    ('Novo cálculo com os pontos de borda', -2.88, -3.62, NC)]
marg = [  # rótulo, N1, N2
    ('Procedimento atual (ponto-ano)', 0.03, 0.03),
    ('E2  Ponto como conglomerado', 0.13, 0.17),
    ('Novo cálculo, amostragem', 0.14, 0.17),
    ('Novo cálculo, amostragem e intérpretes', 0.36, 0.48)]
ref = (0.13, 0.17)

fig, axs = plt.subplots(2, 2, figsize=(15 / 2.54, 10.5 / 2.54), gridspec_kw={'height_ratios': [7, 4], 'hspace': 0.45, 'wspace': 0.06},
                        sharey='row')
for j, niv in enumerate(('Nível 1', 'Nível 2')):
    ax = axs[0, j]; y = list(range(len(efe)))[::-1]
    ax.axvspan(-ref[j], ref[j], color='#D3D1C7', alpha=.6, lw=0)
    ax.axvline(0, color='#5F5E5A', lw=.6)
    for yi, (lab, a, b, c) in zip(y, efe):
        v = (a, b)[j]
        ax.barh(yi, v, height=.6, color=c)
        ax.text(v + (0.06 if v >= 0 else -0.06), yi, vir(v), va='center', ha='left' if v >= 0 else 'right', fontsize=8)
    ax.set_xlim(-4.4, 0.7); ax.set_yticks(y); ax.set_yticklabels([e[0] for e in efe])
    ax.set_title(f'({"ab"[j]}) Variação da acurácia global, {niv}', fontsize=8, loc='left')
    ax.set_xticks([-4, -3, -2, -1, 0]); ax.set_xticklabels(['−4', '−3', '−2', '−1', '0'])
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    ax = axs[1, j]; y = list(range(len(marg)))[::-1]
    for yi, (lab, a, b) in zip(y, marg):
        v = (a, b)[j]
        ax.barh(yi, v, height=.6, color=NC if 'Novo' in lab else (ES if 'E2' in lab else '#888780'))
        ax.text(v + 0.012, yi, f'±{v:.2f}'.replace('.', ','), va='center', fontsize=8)
    ax.set_xlim(0, 0.75); ax.set_yticks(y); ax.set_yticklabels([m[0] for m in marg])
    ax.set_xticks([0, .2, .4, .6]); ax.set_xticklabels(['0', '0,2', '0,4', '0,6'])
    ax.set_title(f'({"cd"[j]}) Margem de erro de 95%, {niv}', fontsize=8, loc='left')
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
from matplotlib.patches import Patch
fig.legend([Patch(color=AM), Patch(color=ES), Patch(color=NC), Patch(color='#D3D1C7')],
           ['desenho de amostragem', 'estimação', 'novo cálculo', 'margem de erro da reprodução'], loc='lower center', ncol=4,
           frameon=False, fontsize=8, bbox_to_anchor=(.55, 0.0), handlelength=1.2, columnspacing=1.2)
fig.subplots_adjust(left=0.37, right=0.98, top=0.95, bottom=0.12)
fig.savefig(OUT + '.png', dpi=300); fig.savefig(OUT + '.svg'); print('ok')
