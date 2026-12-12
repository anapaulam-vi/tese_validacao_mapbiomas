import csv, json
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

cell = defaultdict(lambda: {"n":0,"correct":0})

for row in rows:
    tc = row["true class"].strip()
    biome = row.get("Biome","").strip()
    if not tc or not biome or tc in ("mixed","Not sure"):
        continue
    for scen, ucol, ccol in scenarios:
        u = row[ucol].strip()
        if not u:
            continue
        person = name_map.get(u, u)
        val = row[ccol].strip()
        correct = 1 if val == tc else 0
        key = (person, scen, biome, tc)
        cell[key]["n"] += 1
        cell[key]["correct"] += correct

records = []
for (person, scen, biome, cls), v in cell.items():
    records.append({"interpreter": person, "scenario": scen, "biome": biome, "class": cls,
                     "n": v["n"], "correct": v["correct"]})

out = r"./results/interpreter_full.json"
with open(out, "w", encoding="utf-8") as f:
    json.dump(records, f)

print("records:", len(records))
print("saved:", out)

interpreters = sorted(set(r["interpreter"] for r in records))
classes = sorted(set(r["class"] for r in records))
biomes = sorted(set(r["biome"] for r in records))
scens = ["Landsat","Sentinel","GE","GE_Info"]
print("interpreters:", interpreters)
print("classes:", classes)
print("biomes:", biomes)
print("scenarios:", scens)
