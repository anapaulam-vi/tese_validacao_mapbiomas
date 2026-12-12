import csv
from collections import defaultdict, Counter

path = r"./Region_Brazil_IIASA_auditado_biomes.csv"
with open(path, encoding="utf-8-sig", newline="") as f:
    rd = csv.DictReader(f)
    rows = list(rd)

# person identity resolved across the 4 user_* columns (short name <-> email)
name_map = {c: c for c in ["I1", "I2", "I3", "I4", "I5"]}  # base já com códigos

scenarios = [("Landsat","user_landsat","class_landsat"),
             ("Sentinel","user_sentinel","class_sentinel"),
             ("GE","user_ge","class_ge"),
             ("GE_Info","user_ge_info","class_ge_info")]

# overall accuracy per person (combined across all 4 scenarios)
person_correct = defaultdict(int)
person_total = defaultdict(int)
# per person x scenario
person_scenario_correct = defaultdict(lambda: defaultdict(int))
person_scenario_total = defaultdict(lambda: defaultdict(int))
# per person x class
person_class_correct = defaultdict(lambda: defaultdict(int))
person_class_total = defaultdict(lambda: defaultdict(int))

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
        person_correct[person] += correct
        person_total[person] += 1
        person_scenario_correct[person][scen] += correct
        person_scenario_total[person][scen] += 1
        person_class_correct[person][tc] += correct
        person_class_total[person][tc] += 1

print("=== Acuracia GERAL por interprete (combinando os 4 cenarios) ===")
overall = {}
for p in sorted(person_total):
    acc = 100*person_correct[p]/person_total[p]
    overall[p] = acc
    print(f"{p}: {acc:.1f}%  (n={person_total[p]})")

print()
print("=== Acuracia por interprete x cenario ===")
for p in sorted(person_total):
    print(p)
    for scen,_,_ in scenarios:
        tot = person_scenario_total[p][scen]
        if tot:
            acc = 100*person_scenario_correct[p][scen]/tot
            print(f"    {scen}: {acc:.1f}% (n={tot})")

print()
print("=== Amplitude por cenario (max-min entre os 5 interpretes) ===")
for scen,_,_ in scenarios:
    accs = {}
    for p in person_total:
        tot = person_scenario_total[p][scen]
        if tot:
            accs[p] = 100*person_scenario_correct[p][scen]/tot
    if accs:
        best = max(accs, key=accs.get)
        worst = min(accs, key=accs.get)
        print(f"{scen}: {accs[worst]:.1f}% ({worst}) a {accs[best]:.1f}% ({best})  amplitude={accs[best]-accs[worst]:.1f}pp")
        print("   ", {k: round(v,1) for k,v in sorted(accs.items(), key=lambda x:-x[1])})

print()
print("=== Acuracia por interprete x classe (combinando cenarios) ===")
classes = set()
for p in person_class_total:
    classes.update(person_class_total[p].keys())
for cls in sorted(classes):
    accs = {}
    for p in person_class_total:
        tot = person_class_total[p].get(cls,0)
        if tot >= 5:
            accs[p] = 100*person_class_correct[p][cls]/tot
    if len(accs) >= 2:
        best = max(accs, key=accs.get)
        worst = min(accs, key=accs.get)
        print(f"{cls}: amplitude {accs[worst]:.1f}%({worst}) - {accs[best]:.1f}%({best}) = {accs[best]-accs[worst]:.1f}pp | {({k:round(v,1) for k,v in accs.items()})}")
