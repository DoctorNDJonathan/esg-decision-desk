"""ESG Decision Desk: every number quoted in the app or docs is computed here, through engine/.

Writes docs/verified_numbers.json (asserted by tests/test_engine.py) and docs/verified_numbers.md.
Run:  python scripts/verify_numbers.py
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config as C  # noqa: E402
from engine import data, raters as R, simulate  # noqa: E402
from content import real_brsr as RB  # noqa: E402

CUT, TARGET = C.CUTOFF, C.TARGET


def rnd(m):
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items()}


def fit_eval(this, nxt, leak=False, **dec):
    feats = data.clean_features() + ([C.LEAK_COL] if leak else [])
    r = simulate.run({"features": feats, **dec}, this, nxt)
    return r, {"rows_used": len(r.train), "train": rnd(r.metrics("train")),
               "validation": rnd(r.metrics("valid")), "next_year": rnd(r.metrics("next"))}


def main():
    this, nxt = data.load()
    tr, va = data.validation_split(this)
    a, b = this[TARGET], this[C.RATER_B]
    out = {"rows": {"companies": len(this), "train": len(tr), "validation": len(va), "next_year": len(nxt)}}
    out["rater_a"] = {"mean": round(float(a.mean()), 2), "sd": round(float(a.std()), 2),
                      "share_at_or_above_cutoff": round(float((a >= CUT).mean()), 4),
                      "next_year_mean": round(float(nxt[TARGET].mean()), 2)}
    out["missing_share"] = {c: round(float(this[c].isna().mean()), 4) for c in C.MISSING_COLS}
    sa, sb = set(this.index[a >= CUT]), set(this.index[b >= CUT])
    nA, nB = set(nxt.index[nxt[TARGET] >= CUT]), set(nxt.index[nxt[C.RATER_B] >= CUT])
    out["raters"] = {"corr_a_b": round(float(np.corrcoef(a, b)[0, 1]), 4),
                     "shortlist_a": len(sa), "shortlist_b": len(sb), "both": len(sa & sb),
                     "share_of_a_also_on_b": round(len(sa & sb) / len(sa), 4),
                     "next_year_corr_a_b": round(float(np.corrcoef(nxt[TARGET], nxt[C.RATER_B])[0, 1]), 4),
                     "next_year_shortlist_a": len(nA), "next_year_shortlist_b": len(nB),
                     "next_year_both": len(nA & nB),
                     "next_year_share_of_a_also_on_b": round(len(nA & nB) / len(nA), 4)}
    curve = simulate.depth_curve({"features": data.clean_features()}, this=this, nxt=nxt).round(4)
    out["depth_curve"] = curve.to_dict("records")
    BEST = int(curve.loc[curve["val_rmse"].idxmin(), "depth"])
    out["best_depth"] = BEST
    m_clean, out["tree_clean_best"] = fit_eval(this, nxt, depth=BEST)
    _, out["tree_leak_best"] = fit_eval(this, nxt, leak=True, depth=BEST)
    _, out["tree_depth15"] = fit_eval(this, nxt, depth=15)
    out["missing_options"] = {}
    for opt in ["drop", "zero", "median", "median_flag"]:
        _, r = fit_eval(this, nxt, missing=opt, depth=BEST)
        out["missing_options"][opt] = {"rows_used": r["rows_used"], **r["validation"],
                                       "next_year_rmse": r["next_year"]["rmse"]}
    out["feature_engineering"] = {}             # Round 2 table: each option at its own best depth
    for key, eng in [("none", []), ("blank_count", ["blank_count"]), ("sector_relative", ["sector_relative"]),
                     ("log_ghg", ["log_ghg"]), ("all_three", ["blank_count", "sector_relative", "log_ghg"])]:
        c = simulate.depth_curve({"features": data.clean_features(), "engineered": eng}, this=this, nxt=nxt)
        b = c.loc[c["val_rmse"].idxmin()]
        _, r = fit_eval(this, nxt, depth=int(b["depth"]), engineered=eng)
        out["feature_engineering"][key] = {"best_depth": int(b["depth"]), "val_rmse": round(float(b["val_rmse"]), 4),
                                           "val_rmse_depth6": round(float(c.loc[c["depth"] == 6, "val_rmse"].iloc[0]), 4),
                                           "next_year_rmse": r["next_year"]["rmse"]}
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
    ex = m_clean.extrapolation()
    hi = nxt["Renewable_Energy_Pct"] > C.RE_CEILING
    capped = nxt.copy()
    capped["Renewable_Energy_Pct"] = capped["Renewable_Energy_Pct"].clip(upper=C.RE_CEILING)
    f = m_clean.features
    out["extrapolation"] = {
        "n_above_60": ex["n_above"],
        "rater_a_reward_above_60_mean": round(float((R.rater_a(nxt[hi]) - R.rater_a(capped[hi])).mean()), 2),
        "tree_response_above_60_mean": round(float((m_clean.model.predict(nxt.loc[hi, f])
                                                    - m_clean.model.predict(capped.loc[hi, f])).mean()), 2),
        "mean_error_above_60": round(ex["mean_error_above"], 2),
        "mean_error_at_or_below_60": round(ex["mean_error_rest"], 2),
        "gap": round(ex["mean_error_above"] - ex["mean_error_rest"], 2)}
    out["tree_clean_best_overlap"] = m_clean.rater_overlap()
    rt, rc = RB.table(), RB.compare(this)           # real BRSR filings (not used for training)
    out["real_brsr"] = [{"company": t["Company"], "fy": t["FY"],
                         "renewable_pct": None if t["Renewable energy (%)"] != t["Renewable energy (%)"] else t["Renewable energy (%)"],
                         "women_pct": None if t["Women, permanent employees (%)"] != t["Women, permanent employees (%)"]
                         else t["Women, permanent employees (%)"],
                         "renewable_percentile": None if c["Renewable: percentile vs fictional peers"] != c["Renewable: percentile vs fictional peers"]
                         else int(c["Renewable: percentile vs fictional peers"]),
                         "women_percentile": None if c["Women: percentile vs fictional peers"] != c["Women: percentile vs fictional peers"]
                         else int(c["Women: percentile vs fictional peers"])}
                        for (_, t), (_, c) in zip(rt.iterrows(), rc.iterrows())]

    md = markdown(out)                      # also records out["checks_pass"]
    (ROOT / "docs/verified_numbers.json").write_text(json.dumps(out, indent=2))
    (ROOT / "docs/verified_numbers.md").write_text(md)
    summary(out)


def markdown(o):
    ra, rr, sc, ex = o["rater_a"], o["raters"], o["sector_confound"], o["extrapolation"]
    tc, tl = o["tree_clean_best"], o["tree_leak_best"]
    mo, fe = o["missing_options"], o["feature_engineering"]
    c15 = o["depth_curve"][-1]
    bd = o["best_depth"]
    best = o["depth_curve"][bd - 1]
    ok = {1: abs(ra["mean"] - 55) <= 3 and abs(ra["sd"] - 15) <= 2 and 0.35 <= ra["share_at_or_above_cutoff"] <= 0.45,
          2: 0.45 <= rr["corr_a_b"] <= 0.65 and rr["share_of_a_also_on_b"] <= 0.75,
          3: 4 <= bd <= 7 and c15["train_r2"] > 0.95 and best["val_r2"] - c15["val_r2"] >= 0.05,
          4: tl["validation"]["r2"] >= 0.9 and tc["next_year"]["r2"] - tl["next_year"]["r2"] >= 0.3,
          5: sc["pooled_r2"] >= 2 * sc["within_sector_r2_weighted"],
          6: ex["gap"] > 0 and ex["tree_response_above_60_mean"] == 0,
          7: mo["zero"]["rmse"] - mo["median_flag"]["rmse"] >= 0.5,
          8: fe["blank_count"]["val_rmse"] < fe["none"]["val_rmse"]}
    o["checks_pass"] = {str(k): bool(x) for k, x in ok.items()}
    yn = {k: "yes" if x else "**NO**" for k, x in ok.items()}
    L = ["# ESG Decision Desk: verified numbers", "",
         "Generated by `python scripts/verify_numbers.py` from `data/companies.csv` and "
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
         f"| 7 | Fill with 0 visibly worse than median + flag | tree val RMSE {mo['zero']['rmse']} vs "
         f"{mo['median_flag']['rmse']} | {yn[7]} |",
         f"| 8 | Counting blank KPIs (Round 2 feature engineering) lowers validation RMSE | "
         f"{fe['blank_count']['val_rmse']} vs {fe['none']['val_rmse']} raw, each at its best depth | {yn[8]} |", "",
         "## Models compared (validation / next year)", "",
         "| Model | Val RMSE | Val R2 | Next RMSE | Next R2 | Next shortlist accuracy |",
         "| --- | --- | --- | --- | --- | --- |"]
    for name, key in [(f"Decision tree, depth {bd}", "tree_clean_best"),
                      (f"Tree depth {bd} + leak", "tree_leak_best"), ("Tree depth 15", "tree_depth15")]:
        r = o[key]
        L.append(f"| {name} | {r['validation']['rmse']} | {r['validation']['r2']} | {r['next_year']['rmse']} | "
                 f"{r['next_year']['r2']} | {r['next_year']['shortlist_accuracy']:.1%} |")
    L += ["", "## Missing-value options (validation RMSE)", "",
          "| Option | Tree | Training rows |", "| --- | --- | --- |"]
    for k, lab in [("drop", "Drop rows"), ("zero", "Fill 0"), ("median", "Median"), ("median_flag", "Median + flag")]:
        L.append(f"| {lab} | {mo[k]['rmse']} | {mo[k]['rows_used']} |")
    L += ["", "## Feature engineering (Round 2; median + flag, each at its best depth)", "",
          "| Engineered | Best depth | Val RMSE | Val RMSE at depth 6 | Next RMSE |", "| --- | --- | --- | --- | --- |"]
    L += [f"| {k} | {x['best_depth']} | {x['val_rmse']} | {x['val_rmse_depth6']} | {x['next_year_rmse']} |"
          for k, x in fe.items()]
    L += ["", "## Real BRSR filings (Round 1 comparison; not used for training)", "",
          "| Company | FY | Renewable % | Percentile vs fictional peers | Women % (permanent) | Percentile |",
          "| --- | --- | --- | --- | --- | --- |"]
    L += [f"| {x['company']} | {x['fy']} | {x['renewable_pct']} | {x['renewable_percentile']} | {x['women_pct']} | "
          f"{x['women_percentile']} |" for x in o["real_brsr"]]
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
    for k in ["tree_clean_best", "tree_leak_best", "tree_depth15"]:
        print(f'{k:16s}', {s: (v["rmse"], v["r2"], v["shortlist_accuracy"]) for s, v in o[k].items()
                           if isinstance(v, dict)})
    print("missing_options", {m: (v["rmse"], v["r2"]) for m, v in o["missing_options"].items()})
    print("feature_engineering", o["feature_engineering"])
    print("sector_confound", o["sector_confound"]); print("extrapolation", o["extrapolation"])


if __name__ == "__main__":
    main()
