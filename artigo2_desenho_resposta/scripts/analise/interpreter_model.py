import csv
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

path = r"./Region_Brazil_IIASA_auditado_biomes.csv"
rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))

name_map = {c: c for c in ["I1", "I2", "I3", "I4", "I5"]}  # base já com códigos
scenarios = [("Landsat","user_landsat","class_landsat"),
             ("Sentinel-2","user_sentinel","class_sentinel"),
             ("VHR","user_ge","class_ge"),
             ("Multifonte","user_ge_info","class_ge_info")]

records = []
for row in rows:
    tc = row["true class"].strip()
    biome = row.get("Biome","").strip()
    fid = row["fid"]
    if not tc or not biome or tc in ("mixed","Not sure"):
        continue
    for scen, ucol, ccol in scenarios:
        u = row[ucol].strip()
        if not u:
            continue
        person = name_map.get(u, u)
        val = row[ccol].strip()
        correct = 1 if val == tc else 0
        records.append({"fid": fid, "interpreter": person, "scenario": scen,
                         "class_": tc, "biome": biome, "correct": correct})

df = pd.DataFrame(records)
print("N observacoes no modelo:", len(df))
print(df.groupby("interpreter").size())

# fixed-effects logistic regression, cluster-robust SE by point (fid)
model = smf.logit("correct ~ C(interpreter, Treatment(reference='ANA')) + C(scenario, Treatment(reference='Landsat')) + C(class_) + C(biome)", data=df)
res_cluster = model.fit(disp=0, cov_type="cluster", cov_kwds={"groups": df["fid"]})
res = res_cluster

print("\n=== Coeficientes do intérprete (log-odds, ref=ANA), com erro-padrao cluster-robusto por ponto ===")
params = res_cluster.params
bse = res_cluster.bse
pvals = res_cluster.pvalues
conf = res_cluster.conf_int()
names = res.model.exog_names
for n in names:
    if "interpreter" in n:
        or_ = np.exp(params[n])
        lo, hi = np.exp(conf.loc[n])
        print(f"{n}: OR={or_:.2f}  IC95%=[{lo:.2f}-{hi:.2f}]  p={pvals[n]:.4f}")

# Predicted marginal accuracy per interpreter, holding scenario/class/biome at observed distribution (average marginal effect via predicted probabilities)
print("\n=== Acuracia media prevista por interprete (ajustada por cenario+classe+bioma) ===")
for person in df["interpreter"].unique():
    dtemp = df.copy()
    dtemp["interpreter"] = person
    pred = res.predict(dtemp)
    print(f"{person}: {100*pred.mean():.1f}%  (bruta observada: {100*df[df.interpreter==person]['correct'].mean():.1f}%, n={sum(df.interpreter==person)})")
