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

# long format: interpreter, scenario, class, n, correct
detail = defaultdict(lambda: defaultdict(int))  # (person,scenario,cls) -> {'n':..,'correct':..}

for row in rows:
    tc = row["true class"].strip()
    if not tc:
        continue
    for scen, ucol, ccol in scenarios:
        u = row[ucol].strip()
        if not u:
            continue
        person = name_map.get(u, u)
        val = row[ccol].strip()
        correct = 1 if val == tc else 0
        key = (person, scen, tc)
        detail[key]["n"] += 1
        detail[key]["correct"] += correct

out1 = r"./results\11_interpreter_accuracy_by_scenario_class.csv"
with open(out1, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["interpreter","scenario","class","n","n_correct","accuracy_pct"])
    for (person, scen, cls), d in sorted(detail.items()):
        acc = round(100*d["correct"]/d["n"], 1)
        w.writerow([person, scen, cls, d["n"], d["correct"], acc])

# overall per interpreter (all scenarios+classes combined)
overall = defaultdict(lambda: defaultdict(int))
for row in rows:
    tc = row["true class"].strip()
    if not tc:
        continue
    for scen, ucol, ccol in scenarios:
        u = row[ucol].strip()
        if not u:
            continue
        person = name_map.get(u, u)
        val = row[ccol].strip()
        correct = 1 if val == tc else 0
        overall[person]["n"] += 1
        overall[person]["correct"] += correct

out2 = r"./results\11_interpreter_accuracy_overall.csv"
with open(out2, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["interpreter","n","n_correct","accuracy_pct"])
    for person, d in sorted(overall.items(), key=lambda x: -x[1]["correct"]/x[1]["n"]):
        acc = round(100*d["correct"]/d["n"], 1)
        w.writerow([person, d["n"], d["correct"], acc])

# per interpreter x scenario (combining classes)
by_scenario = defaultdict(lambda: defaultdict(int))
for row in rows:
    tc = row["true class"].strip()
    if not tc:
        continue
    for scen, ucol, ccol in scenarios:
        u = row[ucol].strip()
        if not u:
            continue
        person = name_map.get(u, u)
        val = row[ccol].strip()
        correct = 1 if val == tc else 0
        by_scenario[(person,scen)]["n"] += 1
        by_scenario[(person,scen)]["correct"] += correct

out3 = r"./results\11_interpreter_accuracy_by_scenario.csv"
with open(out3, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["interpreter","scenario","n","n_correct","accuracy_pct"])
    for (person,scen), d in sorted(by_scenario.items()):
        acc = round(100*d["correct"]/d["n"], 1)
        w.writerow([person, scen, d["n"], d["correct"], acc])

print("Saved:", out1)
print("Saved:", out2)
print("Saved:", out3)
