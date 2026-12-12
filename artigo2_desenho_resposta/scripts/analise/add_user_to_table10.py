import csv
from collections import defaultdict

path = r"./Region_Brazil_IIASA_auditado_biomes.csv"
rowlevel_path = r"./results\10_reason_decomposition_by_source_rowlevel.csv"

with open(path, encoding="utf-8-sig", newline="") as f:
    rd = csv.DictReader(f)
    raw_rows = {row["fid"]: row for row in rd}

name_map = {c: c for c in ["I1", "I2", "I3", "I4", "I5"]}  # base já com códigos

with open(rowlevel_path, encoding="utf-8-sig", newline="") as f:
    rd = csv.DictReader(f)
    rowlevel = list(rd)
    fieldnames = rd.fieldnames

new_fieldnames = fieldnames + ["landsat_user","sentinel_user","ge_user","ge_info_user"]

for r in rowlevel:
    raw = raw_rows.get(r["fid"], {})
    r["landsat_user"] = name_map.get(raw.get("user_landsat","").strip(), raw.get("user_landsat","").strip())
    r["sentinel_user"] = name_map.get(raw.get("user_sentinel","").strip(), raw.get("user_sentinel","").strip())
    r["ge_user"] = name_map.get(raw.get("user_ge","").strip(), raw.get("user_ge","").strip())
    r["ge_info_user"] = name_map.get(raw.get("user_ge_info","").strip(), raw.get("user_ge_info","").strip())

with open(rowlevel_path, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=new_fieldnames)
    w.writeheader()
    w.writerows(rowlevel)

# ---- summary with user breakdown ----
summary_path = r"./results\10_reason_decomposition_by_source_summary.csv"
counts = defaultdict(int)  # (source, user, cause) -> n
for r in rowlevel:
    pairs = [("Landsat", r["landsat_user"], r["landsat_cause"]),
             ("Sentinel", r["sentinel_user"], r["sentinel_cause"]),
             ("GE", r["ge_user"], r["ge_cause"]),
             ("GE_Info", r["ge_info_user"], r["ge_info_cause"])]
    for source, user, cause in pairs:
        if cause:
            counts[(source, user, cause)] += 1

# totals per source+user (denominator for pct)
source_user_totals = defaultdict(int)
for (source, user, cause), n in counts.items():
    source_user_totals[(source, user)] += n

with open(summary_path, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["source","user","cause","n","pct_within_source_user"])
    for (source, user, cause), n in sorted(counts.items(), key=lambda x: (x[0][0], x[0][1], -x[1])):
        tot = source_user_totals[(source, user)]
        w.writerow([source, user, cause, n, round(100*n/tot,1)])

print("Row-level updated:", rowlevel_path)
print("Summary updated (with user breakdown):", summary_path)
print("Total (source,user,cause) rows:", len(counts))
