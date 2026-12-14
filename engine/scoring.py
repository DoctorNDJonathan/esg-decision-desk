"""Two scores per student.

1. Shortlist accuracy: share of next year's filers the student's model puts on the correct side
   of the cut-off, judged against Rater A at the fund mandate's cut-off of 60.
2. Decision quality: up to 2 points per round, 12 in total. Separate from accuracy, so students
   see that a good outcome can follow a weak process and the reverse.
"""
import numpy as np

import config as C

CHARTS = {   # Round 1 menu: key -> (title, useful?)
    "score_hist": ("Spread of Rater A scores, with the cut-off", True),
    "score_by_sector": ("Rater A score by sector", True),
    "ghg_within_sector": ("GHG intensity vs score, coloured by sector", True),
    "missing_vs_score": ("Score of companies that left a KPI blank vs those that reported", True),
    "ghg_raw_scatter": ("GHG intensity vs score, all companies pooled", False),   # sector confound
    "companies_by_band": ("Number of companies by market-cap band", False),
    "complaints_hist": ("Spread of consumer complaints", False),
    "women_hist": ("Spread of women in the workforce", False),
}
FIRST_LOOK = {"score_hist", "score_by_sector"}
SLIDES = {   # Round 6 investment-committee slide -> points
    "shortlist_errors": 2,      # the shortlist with wrongly included / excluded companies
    "rater_overlap": 2,         # Rater A vs Rater B shortlists: what the fund depends on
    "rules_depth3": 1,          # three-level rules: readable but hides the errors
    "rmse_by_depth": 0,         # a modelling chart, not a decision chart
}


def r1_charts(charts):
    useful = {c for c in charts if CHARTS[c][1]}
    if useful & FIRST_LOOK and len(useful) >= 2:
        return 2
    return 1 if useful else 0


def r2_missing(choice):
    return {"median_flag": 2, "median": 1, "drop": 0, "zero": 0}[choice]


def r3_features(features):
    if C.LEAK_COL in features:
        return 0
    return 2 if "Sector" in features else 1          # sector is needed to compare like with like


def r4_model(kind, val_rmse=None, best_tree_rmse=None):
    """Baseline 0. Linear regression 2 (it wins on validation here). A tree earns 2 when its
    validation RMSE is within 5% of the best depth's, otherwise 1 (too shallow or too deep)."""
    if kind == "baseline":
        return 0
    if kind == "linear":
        return 2
    return 2 if val_rmse <= 1.05 * best_tree_rmse else 1


def r5_cutoff(cutoff, model_kind, mandate=C.CUTOFF):
    """The mandate's cut-off is 60 (an instructor shock can move it). A small buffer, up to 5 points
    above the mandate, guards against wrong inclusions. The mean baseline scores everyone alike: no points."""
    if model_kind == "baseline":
        return 0
    return 2 if mandate <= cutoff <= mandate + 5 else (1 if mandate - 5 <= cutoff <= mandate + 10 else 0)


def r6_slide(slide):
    return SLIDES[slide]


def total(d, val_rmse=None, best_tree_rmse=None):
    parts = {"Understand": r1_charts(d["charts"]),
             "Prepare": r2_missing(d["missing"]),
             "Features": r3_features(d["features"]),
             "Model": r4_model(d["model"], val_rmse, best_tree_rmse),
             "Evaluate": r5_cutoff(d["cutoff"], d["model"], d.get("mandate", C.CUTOFF)),
             "Deploy": r6_slide(d["slide"])}
    return parts, sum(parts.values())


def shortlist_accuracy(y_true, y_pred, cutoff, mandate=C.CUTOFF):
    """Student's shortlist (prediction >= their cut-off) vs Rater A's (score >= the mandate, 60 by default)."""
    return float(((np.asarray(y_pred) >= cutoff) == (np.asarray(y_true) >= mandate)).mean())
