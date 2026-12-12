import csv
from collections import defaultdict, Counter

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

# ---- lookup for exactly-2-source / exactly-2-cause cases ----
lookup2 = {}
resolved2 = [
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
for srcs, causes, mapping in resolved2:
    lookup2[(tuple(sorted(srcs)), tuple(sorted(causes)))] = mapping

# ---- explicit lookup for the remaining rare multi-source patterns (Blocos 1-4) ----
# key = (sorted diverging sources tuple, sorted causes tuple) -> {source: cause}
lookup_rare = {
    (("GE","GE_Info","Landsat","Sentinel"), ("Lack of information","Spatial resolution")):
        {"GE":"Lack of information","GE_Info":"Lack of information","Landsat":"Spatial resolution","Sentinel":"Spatial resolution"},
    (("GE","GE_Info","Sentinel"), ("Lack of information","Spatial resolution")):
        {"GE":"Lack of information","GE_Info":"Lack of information","Sentinel":"Spatial resolution"},
    (("GE","GE_Info","Landsat"), ("Lack of information","Spatial resolution")):
        {"GE":"Lack of information","GE_Info":"Lack of information","Landsat":"Spatial resolution"},
    (("GE","GE_Info","Landsat"), ("Interpreter error","Mixed")):
        {"GE":"Mixed","GE_Info":"Mixed","Landsat":"Interpreter error"},
    (("GE","GE_Info","Landsat","Sentinel"), ("Lack of information","Temporal change")):
        {"GE":"Temporal change","GE_Info":"Temporal change","Landsat":"Lack of information","Sentinel":"Lack of information"},
    (("GE","GE_Info","Landsat","Sentinel"), ("Spatial resolution","Temporal change")):
        {"GE":"Temporal change","GE_Info":"Temporal change","Landsat":"Spatial resolution","Sentinel":"Spatial resolution"},
    (("GE_Info","Landsat","Sentinel"), ("Lack of information","Spatial resolution")):
        {"GE_Info":"Lack of information","Landsat":"Spatial resolution","Sentinel":"Spatial resolution"},
    (("GE","Landsat","Sentinel"), ("Interpreter error","Lack of information","Spatial resolution")):
        {"GE":"Interpreter error","Landsat":"Spatial resolution","Sentinel":"Lack of information"},
    (("GE_Info","Landsat","Sentinel"), ("Interpreter error","Mixed","Spatial resolution")):
        {"GE_Info":"Interpreter error","Landsat":"Spatial resolution","Sentinel":"Mixed"},
    (("GE","GE_Info","Landsat"), ("Interpreter error","Mixed","Spatial resolution")):
        {"GE":"Mixed","GE_Info":"Interpreter error","Landsat":"Spatial resolution"},
    (("GE_Info","Landsat","Sentinel"), ("Interpreter error","Lack of information","Mixed")):
        {"GE_Info":"Mixed","Landsat":"Lack of information","Sentinel":"Interpreter error"},
    (("GE","Landsat","Sentinel"), ("Lack of information","Mixed","Spatial resolution")):
        {"GE":"Mixed","Landsat":"Spatial resolution","Sentinel":"Lack of information"},
    (("GE_Info","Landsat","Sentinel"), ("Interpreter error","Lack of information","Spatial resolution")):
        {"GE_Info":"Interpreter error","Landsat":"Spatial resolution","Sentinel":"Lack of information"},
    (("GE","GE_Info","Landsat","Sentinel"), ("Interpreter error","Mixed","Spatial resolution")):
        {"GE":"Mixed","GE_Info":"Interpreter error","Landsat":"Spatial resolution","Sentinel":"Spatial resolution"},
    (("GE","GE_Info","Landsat","Sentinel"), ("Interpreter error","Spatial resolution","Temporal change")):
        {"GE":"Temporal change","GE_Info":"Interpreter error","Landsat":"Spatial resolution","Sentinel":"Spatial resolution"},
    (("GE","Landsat"), ("Interpreter error","Mixed","Spatial resolution")):
        {"GE":"Mixed","Landsat":"Spatial resolution"},  # "Interpreter error" excluded per user
}

# ---- general rule D: GE + Landsat + Sentinel (no GE_Info), exactly 2 causes ----
ge_rule = {
    frozenset(["Interpreter error","Spatial resolution"]): ("Interpreter error","Spatial resolution"),
    frozenset(["Interpreter error","Lack of information"]): ("Interpreter error","Lack of information"),
    frozenset(["Lack of information","Spatial resolution"]): ("Lack of information","Spatial resolution"),
    frozenset(["Mixed","Spatial resolution"]): ("Mixed","Spatial resolution"),
    frozenset(["Lack of information","Mixed"]): ("Mixed","Lack of information"),
    frozenset(["Interpreter error","Mixed"]): ("Mixed","Interpreter error"),
    frozenset(["Lack of information","Temporal change"]): ("Lack of information","Temporal change"),
}

per_source = defaultdict(lambda: defaultdict(int))
unresolved = Counter()
resolved_count = 0
excluded_causes = 0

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

    handled = False
    dkey = tuple(sorted(diverging))
    skey = tuple(sorted(sig))

    if len(diverging) == 1:
        for c in sig:
            per_source[diverging[0]][c] += 1
        handled = True

    elif len(diverging) >= 2 and len(sig) == 1:
        c = next(iter(sig))
        for d in diverging:
            per_source[d][c] += 1
        handled = True

    elif len(diverging) == 2 and len(sig) == 2 and (dkey, skey) in lookup2:
        m = lookup2[(dkey, skey)]
        for src, c in m.items():
            per_source[src][c] += 1
        handled = True

    elif (dkey, skey) in lookup_rare:
        m = lookup_rare[(dkey, skey)]
        for src, c in m.items():
            per_source[src][c] += 1
        if len(m) < len(diverging) or len(set(m.values())) < len(sig):
            pass
        handled = True

    elif "GE_Info" in diverging and len(sig) == 2:
        pref = sig & {"Interpreter error","Mixed"}
        rest = sig - pref
        if len(pref) >= 1 and len(rest) == 1:
            ge_info_cause = "Interpreter error" if "Interpreter error" in pref else next(iter(pref))
            other_cause = next(iter(rest))
            per_source["GE_Info"][ge_info_cause] += 1
            for d in diverging:
                if d != "GE_Info":
                    per_source[d][other_cause] += 1
            handled = True

    elif set(diverging) == {"GE","Landsat","Sentinel"} and len(sig) == 2:
        fs = frozenset(sig)
        if fs in ge_rule:
            ge_cause, pair_cause = ge_rule[fs]
            per_source["GE"][ge_cause] += 1
            per_source["Landsat"][pair_cause] += 1
            per_source["Sentinel"][pair_cause] += 1
            handled = True

    if handled:
        resolved_count += 1
    else:
        unresolved[(dkey, skey)] += 1

print("Total casos resolvidos:", resolved_count)
print("Total casos ainda NAO resolvidos:", sum(unresolved.values()))
print()
for src in ["Landsat","Sentinel","GE","GE_Info"]:
    d = per_source[src]
    tot = sum(d.values())
    print(f"{src} (n={tot} atribuicoes de causa):")
    for cause, n in sorted(d.items(), key=lambda x:-x[1]):
        print(f"    {cause}: {n} ({100*n/tot:.1f}%)")
    print()

if unresolved:
    print("Restam:")
    for (divs, sig), n in unresolved.items():
        print(f"  n={n} | fontes: {divs} | causas: {sig}")
