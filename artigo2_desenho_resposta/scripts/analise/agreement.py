import csv
from collections import defaultdict

path = r"./Region_Brazil_IIASA_auditado_biomes.csv"

cols = ["class_ge_info", "class_ge", "class_sentinel", "class_landsat"]
ref = "true class"

totals = defaultdict(int)
agree = {c: defaultdict(int) for c in cols}
overall_total = 0
overall_agree = {c: 0 for c in cols}

with open(path, encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    for row in reader:
        true_class = row[ref].strip()
        if not true_class:
            continue
        totals[true_class] += 1
        overall_total += 1
        for c in cols:
            val = row[c].strip() if row[c] else ""
            if val == true_class:
                agree[c][true_class] += 1
                overall_agree[c] += 1

classes = sorted(totals.keys())

print(f"Total registros com true class preenchida: {overall_total}\n")

header = ["true class", "n"] + cols
print(",".join(header))
for cls in classes:
    n = totals[cls]
    row_out = [cls, str(n)]
    for c in cols:
        pct = 100 * agree[c][cls] / n if n else 0
        row_out.append(f"{pct:.1f}%")
    print(",".join(row_out))

print("\nOverall (todas as classes):")
row_out = ["TOTAL", str(overall_total)]
for c in cols:
    pct = 100 * overall_agree[c] / overall_total if overall_total else 0
    row_out.append(f"{pct:.1f}%")
print(",".join(row_out))

print("\nPorcentagem TOTAL (media das 4 colunas) por classe:")
for cls in classes:
    n = totals[cls]
    total_agree = sum(agree[c][cls] for c in cols)
    pct = 100 * total_agree / (n*len(cols)) if n else 0
    print(f"{cls}: {pct:.1f}%  (n={n})")

print("\nDiscordancias por classe (contagem absoluta, somando as 4 colunas):")
disc_list = []
for cls in classes:
    n = totals[cls]
    total_comparisons = n*len(cols)
    total_agree = sum(agree[c][cls] for c in cols)
    total_disagree = total_comparisons - total_agree
    disc_list.append((cls, total_disagree, total_comparisons, n))

disc_list.sort(key=lambda x: -x[1])
for cls, disc, comp, n in disc_list:
    print(f"{cls}: {disc} discordancias de {comp} comparacoes (n={n} amostras, 4 fontes cada) -> {100*disc/comp:.1f}% discordancia")
