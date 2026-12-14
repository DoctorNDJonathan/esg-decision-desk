"""Instructor shocks: events announced mid-class that change next year's filers or the fund's mandate.

Plain Python. A shock is a dict {"kind": ..., **params}. `apply(shocks, nxt)` returns the shocked
next-year table and the fund's mandate cut-off. Rater A's own rules (docs/rater_methodology.md)
decide how a shock moves the target: 2+ controversies cap the score at 50, and a blank core KPI
caps it at 45. Shocks never touch this year's data, so Rounds 1-5 numbers stay as verified.
"""
import numpy as np
import pandas as pd

import config as C
from engine import data, raters

SECTORS = list(raters.SECTORS)

# kind: (title, what students are told, default params)
KINDS = {
    "mandate": ("Fund mandate tightened",
                "The fund's trustees raise the ESG cut-off to {cutoff}. Next year, only companies Rater A "
                "scores at {cutoff} or more count as eligible.",
                {"cutoff": 65}),
    "ban": ("Column withdrawn",
            "From next year, `{column}` is no longer published. Next year's filers report it as blank.",
            {"column": "Market_Cap_Band"}),
    "restate": ("Emissions restated",
                "After Rater A scored them, {sector} companies restate Scope 1 and 2 emissions "
                "{pct:+d}%. Your model sees the restated figures; Rater A's scores do not change.",
                {"sector": "Steel & metals", "pct": 25}),
    "disclosure_gap": ("Disclosure gap",
                       "{pct}% of next year's weaker filers leave water and LTIFR blank. Rater A caps any "
                       "company with a blank core KPI at {cap}.",
                       {"pct": 20}),
    "controversy": ("Controversy wave",
                    "{pct}% of {sector} filers are hit by two new controversies. Rater A caps any company "
                    "with 2 or more at {cap}.",
                    {"sector": "Pharma", "pct": 30}),
}


def describe(shock):
    title, text, _ = KINDS[shock["kind"]]
    p = {**shock, "cap": {"disclosure_gap": raters.DISCLOSURE_CAP,
                          "controversy": raters.CONTROVERSY_CAP[1]}.get(shock["kind"], "")}
    return title, text.format(**p)


def validate(shock):
    k = shock.get("kind")
    if k not in KINDS:
        raise ValueError(f"unknown shock {k!r}")
    if k == "mandate" and not 40 <= int(shock["cutoff"]) <= 90:
        raise ValueError("cut-off must be 40-90")
    if k == "ban" and shock["column"] not in data.all_features():
        raise ValueError(f"unknown column {shock['column']!r}")
    if k in ("restate", "controversy") and shock["sector"] not in SECTORS:
        raise ValueError(f"unknown sector {shock['sector']!r}")
    if k in ("disclosure_gap", "controversy") and not 1 <= int(shock["pct"]) <= 100:
        raise ValueError("pct must be 1-100")
    if k == "restate" and not -50 <= int(shock["pct"]) <= 200:
        raise ValueError("restatement must be -50% to +200%")
    return shock


def _pick(mask, pct, seed):
    idx = np.flatnonzero(np.asarray(mask))
    n = int(round(len(idx) * pct / 100))
    return np.random.default_rng(seed).choice(idx, size=n, replace=False) if n else idx[:0]


def apply(shocks, nxt):
    """Shocked copy of next year's filers, plus the mandate cut-off that decides eligibility."""
    out, mandate = nxt.copy().reset_index(drop=True), C.CUTOFF
    for i, s in enumerate(shocks or []):
        validate(s)
        seed = C.SEED + 100 + i
        k = s["kind"]
        if k == "mandate":
            mandate = int(s["cutoff"])
        elif k == "ban":
            out[s["column"]] = np.nan if pd.api.types.is_numeric_dtype(out[s["column"]]) else None
        elif k == "restate":
            rows = out["Sector"] == s["sector"]
            f = 1 + int(s["pct"]) / 100
            for c in ("Scope1_Emissions_tCO2e", "Scope2_Emissions_tCO2e", "GHG_Intensity"):
                if c in out:
                    out.loc[rows, c] = out.loc[rows, c] * f
        elif k == "disclosure_gap":
            rows = _pick(out[C.TARGET] < C.CUTOFF, int(s["pct"]), seed)
            for c in ("Water_Intensity", "Water_Consumption_KL", "LTIFR"):
                if c in out:
                    out.loc[rows, c] = np.nan
            out.loc[rows, C.TARGET] = np.minimum(out.loc[rows, C.TARGET], raters.DISCLOSURE_CAP)
        elif k == "controversy":
            rows = _pick(out["Sector"] == s["sector"], int(s["pct"]), seed)
            n, cap = raters.CONTROVERSY_CAP
            out.loc[rows, "Controversies"] = out.loc[rows, "Controversies"] + n
            out.loc[rows, C.TARGET] = np.minimum(out.loc[rows, C.TARGET], cap)
    return out, mandate


def key(shocks):
    """Hashable form, for caching."""
    return tuple(tuple(sorted(s.items())) for s in (shocks or []))


def unkey(k):
    return [dict(t) for t in k]
