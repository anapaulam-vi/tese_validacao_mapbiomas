import csv
from collections import defaultdict

path = r"./Region_Brazil_IIASA_auditado_biomes.csv"
with open(path, encoding="utf-8-sig", newline="") as f:
    rd = csv.DictReader(f)
    rows = list(rd)

name_map = {c: c for c in ["I1", "I2", "I3", "I4", "I5"]}  # base já com códigos

scenarios = [("Landsat","user_landsat","class_landsat"),
             ("Sentinel","user_sentinel","class_sentinel"),
             ("GE","user_ge","class_ge"),
             ("GE_Info","user_ge_info","class_ge_info")]

by_class = defaultdict(lambda: defaultdict(int))       # (person,cls) -> n / correct
by_biome = defaultdict(lambda: defaultdict(int))       # (person,biome)
by_scen_biome = defaultdict(lambda: defaultdict(int))  # (person,scen,biome)

for row in rows:
    tc = row["true class"].strip()
    biome = row.get("Biome","").strip()
    if not tc:
        continue
    for scen, ucol, ccol in scenarios:
        u = row[ucol].strip()
        if not u:
            continue
        person = name_map.get(u, u)
        val = row[ccol].strip()
        correct = 1 if val == tc else 0

        by_class[(person, tc)]["n"] += 1
        by_class[(person, tc)]["correct"] += correct

        if biome:
            by_biome[(person, biome)]["n"] += 1
            by_biome[(person, biome)]["correct"] += correct

            by_scen_biome[(person, scen, biome)]["n"] += 1
            by_scen_biome[(person, scen, biome)]["correct"] += correct

def dump(d, keys, path_out):
    with open(path_out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(list(keys) + ["n","n_correct","accuracy_pct"])
        for k, v in sorted(d.items()):
            acc = round(100*v["correct"]/v["n"],1) if v["n"] else 0
            w.writerow(list(k) + [v["n"], v["correct"], acc])

dump(by_class, ["interpreter","class"], r"./results\13_interpreter_accuracy_by_class.csv")
dump(by_biome, ["interpreter","biome"], r"./results\13_interpreter_accuracy_by_biome.csv")
dump(by_scen_biome, ["interpreter","scenario","biome"], r"./results\13_interpreter_accuracy_by_scenario_biome.csv")

print("Saved 3 files.")

# ---- print quick summary for chat ----
print("\n=== Acuracia por interprete x classe (combinando cenarios), n>=5 ===")
classes = sorted(set(k[1] for k in by_class))
for cls in classes:
    accs = {}
    for (p, c), v in by_class.items():
        if c == cls and v["n"] >= 5:
            accs[p] = 100*v["correct"]/v["n"]
    if len(accs) >= 2:
        best = max(accs, key=accs.get); worst = min(accs, key=accs.get)
        print(f"{cls}: {accs[worst]:.1f}%({worst}) a {accs[best]:.1f}%({best})  | {({k:round(v,1) for k,v in sorted(accs.items(), key=lambda x:-x[1])})}")

print("\n=== Acuracia por interprete x bioma (combinando cenarios) ===")
biomes = sorted(set(k[1] for k in by_biome))
for b in biomes:
    accs = {}
    for (p, bb), v in by_biome.items():
        if bb == b and v["n"] >= 5:
            accs[p] = 100*v["correct"]/v["n"]
    if len(accs) >= 2:
        best = max(accs, key=accs.get); worst = min(accs, key=accs.get)
        print(f"{b}: {accs[worst]:.1f}%({worst}) a {accs[best]:.1f}%({best}) | {({k:round(v,1) for k,v in sorted(accs.items(), key=lambda x:-x[1])})}")
