"""ESG Rating Desk, Phase 1 verification. Every number quoted in the app or docs is computed here.

Writes docs/verified_numbers_esg.json (for tests) and docs/verified_numbers_esg.md.
Run:  python scripts/verify_numbers_esg.py
(Named *_esg while the EV Decision Desk files still exist on this branch; renamed in Phase 2.)
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer, make_column_selector
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine import raters as R  # noqa: E402

SEED, CUT = 42, R.CUTOFF
TARGET, LEAK = "Rater_A_Score", R.LEAK_COL
DROP = ["Company_ID", "Rater_A_Score", "Rater_B_Score"]


def load():
    this = pd.read_csv(ROOT / "data/companies.csv")
    nxt = pd.read_csv(ROOT / "data/next_year.csv")
    return this, nxt


def X(df, leak=False):
    cols = [c for c in df.columns if c not in DROP and (leak or c != LEAK)]
    return df[cols]


def build(kind="tree", missing="median_flag", depth=5, min_leaf=1):
    if missing == "zero":
        num_imp = SimpleImputer(strategy="constant", fill_value=0)
    else:
        num_imp = SimpleImputer(strategy="median", add_indicator=(missing == "median_flag"))
    num = [num_imp] + ([StandardScaler()] if kind == "linear" else [])
    pre = ColumnTransformer([
        ("num", make_pipeline(*num), make_column_selector(dtype_include="number")),
        ("cat", make_pipeline(SimpleImputer(strategy="most_frequent"),
                              OneHotEncoder(handle_unknown="ignore")),
         make_column_selector(dtype_exclude="number")),
    ])
    est = {"tree": DecisionTreeRegressor(max_depth=depth, min_samples_leaf=min_leaf, random_state=SEED),
           "linear": LinearRegression()}[kind]
    return Pipeline([("prep", pre), ("model", est)])


def metrics(y, p):
    inc_true, inc_pred = y >= CUT, p >= CUT
    return {"rmse": round(float(np.sqrt(mean_squared_error(y, p))), 3),
            "mae": round(float(mean_absolute_error(y, p)), 3),
            "r2": round(float(r2_score(y, p)), 4),
            "shortlist_accuracy": round(float((inc_true == inc_pred).mean()), 4),
            "wrongly_included": int((~inc_true & inc_pred).sum()),
            "wrongly_excluded": int((inc_true & ~inc_pred).sum())}


def fit_eval(tr, va, nxt, leak=False, missing="median_flag", **kw):
    m = build(missing=missing, **kw)
    fit_rows = tr.dropna(subset=["Water_Intensity", "LTIFR"]) if missing == "drop" else tr
    m.fit(X(fit_rows, leak), fit_rows[TARGET])
    return m, {"rows_used": len(fit_rows),
               "train": metrics(fit_rows[TARGET], m.predict(X(fit_rows, leak))),
               "validation": metrics(va[TARGET], m.predict(X(va, leak))),
               "next_year": metrics(nxt[TARGET], m.predict(X(nxt, leak)))}


def main():
    this, nxt = load()
    tr, va = train_test_split(this, test_size=0.25, random_state=SEED)
    a, b = this[TARGET], this["Rater_B_Score"]
    out = {"rows": {"companies": len(this), "train": len(tr), "validation": len(va), "next_year": len(nxt)}}

    # 1. Target distribution
    out["rater_a"] = {"mean": round(float(a.mean()), 2), "sd": round(float(a.std()), 2),
                      "share_at_or_above_cutoff": round(float((a >= CUT).mean()), 4),
                      "next_year_mean": round(float(nxt[TARGET].mean()), 2)}
    out["missing_share"] = {c: round(float(this[c].isna().mean()), 4) for c in ["Water_Intensity", "LTIFR"]}
    # 2. Rater divergence
    sa, sb = set(this.index[a >= CUT]), set(this.index[b >= CUT])
    nA, nB = set(nxt.index[nxt[TARGET] >= CUT]), set(nxt.index[nxt["Rater_B_Score"] >= CUT])
    out["raters"] = {"corr_a_b": round(float(np.corrcoef(a, b)[0, 1]), 4),
                     "shortlist_a": len(sa), "shortlist_b": len(sb), "both": len(sa & sb),
                     "share_of_a_also_on_b": round(len(sa & sb) / len(sa), 4),
                     "next_year_corr_a_b": round(float(np.corrcoef(nxt[TARGET], nxt["Rater_B_Score"])[0, 1]), 4),
                     "next_year_share_of_a_also_on_b": round(len(nA & nB) / len(nA), 4)}
    # 3. Depth curve
    curve = []
    for d in range(1, 16):
        _, r = fit_eval(tr, va, nxt, depth=d)
        curve.append({"depth": d, "train_rmse": r["train"]["rmse"], "train_r2": r["train"]["r2"],
                      "val_rmse": r["validation"]["rmse"], "val_r2": r["validation"]["r2"]})
    best = min(curve, key=lambda c: c["val_rmse"])
    out["depth_curve"] = curve
    out["best_depth"] = best["depth"]
    BEST = best["depth"]
    # 4. Baselines and the chosen tree
    base = float(tr[TARGET].mean())
    out["mean_baseline"] = {"validation": metrics(va[TARGET], np.full(len(va), base)),
                            "next_year": metrics(nxt[TARGET], np.full(len(nxt), base))}
    _, out["linear_clean"] = fit_eval(tr, va, nxt, kind="linear")
    m_clean, out["tree_clean_best"] = fit_eval(tr, va, nxt, depth=BEST)
    # 5. Leakage
    _, out["tree_leak_best"] = fit_eval(tr, va, nxt, leak=True, depth=BEST)
    _, out["linear_leak"] = fit_eval(tr, va, nxt, kind="linear", leak=True)
    # 6. Missing-value options (tree at best depth, no leak)
    out["missing_options"] = {}
    for opt in ["drop", "zero", "median", "median_flag"]:
        _, r = fit_eval(tr, va, nxt, missing=opt, depth=BEST)
        out["missing_options"][opt] = {"rows_used": r["rows_used"], **r["validation"],
                                       "next_year_rmse": r["next_year"]["rmse"]}
        _, r = fit_eval(tr, va, nxt, missing=opt, kind="linear")
        out["missing_options_linear"] = out.get("missing_options_linear", {})
        out["missing_options_linear"][opt] = {"rows_used": r["rows_used"], **r["validation"]}
    # 7. Sector confound: log GHG intensity alone, pooled vs within sector
    lg = np.log(this["GHG_Intensity"])
    within = [np.corrcoef(lg[s.index], a[s.index])[0, 1] for _, s in this.groupby("Sector")]
    sizes = this.groupby("Sector").size().to_numpy()
    out["sector_confound"] = {
        "pooled_corr_logghg_score": round(float(np.corrcoef(lg, a)[0, 1]), 4),
        "pooled_r2": round(float(np.corrcoef(lg, a)[0, 1] ** 2), 4),
        "within_sector_corr_weighted": round(float(np.average(within, weights=sizes)), 4),
        "within_sector_r2_weighted": round(float(np.average(np.square(within), weights=sizes)), 4),
        "sector_only_r2": round(float(1 - this.groupby("Sector")[TARGET].transform(
            lambda s: s - s.mean()).pow(2).sum() / ((a - a.mean()) ** 2).sum()), 4)}
    # 8. Extrapolation: renewables above this year's 60% ceiling
    resid = nxt[TARGET] - m_clean.predict(X(nxt))
    hi = nxt["Renewable_Energy_Pct"] > 60
    capped = nxt.copy()
    capped["Renewable_Energy_Pct"] = capped["Renewable_Energy_Pct"].clip(upper=60)
    missed = R.rater_a(nxt[hi]) - R.rater_a(capped[hi])                 # Rater A's reward above 60%
    tree_gain = m_clean.predict(X(nxt[hi])) - m_clean.predict(X(capped[hi]))   # tree's response
    out["extrapolation"] = {"n_above_60": int(hi.sum()),
                            "rater_a_reward_above_60_mean": round(float(missed.mean()), 2),
                            "tree_response_above_60_mean": round(float(tree_gain.mean()), 2),
                            "mean_error_above_60": round(float(resid[hi].mean()), 2),
                            "mean_error_at_or_below_60": round(float(resid[~hi].mean()), 2),
                            "gap": round(float(resid[hi].mean() - resid[~hi].mean()), 2)}

    md = markdown(out)                      # also records out["checks_pass"]
    (ROOT / "docs/verified_numbers_esg.json").write_text(json.dumps(out, indent=2))
    (ROOT / "docs/verified_numbers_esg.md").write_text(md)
    summary(out)


def markdown(o):
    ra, rr, sc, ex = o["rater_a"], o["raters"], o["sector_confound"], o["extrapolation"]
    tc, tl = o["tree_clean_best"], o["tree_leak_best"]
    mo, ml = o["missing_options"], o["missing_options_linear"]
    c15 = o["depth_curve"][-1]
    bd = o["best_depth"]
    best = o["depth_curve"][bd - 1]
    ok = {1: abs(ra["mean"] - 55) <= 3 and abs(ra["sd"] - 15) <= 2 and 0.35 <= ra["share_at_or_above_cutoff"] <= 0.45,
          2: 0.45 <= rr["corr_a_b"] <= 0.65 and rr["share_of_a_also_on_b"] <= 0.75,
          3: 4 <= bd <= 7 and c15["train_r2"] > 0.95 and best["val_r2"] - c15["val_r2"] >= 0.05,
          4: tl["validation"]["r2"] >= 0.9 and tc["next_year"]["r2"] - tl["next_year"]["r2"] >= 0.3,
          5: sc["pooled_r2"] >= 2 * sc["within_sector_r2_weighted"],
          6: ex["gap"] > 0 and ex["tree_response_above_60_mean"] == 0,
          7: mo["zero"]["rmse"] - mo["median_flag"]["rmse"] >= 0.5}
    o["checks_pass"] = {str(k): bool(x) for k, x in ok.items()}
    yn = {k: "yes" if x else "**NO**" for k, x in ok.items()}
    L = ["# ESG Rating Desk: verified numbers (Phase 1)", "",
         "Generated by `python scripts/verify_numbers_esg.py` from `data/companies.csv` and "
         "`data/next_year.csv` (seed 42). Do not edit by hand. Companies and ratings are fictional.", "",
         f"Rows: {o['rows']['companies']} companies this year (train {o['rows']['train']}, "
         f"validation {o['rows']['validation']}), {o['rows']['next_year']} next-year filers.", "",
         "Unless stated, the model is a decision tree regressor at the best validation depth, "
         "median imputation + was-missing flags, leak column excluded.", "",
         "## Acceptance checks", "",
         "| # | Check | Result | Pass |", "| --- | --- | --- | --- |",
         f"| 1 | Rater A mean ~55, SD ~15, 35-45% at or above 60 | mean {ra['mean']}, SD {ra['sd']}, "
         f"{ra['share_at_or_above_cutoff']:.1%} at or above 60 | {yn[1]} |",
         f"| 2 | corr(A, B) 0.45-0.65; shortlists overlap no more than ~70% | corr {rr['corr_a_b']}; "
         f"{rr['share_of_a_also_on_b']:.1%} of A's shortlist ({rr['shortlist_a']}) also on B's ({rr['shortlist_b']}); "
         f"next year corr {rr['next_year_corr_a_b']}, overlap {rr['next_year_share_of_a_also_on_b']:.1%} | {yn[2]} |",
         f"| 3 | Validation RMSE lowest at depth 4-7; depth 15 train R2 > 0.95, validation clearly lower | "
         f"best depth {bd} (val RMSE {best['val_rmse']}, R2 {best['val_r2']}); depth 15 train R2 {c15['train_r2']}, "
         f"val R2 {c15['val_r2']} | {yn[3]} |",
         f"| 4 | Leak: validation near-perfect, next year falls sharply | with leak val R2 {tl['validation']['r2']} "
         f"(RMSE {tl['validation']['rmse']}) vs {tc['validation']['r2']} without; next year R2 {tl['next_year']['r2']} "
         f"vs {tc['next_year']['r2']}; next-year shortlist accuracy {tl['next_year']['shortlist_accuracy']:.1%} "
         f"vs {tc['next_year']['shortlist_accuracy']:.1%} | {yn[4]} |",
         f"| 5 | Raw GHG intensity strong pooled, weak within sector | log GHG vs score: pooled r {sc['pooled_corr_logghg_score']} "
         f"(R2 {sc['pooled_r2']}); within sector r {sc['within_sector_corr_weighted']} (R2 {sc['within_sector_r2_weighted']}); "
         f"sector alone R2 {sc['sector_only_r2']} | {yn[5]} |",
         f"| 6 | Renewables > 60% under-predicted next year | {ex['n_above_60']} companies; mean error (actual - predicted) "
         f"{ex['mean_error_above_60']} vs {ex['mean_error_at_or_below_60']} for the rest (gap {ex['gap']}); "
         f"Rater A rewards their extra renewables by {ex['rater_a_reward_above_60_mean']} points, the tree by "
         f"{ex['tree_response_above_60_mean']} | {yn[6]} |",
         f"| 7 | Fill with 0 visibly worse than median + flag | tree val RMSE {mo['zero']['rmse']} vs {mo['median_flag']['rmse']}; "
         f"linear {ml['zero']['rmse']} vs {ml['median_flag']['rmse']} | {yn[7]} |", "",
         "## Models compared (validation / next year)", "",
         "| Model | Val RMSE | Val R2 | Next RMSE | Next R2 | Next shortlist accuracy |",
         "| --- | --- | --- | --- | --- | --- |"]
    for name, key in [("Mean baseline", "mean_baseline"), ("Linear regression", "linear_clean"),
                      (f"Decision tree, depth {bd}", "tree_clean_best"), ("Linear + leak", "linear_leak"),
                      (f"Tree depth {bd} + leak", "tree_leak_best")]:
        r = o[key]
        L.append(f"| {name} | {r['validation']['rmse']} | {r['validation']['r2']} | {r['next_year']['rmse']} | "
                 f"{r['next_year']['r2']} | {r['next_year']['shortlist_accuracy']:.1%} |")
    L += ["", "## Missing-value options (validation RMSE)", "",
          "| Option | Tree | Linear | Training rows |", "| --- | --- | --- | --- |"]
    for k, lab in [("drop", "Drop rows"), ("zero", "Fill 0"), ("median", "Median"), ("median_flag", "Median + flag")]:
        L.append(f"| {lab} | {mo[k]['rmse']} | {ml[k]['rmse']} | {mo[k]['rows_used']} |")
    L += ["", "## Depth curve (decision tree, min leaf 1)", "",
          "| Depth | Train R2 | Val RMSE | Val R2 |", "| --- | --- | --- | --- |"]
    L += [f"| {c['depth']} | {c['train_r2']} | {c['val_rmse']} | {c['val_r2']} |" for c in o["depth_curve"]]
    return "\n".join(L) + "\n"


def summary(o):
    print("rater_a", o["rater_a"]); print("raters", o["raters"])
    print("depth  train_r2  val_rmse  val_r2")
    for c in o["depth_curve"]:
        print(f'{c["depth"]:5d}  {c["train_r2"]:.3f}  {c["val_rmse"]:7.3f}  {c["val_r2"]:.3f}')
    print("best depth", o["best_depth"])
    for k in ["mean_baseline", "linear_clean", "tree_clean_best", "linear_leak", "tree_leak_best"]:
        print(f'{k:16s}', {s: (v["rmse"], v["r2"], v["shortlist_accuracy"]) for s, v in o[k].items()
                           if isinstance(v, dict)})
    for k in ["missing_options", "missing_options_linear"]:
        print(k, {m: (v["rmse"], v["r2"]) for m, v in o[k].items()})
    print("sector_confound", o["sector_confound"]); print("extrapolation", o["extrapolation"])


if __name__ == "__main__":
    main()
