# -*- coding: utf-8 -*-
"""rev318 (12/12/2026): Figura 3.7 do Artigo 2 refeita a pedido do parecer crítico: os cenários são categorias, então
pontos com intervalo de confiança de 95% (estimativas ponderadas, 20_estimativas_ponderadas.csv), sem linhas ligando os
cenários; ES e EA lado a lado em cada cenário. 15 cm, 8 pt, vírgula decimal. Saída: figuras_artigo2/rev318/F3_7_es_ea_classe.png"""
import os, sys
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'figuras_artigo2_rev245.py'), encoding='utf-8').read()
exec(src.split('# ---- A:')[0])
OUT = os.path.join(BASE, 'figuras_artigo2', 'rev318'); os.makedirs(OUT, exist_ok=True)
fig, axes = plt.subplots(2, 4, figsize=(LARG, 4.1), sharey=True, sharex=True)
for ax, k in zip(axes.flat, ORDC):
    x = np.arange(4)
    for tipo, dx, cor, mk, lab in (('ES', -0.14, '#2a78d6', 'o', 'Sensibilidade do avaliador (ES)'),
                                   ('EA', 0.14, '#eb6834', 's', 'Acurácia do avaliador (EA)')):
        v = np.array([est(tipo, k, c) for c in CEN])
        ax.errorbar(x + dx, v[:, 0], yerr=[v[:, 0] - v[:, 1], v[:, 2] - v[:, 0]], fmt=mk, color=cor, ms=3.2,
                    lw=1.0, capsize=0, ls='none', label=lab)
    ax.set_title(CLS[k], fontsize=7.5); ax.set_xticks(x, ['L', 'S2', 'VHR', 'M']); ax.set_ylim(0, 100); ax.set_xlim(-0.5, 3.5)
    ax.yaxis.set_major_formatter(FMT); ax.grid(axis='y', color=GRID, lw=0.6); ax.set_axisbelow(True)
    ax.tick_params(labelsize=7)
for ax in axes[:, 0]: ax.set_ylabel('%')
h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h, l, ncol=2, frameon=False, loc='lower center', bbox_to_anchor=(0.5, -0.04))
fig.text(0.5, -0.09, 'L = Landsat; S2 = Sentinel-2; M = Multifonte. Barras: intervalo de confiança de 95%.', ha='center', color=INK2, fontsize=7)
fig.tight_layout(h_pad=0.6, w_pad=0.4)
salvar(fig, 'F3_7_es_ea_classe')
