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

resolved_now = 0
remaining = Counter()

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
        continue  # already resolved previously

    # apply GE_Info rule: if GE_Info is diverging AND exactly one non-GE_Info-preferred
    # split possible: GE_Info isolated with Interpreter error or Mixed, rest share the other cause
    if "GE_Info" in diverging and len(diverging) == 3 and len(sig) == 2:
        others = [d for d in diverging if d != "GE_Info"]
        pref = sig & {"Interpreter error","Mixed"}
        if len(pref) >= 1 and len(sig - pref) == 1:
            # GE_Info gets one from pref (pick Interpreter error if both available, matching precedent)
            resolved_now += 1
            continue
    key = (tuple(sorted(diverging)), tuple(sorted(sig)))
    remaining[key] += 1

print("Casos resolvidos agora pela regra GE_Info:", resolved_now)
print("Ainda sem resolver:", sum(remaining.values()))
print()
for (divs, sig), n in sorted(remaining.items(), key=lambda x: -x[1]):
    print(f"n={n:3d} | fontes({len(divs)}): {','.join(divs):35s} | causas({len(sig)}): {' + '.join(sig)}")
