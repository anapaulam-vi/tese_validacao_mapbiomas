import csv, re
from collections import Counter, defaultdict

path = r"./Region_Brazil_IIASA_auditado_biomes.csv"

def categorize(reason):
    r = reason.strip().lower()
    if r == "":
        return "None"
    signals = set()
    if "mistake" in r:
        signals.add("Interpreter error")
    if "lack of" in r or "lack of data" in r or "no image" in r:
        signals.add("Lack of information")
    if "resolution" in r or "resolutin" in r:
        signals.add("Spatial resolution")
    if "mixed" in r or "mixel" in r or "mix" in r:
        signals.add("Mixed")
    if "change" in r:
        signals.add("Temporal change")
    if not signals:
        return "Others"
    if len(signals) == 1:
        return next(iter(signals))
    return "Combined"

rows = []
with open(path, encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    for row in reader:
        row["reason_cat"] = categorize(row["reason"])
        rows.append(row)

# 1) Overall distribution (excluding None)
overall = Counter(r["reason_cat"] for r in rows if r["reason_cat"] != "None")
total = sum(overall.values())
print("TOTAL casos com causa atribuida:", total)
for cat, n in overall.most_common():
    print(f"  {cat}: {n} ({100*n/total:.1f}%)")

# 2) By class (true class)
print("\n=== Por classe (true class) - top causa por classe ===")
by_class = defaultdict(Counter)
for r in rows:
    if r["reason_cat"] != "None":
        by_class[r["true class"].strip()][r["reason_cat"]] += 1
for cls, c in by_class.items():
    tot = sum(c.values())
    top = c.most_common(1)[0]
    print(f"{cls} (n={tot}): principal causa = {top[0]} {100*top[1]/tot:.1f}%  | dist: {dict(c)}")

# 3) Interpreter error cases - which classes and which confusion pairs
print("\n=== Interpreter error por classe (true class) ===")
ie_by_class = Counter()
for r in rows:
    if r["reason_cat"] == "Interpreter error":
        ie_by_class[r["true class"].strip()] += 1
for cls, n in ie_by_class.most_common():
    print(f"  {cls}: {n}")

# 4) By biome
print("\n=== Por bioma ===")
by_biome = defaultdict(Counter)
for r in rows:
    if r["reason_cat"] != "None":
        by_biome[r["Biome"].strip()][r["reason_cat"]] += 1
for biome, c in by_biome.items():
    tot = sum(c.values())
    print(f"{biome} (n={tot}):")
    for cat, n in c.most_common():
        print(f"    {cat}: {n} ({100*n/tot:.1f}%)")

print("\n=== Confusoes dentro de 'Interpreter error' (true_class -> fonte divergente) ===")
cols = ["class_ge_info", "class_ge", "class_sentinel", "class_landsat"]
pair_counts = Counter()
for r in rows:
    if r["reason_cat"] != "Interpreter error":
        continue
    tc = r["true class"].strip()
    for c in cols:
        val = r[c].strip() if r[c] else ""
        if val and val != tc:
            pair_counts[tuple(sorted([tc, val]))] += 1
for pair, n in pair_counts.most_common(10):
    print(f"  {pair}: {n}")

print("\n=== Causa por nivel de concordancia (agreement) ===")
by_agree = defaultdict(Counter)
for r in rows:
    if r["reason_cat"] != "None":
        by_agree[r["agreement"].strip()][r["reason_cat"]] += 1
for agree, c in sorted(by_agree.items(), key=lambda x:-sum(x[1].values())):
    tot = sum(c.values())
    print(f"{agree} (n={tot}):")
    for cat, n in c.most_common():
        print(f"    {cat}: {n} ({100*n/tot:.1f}%)")
