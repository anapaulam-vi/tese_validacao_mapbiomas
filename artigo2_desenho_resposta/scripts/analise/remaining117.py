import csv
from collections import Counter

path = r"./Region_Brazil_IIASA_auditado_biomes.csv"
with open(path, encoding="utf-8-sig", newline="") as f:
    rd = csv.DictReader(f)
    rows = list(rd)

def signals_of(r):
    r = r.strip().lower()
    s = set()
    if "mistake" in r: s.add("Interpreter error")
    if "lack of" in r or "no image" in r: s.add("Lack of information")
    if "resolution" in r or "resolutin" in r: s.add("Spatial resolution")
    if "mixed" in r or "mixel" in r or "mix" in r: s.add("Mixed")
    if "change" in r: s.add("Temporal change")
    return s

by_nsources = Counter()
patterns = Counter()
for row in rows:
    tc = row["true class"].strip()
    sig = signals_of(row["reason"])
    if not sig:
        continue
    diverging = []
    for label, col in [("Landsat","class_landsat"),("Sentinel","class_sentinel"),("GE","class_ge"),("GE_Info","class_ge_info")]:
        if row[col].strip() != tc:
            diverging.append(label)
    if len(diverging) < 2 or len(sig) < 2:
        continue
    if len(diverging) == 2 and len(sig) == 2:
        continue  # already resolved via lookup
    by_nsources[(len(diverging), len(sig))] += 1
    key = (tuple(sorted(diverging)), tuple(sorted(sig)))
    patterns[key] += 1

print("Distribuicao por (n_fontes, n_causas):")
for k, v in sorted(by_nsources.items()):
    print(f"  {k[0]} fontes divergentes, {k[1]} causas: {v} casos")
print()
print("Total padroes unicos remanescentes:", len(patterns))
print("Total casos remanescentes:", sum(patterns.values()))
print()
for (divs, sig), n in sorted(patterns.items(), key=lambda x:-x[1]):
    print(f"n={n:3d} | fontes({len(divs)}): {','.join(divs):35s} | causas({len(sig)}): {' + '.join(sig)}")
