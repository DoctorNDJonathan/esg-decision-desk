"""One function runs a student's whole decision path; every round, the tests and the
notebook check call it.

decisions keys (filled in round by round):
  missing  : "drop" | "zero" | "median" | "median_flag"        (Round 2)
  features : list of input columns kept (may include the leak)  (Round 3)
  engineered: list of engine.features.OPTIONS keys              (Round 2, may be empty)
  depth    : int 1-15, min_leaf : int                           (Round 4; the model is always a
             decision tree regressor)
  cutoff   : fund cut-off on the 0-100 score, default 60        (Round 5)
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

import config as C
from engine import data, models

DEFAULTS = dict(missing="median_flag", engineered=(), depth=6, min_leaf=1, cutoff=C.CUTOFF)


def metrics(y, p, cutoff=C.CUTOFF, mandate=C.CUTOFF):
    """Regression errors plus what they do to the shortlist: predicted >= the student's cut-off,
    judged against actual Rater A score >= the fund mandate (60 unless an instructor shock moves it)."""
    y, p = np.asarray(y, float), np.asarray(p, float)
    true_in, pred_in = y >= mandate, p >= cutoff      # truth is the mandate, not the student's cut-off
    return {"rmse": float(np.sqrt(mean_squared_error(y, p))),
            "mae": float(mean_absolute_error(y, p)),
            "r2": float(r2_score(y, p)),
            "shortlist_accuracy": float((true_in == pred_in).mean()),
            "shortlisted": int(pred_in.sum()),
            "wrongly_included": int((~true_in & pred_in).sum()),
            "wrongly_excluded": int((true_in & ~pred_in).sum())}


@dataclass
class Result:
    model: object
    features: list
    decisions: dict
    train: pd.DataFrame          # rows the model was fitted on
    valid: pd.DataFrame
    nxt: pd.DataFrame
    train_p: np.ndarray
    valid_p: np.ndarray
    next_p: np.ndarray

    def _pick(self, which):
        return {"train": (self.train, self.train_p), "valid": (self.valid, self.valid_p),
                "next": (self.nxt, self.next_p)}[which]

    def metrics(self, which="valid", cutoff=None):
        df, p = self._pick(which)
        return metrics(df[C.TARGET], p, cutoff or self.decisions["cutoff"], self._mandate(which))

    def _mandate(self, which):
        """A mandate shock applies to next year's filers; this year's rows keep the 60 rule."""
        return self.decisions.get("mandate", C.CUTOFF) if which == "next" else C.CUTOFF

    def frame(self, which="next"):
        """Company-level table: actual score, prediction, error, shortlist flags."""
        df, p = self._pick(which)
        cut = self.decisions["cutoff"]
        out = df[[C.ID_COL, "Sector", "Renewable_Energy_Pct", C.TARGET, C.RATER_B]].copy()
        out["Predicted"] = p
        out["Error"] = out[C.TARGET] - out["Predicted"]
        out["In_by_model"] = out["Predicted"] >= cut
        mandate = self._mandate(which)
        out["In_by_rater_a"] = out[C.TARGET] >= mandate
        out["In_by_rater_b"] = out[C.RATER_B] >= mandate
        return out

    def error_by_sector(self, which="valid"):
        f = self.frame(which)
        g = f.groupby("Sector")
        return pd.DataFrame({"companies": g.size(),
                             "rmse": g["Error"].apply(lambda e: float(np.sqrt((e ** 2).mean()))),
                             "mean_error": g["Error"].mean()})

    def extrapolation(self):
        """Next-year companies above this year's renewables ceiling: mean error vs the rest."""
        f = self.frame("next")
        hi = f["Renewable_Energy_Pct"] > C.RE_CEILING
        return {"n_above": int(hi.sum()),
                "mean_error_above": float(f.loc[hi, "Error"].mean()),
                "mean_error_rest": float(f.loc[~hi, "Error"].mean())}

    def rater_overlap(self):
        """Shortlists on next year's filers: the model's, Rater A's and Rater B's."""
        f = self.frame("next")
        a, b, m = f["In_by_rater_a"], f["In_by_rater_b"], f["In_by_model"]
        return {"rater_a": int(a.sum()), "rater_b": int(b.sum()), "a_and_b": int((a & b).sum()),
                "model": int(m.sum()), "model_and_a": int((m & a).sum()),
                "model_and_b": int((m & b).sum())}


def run(decisions=None, this=None, nxt=None):
    d = {**DEFAULTS, **(decisions or {})}
    d.setdefault("features", data.clean_features())
    if this is None:
        this, nxt = data.load()
    tr, va = data.validation_split(this)
    feats = list(d["features"])
    if d["missing"] == "drop":
        tr = tr.dropna(subset=[c for c in C.MISSING_COLS if c in feats])
    m = models.build(d["missing"], d["depth"], d["min_leaf"], d["engineered"])
    m.fit(tr[feats], tr[C.TARGET])
    return Result(m, feats, d, tr, va, nxt,
                  m.predict(tr[feats]), m.predict(va[feats]), m.predict(nxt[feats]))


def depth_curve(decisions=None, depths=range(1, 16), this=None, nxt=None):
    """Train and validation error for each tree depth, other decisions held fixed."""
    if this is None:
        this, nxt = data.load()
    rows = []
    for depth in depths:
        r = run({**(decisions or {}), "depth": depth}, this, nxt)
        t, v = r.metrics("train"), r.metrics("valid")
        rows.append({"depth": depth, "train_rmse": t["rmse"], "train_r2": t["r2"],
                     "val_rmse": v["rmse"], "val_r2": v["r2"]})
    return pd.DataFrame(rows)


def best_depth(decisions=None, this=None, nxt=None):
    c = depth_curve(decisions, this=this, nxt=nxt)
    return int(c.loc[c["val_rmse"].idxmin(), "depth"])
