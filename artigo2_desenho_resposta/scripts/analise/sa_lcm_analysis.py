import csv
import numpy as np
from collections import Counter, defaultdict

path = r"./Region_Brazil_IIASA_auditado_biomes.csv"
with open(path, encoding="utf-8-sig", newline="") as f:
    rd = csv.DictReader(f)
    rows = list(rd)

cols = ["class_landsat", "class_sentinel", "class_ge", "class_ge_info"]

# keep rows with all 4 present and a true class
data = []
for r in rows:
    vals = [r[c].strip() for c in cols]
    tc = r["true class"].strip()
    if all(vals) and tc:
        data.append((vals, tc))

print("N pontos com as 4 classificacoes + true class:", len(data))

classes = sorted(set(v for vals, tc in data for v in vals) | set(tc for _, tc in data))
K = len(classes)
cls_idx = {c: i for i, c in enumerate(classes)}
print("Classes:", classes)

N = len(data)
J = len(cols)  # 4 raters
X = np.array([[cls_idx[v] for v in vals] for vals, tc in data])  # N x J
TRUE = np.array([cls_idx[tc] for _, tc in data])

# ---------------- SA: majority vote (mode), tie-break = prefer GE_Info > GE > Sentinel > Landsat ----------------
tie_pref_order = [3, 2, 1, 0]  # index into cols: ge_info, ge, sentinel, landsat
sa_pred = np.zeros(N, dtype=int)
n_ties = 0
for i in range(N):
    counts = Counter(X[i])
    maxcount = max(counts.values())
    winners = [k for k, v in counts.items() if v == maxcount]
    if len(winners) == 1:
        sa_pred[i] = winners[0]
    else:
        n_ties += 1
        # tie-break using preference order of raters: pick the winner that appears earliest in preference
        for pref in tie_pref_order:
            if X[i, pref] in winners:
                sa_pred[i] = X[i, pref]
                break

print("Empates no voto majoritario (desempatados por preferencia GE_Info>GE>Sentinel>Landsat):", n_ties)

# ---------------- LCM: Dawid-Skene EM ----------------
# initialize with majority vote as starting "true class" estimate
np.random.seed(0)
z_init = sa_pred.copy()

def m_step(z_soft):
    # z_soft: N x K posterior probabilities
    # class prevalence
    pi = z_soft.sum(axis=0) / N
    pi = np.clip(pi, 1e-6, None)
    pi = pi / pi.sum()
    # confusion matrices per rater: conf[j, true_k, obs_k]
    conf = np.zeros((J, K, K))
    for j in range(J):
        for k in range(K):
            obs = X[:, j]
            # weighted counts of obs given z_soft[:,k]
            for o in range(K):
                conf[j, k, o] = np.sum(z_soft[:, k] * (obs == o))
            denom = conf[j, k, :].sum()
            if denom > 0:
                conf[j, k, :] /= denom
            else:
                conf[j, k, :] = 1.0 / K
    return pi, conf

def e_step(pi, conf):
    logp = np.zeros((N, K))
    for k in range(K):
        logp[:, k] = np.log(pi[k])
        for j in range(J):
            obs = X[:, j]
            probs = conf[j, k, obs]
            probs = np.clip(probs, 1e-9, None)
            logp[:, k] += np.log(probs)
    # softmax normalize
    m = logp.max(axis=1, keepdims=True)
    p = np.exp(logp - m)
    p = p / p.sum(axis=1, keepdims=True)
    return p

# init z_soft as one-hot of majority vote
z_soft = np.zeros((N, K))
z_soft[np.arange(N), z_init] = 1.0

for iteration in range(500):
    pi, conf = m_step(z_soft)
    z_soft_new = e_step(pi, conf)
    diff = np.abs(z_soft_new - z_soft).max()
    z_soft = z_soft_new
    if diff < 1e-6:
        break

lcm_pred = z_soft.argmax(axis=1)
print(f"EM convergiu em {iteration+1} iteracoes (diff final={diff:.2e})")

# rater accuracy implied by LCM confusion matrices (diagonal)
print("\nAcuracia implicita por fonte (diagonal media do LCM, ponderada pela prevalencia):")
for j, name in enumerate(["Landsat","Sentinel","GE","GE_Info"]):
    acc = sum(pi[k]*conf[j,k,k] for k in range(K))
    print(f"  {name}: {100*acc:.1f}%")

# ---------------- Compare SA vs LCM classifications ----------------
agree_sa_lcm = (sa_pred == lcm_pred)
n_agree = agree_sa_lcm.sum()
print(f"\nSA vs LCM concordam em {n_agree} de {N} pontos ({100*n_agree/N:.1f}%)")
print(f"Divergem em {N-n_agree} pontos ({100*(N-n_agree)/N:.1f}%)")

# where they diverge, which classes are involved
div_pairs = Counter()
for i in range(N):
    if not agree_sa_lcm[i]:
        pair = tuple(sorted([classes[sa_pred[i]], classes[lcm_pred[i]]]))
        div_pairs[pair] += 1
print("\nPrincipais pares de divergencia SA vs LCM:")
for pair, n in div_pairs.most_common(10):
    print(f"  {pair}: {n}")

