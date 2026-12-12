import csv
from collections import defaultdict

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

resolved = [
(("Landsat","Sentinel"),("Interpreter error","Spatial resolution"),{"Landsat":"Spatial resolution","Sentinel":"Interpreter error"}),
(("Landsat","Sentinel"),("Lack of information","Spatial resolution"),{"Landsat":"Spatial resolution","Sentinel":"Lack of information"}),
(("Landsat","Sentinel"),("Interpreter error","Lack of information"),{"Landsat":"Interpreter error","Sentinel":"Lack of information"}),
(("GE","Landsat"),("Lack of information","Spatial resolution"),{"GE":"Lack of information","Landsat":"Spatial resolution"}),
(("GE","Landsat"),("Interpreter error","Lack of information"),{"GE":"Lack of information","Landsat":"Interpreter error"}),
(("GE","Sentinel"),("Mixed","Spatial resolution"),{"GE":"Mixed","Sentinel":"Spatial resolution"}),
(("GE","Sentinel"),("Interpreter error","Lack of information"),{"GE":"Lack of information","Sentinel":"Interpreter error"}),
(("Landsat","Sentinel"),("Mixed","Spatial resolution"),{"Landsat":"Spatial resolution","Sentinel":"Mixed"}),
(("GE_Info","Landsat"),("Interpreter error","Lack of information"),{"GE_Info":"Interpreter error","Landsat":"Lack of information"}),
(("GE","Landsat"),("Interpreter error","Spatial resolution"),{"GE":"Interpreter error","Landsat":"Spatial resolution"}),
(("GE_Info","Landsat"),("Interpreter error","Spatial resolution"),{"GE_Info":"Interpreter error","Landsat":"Spatial resolution"}),
(("GE_Info","Landsat"),("Mixed","Spatial resolution"),{"GE_Info":"Mixed","Landsat":"Spatial resolution"}),
(("GE","GE_Info"),("Interpreter error","Mixed"),{"GE":"Mixed","GE_Info":"Interpreter error"}),
(("GE","Landsat"),("Mixed","Spatial resolution"),{"GE":"Mixed","Landsat":"Spatial resolution"}),
(("GE_Info","Sentinel"),("Mixed","Spatial resolution"),{"GE_Info":"Mixed","Sentinel":"Spatial resolution"}),
(("GE","Sentinel"),("Lack of information","Spatial resolution"),{"GE":"Spatial resolution","Sentinel":"Lack of information"}),
(("GE","GE_Info"),("Interpreter error","Lack of information"),{"GE":"Lack of information","GE_Info":"Interpreter error"}),
(("GE_Info","Sentinel"),("Lack of information","Mixed"),{"GE_Info":"Mixed","Sentinel":"Lack of information"}),
(("GE","GE_Info"),("Interpreter error","Temporal change"),{"GE":"Temporal change","GE_Info":"Interpreter error"}),
(("GE","Landsat"),("Interpreter error","Mixed"),{"GE":"Mixed","Landsat":"Interpreter error"}),
(("GE_Info","Sentinel"),("Interpreter error","Spatial resolution"),{"GE_Info":"Interpreter error","Sentinel":"Spatial resolution"}),
(("GE","Sentinel"),("Interpreter error","Spatial resolution"),{"GE":"Interpreter error","Sentinel":"Spatial resolution"}),
(("Landsat","Sentinel"),("Lack of information","Temporal change"),{"Landsat":"Temporal change","Sentinel":"Lack of information"}),
(("GE","GE_Info"),("Lack of information","Temporal change"),{"GE":"Lack of information","GE_Info":"Temporal change"}),
(("GE_Info","Sentinel"),("Lack of information","Temporal change"),{"GE_Info":"Temporal change","Sentinel":"Lack of information"}),
(("GE","Landsat"),("Interpreter error","Temporal change"),{"GE":"Temporal change","Landsat":"Interpreter error"}),
(("GE","Sentinel"),("Lack of information","Mixed"),{"GE":"Mixed","Sentinel":"Lack of information"}),
(("Landsat","Sentinel"),("Lack of information","Mixed"),{"Landsat":"Lack of information","Sentinel":"Mixed"}),
(("GE_Info","Landsat"),("Interpreter error","Temporal change"),{"GE_Info":"Interpreter error","Landsat":"Temporal change"}),
(("GE","Sentinel"),("Interpreter error","Mixed"),{"GE":"Mixed","Sentinel":"Interpreter error"}),
]
lookup = {}
for srcs, causes, mapping in resolved:
    lookup[(tuple(sorted(srcs)), tuple(sorted(causes)))] = mapping

per_source = defaultdict(lambda: defaultdict(int))
unresolved = 0
resolved_count = 0

for row in rows:
    tc = row["true class"].strip()
    sig = signals_of(row["reason"])
    if not sig:
        continue
    diverging = []
    for label, col in [("Landsat","class_landsat"),("Sentinel","class_sentinel"),("GE","class_ge"),("GE_Info","class_ge_info")]:
        if row[col].strip() != tc:
            diverging.append(label)
    if len(diverging) == 0:
        continue
    if len(diverging) == 1:
        for c in sig:
            per_source[diverging[0]][c] += 1
        resolved_count += 1
    elif len(diverging) >= 2 and len(sig) == 1:
        c = next(iter(sig))
        for d in diverging:
            per_source[d][c] += 1
        resolved_count += 1
    elif len(diverging) == 2 and len(sig) == 2:
        key = (tuple(sorted(diverging)), tuple(sorted(sig)))
        if key in lookup:
            m = lookup[key]
            for src, c in m.items():
                per_source[src][c] += 1
            resolved_count += 1
        else:
            unresolved += 1
    else:
        unresolved += 1

print("Casos resolvidos:", resolved_count)
print("Casos NAO resolvidos (3+ fontes ou 3+ causas):", unresolved)
print()
for src in ["Landsat","Sentinel","GE","GE_Info"]:
    d = per_source[src]
    tot = sum(d.values())
    print(f"{src} (n={tot} atribuicoes de causa):")
    for cause, n in sorted(d.items(), key=lambda x:-x[1]):
        print(f"    {cause}: {n} ({100*n/tot:.1f}%)")
    print()
