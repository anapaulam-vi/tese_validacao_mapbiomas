import csv
from collections import defaultdict, Counter

path = r"./Region_Brazil_IIASA_auditado_biomes.csv"
cols = ["class_ge_info", "class_ge", "class_sentinel", "class_landsat"]
ref = "true class"

pair_counts = Counter()  # (true, predicted) -> count, across all 4 columns combined
grassland_confusions = Counter()

with open(path, encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    for row in reader:
        true_class = row[ref].strip()
        if not true_class:
            continue
        for c in cols:
            val = row[c].strip() if row[c] else ""
            if val and val != true_class:
                pair_counts[(true_class, val)] += 1
                if true_class == "Grassland":
                    grassland_confusions[val] += 1

print("Top pares de confusao (true_class -> predicted), somando as 4 fontes:")
for (t,p), n in pair_counts.most_common(15):
    print(f"{t} -> {p}: {n}")

print("\nGrassland: para o que foi confundida (contagem e % do total de discordancias de Grassland=636):")
total_gl = sum(grassland_confusions.values())
for cls, n in grassland_confusions.most_common():
    print(f"{cls}: {n} ({100*n/total_gl:.1f}%)")
print("total:", total_gl)