# class-level divergence count (how many times each class involved in a disagreement)
class_div = Counter()
for i in range(N):
    if not agree_sa_lcm[i]:
        class_div[classes[sa_pred[i]]] += 1
        class_div[classes[lcm_pred[i]]] += 1
print("\nClasses mais envolvidas nas divergencias SA vs LCM:")
for cls, n in class_div.most_common(10):
    print(f"  {cls}: {n}")

# ---------------- Area estimates ----------------
AREA_TOTAL_KM2 = 8515767
def area_table(pred):
    counts = Counter(classes[p] for p in pred)
    out = {}
    for cls in classes:
        n = counts.get(cls, 0)
        prop = n / N
        area_ha = prop * AREA_TOTAL_KM2 * 100
        out[cls] = (n, prop, area_ha)
    return out

sa_area = area_table(sa_pred)
lcm_area = area_table(lcm_pred)

print("\n=== Estimativas de area por classe (SA vs LCM) ===")
print(f"{'Classe':30s} {'SA %':>8s} {'SA ha':>14s} {'LCM %':>8s} {'LCM ha':>14s} {'Dif pp':>8s}")
for cls in classes:
    n_sa, p_sa, a_sa = sa_area[cls]
    n_lcm, p_lcm, a_lcm = lcm_area[cls]
    print(f"{cls:30s} {100*p_sa:8.2f} {a_sa:14.0f} {100*p_lcm:8.2f} {a_lcm:14.0f} {100*(p_sa-p_lcm):8.2f}")

# ---------------- Accuracy metrics vs true class (OA, Quantity, Allocation) ----------------
def confusion_metrics(pred, true):
    cm = np.zeros((K, K))  # cm[true_k, pred_k]
    for i in range(N):
        cm[true[i], pred[i]] += 1
    cm_p = cm / N
    OA = np.trace(cm_p)
    Q = 0.0
    A = 0.0
    for k in range(K):
        p_k_dot = cm_p[k, :].sum()      # reference proportion for k (row = true)
        p_dot_k = cm_p[:, k].sum()      # predicted proportion for k (col = pred)
        p_kk = cm_p[k, k]
        Q += abs(p_dot_k - p_k_dot)
        A += 2 * min(p_dot_k - p_kk, p_k_dot - p_kk)
    Q /= 2
    A /= 2
    return OA, Q, A, cm_p

OA_sa, Q_sa, A_sa, cm_sa = confusion_metrics(sa_pred, TRUE)
OA_lcm, Q_lcm, A_lcm, cm_lcm = confusion_metrics(lcm_pred, TRUE)

print("\n=== Metricas de acuracia global (comparado a true class) ===")
print(f"SA:  OA={100*OA_sa:.1f}%  Quantity={100*Q_sa:.1f}%  Allocation={100*A_sa:.1f}%")
print(f"LCM: OA={100*OA_lcm:.1f}%  Quantity={100*Q_lcm:.1f}%  Allocation={100*A_lcm:.1f}%")

# per class biggest differences in area proportion between SA and LCM
diffs = [(cls, abs(sa_area[cls][1]-lcm_area[cls][1]), sa_area[cls][1], lcm_area[cls][1]) for cls in classes]
diffs.sort(key=lambda x: -x[1])
print("\nMaiores diferencas relativas de proporcao entre SA e LCM:")
for cls, d, psa, plcm in diffs[:5]:
    rel = 100*d/max(psa,plcm) if max(psa,plcm)>0 else 0
    print(f"  {cls}: SA={100*psa:.2f}% LCM={100*plcm:.2f}% dif={100*d:.2f}pp (rel {rel:.1f}%)")

# ---------------- Save outputs ----------------
out_class = r"./results\12_sa_lcm_area_comparison.csv"
with open(out_class, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["class","sa_n","sa_pct","sa_area_ha","lcm_n","lcm_pct","lcm_area_ha","diff_pp"])
    for cls in classes:
        n_sa, p_sa, a_sa = sa_area[cls]
        n_lcm, p_lcm, a_lcm = lcm_area[cls]
        w.writerow([cls, n_sa, round(100*p_sa,2), round(a_sa), n_lcm, round(100*p_lcm,2), round(a_lcm), round(100*(p_sa-p_lcm),2)])

out_point = r"./results\12_sa_lcm_point_level.csv"
with open(out_point, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["true_class","class_landsat","class_sentinel","class_ge","class_ge_info","sa_class","lcm_class","sa_correct","lcm_correct","sa_lcm_agree"])
    for i in range(N):
        vals, tc = data[i]
        w.writerow([tc, vals[0], vals[1], vals[2], vals[3],
                    classes[sa_pred[i]], classes[lcm_pred[i]],
                    int(sa_pred[i]==TRUE[i]), int(lcm_pred[i]==TRUE[i]),
                    int(sa_pred[i]==lcm_pred[i])])

out_metrics = r"./results\12_sa_lcm_accuracy_metrics.csv"
with open(out_metrics, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["method","overall_accuracy_pct","quantity_disagreement_pct","allocation_disagreement_pct"])
    w.writerow(["SA", round(100*OA_sa,1), round(100*Q_sa,1), round(100*A_sa,1)])
    w.writerow(["LCM", round(100*OA_lcm,1), round(100*Q_lcm,1), round(100*A_lcm,1)])

print("\nSaved:", out_class)
print("Saved:", out_point)
print("Saved:", out_metrics)
