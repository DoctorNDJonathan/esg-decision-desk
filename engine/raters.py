"""ESG Decision Desk: two fictional rating methods (Rater A and Rater B).

Plain Python, no Streamlit. Both methods are documented in docs/rater_methodology.md.
Companies and ratings are fictional. The rules are modelled loosely on how real
providers combine pillar scores (Berg, Koelbel & Rigobon, 2022, Review of Finance).
"""
from math import erf, sqrt

import numpy as np
import pandas as pd

SECTORS = ["IT services", "Banking & financials", "FMCG", "Pharma",
           "Auto", "Cement", "Steel & metals", "Power & utilities"]
SECTOR_SHARE = [0.15, 0.18, 0.12, 0.12, 0.12, 0.08, 0.10, 0.13]
BANDS = ["Large", "Mid", "Small"]
BAND_SHARE = [0.25, 0.35, 0.40]

# Rater A's sector benchmarks: median of each intensity KPI in the sector
# (lognormal, log-SD 0.6). Units: GHG tCO2e / INR crore revenue, energy GJ / INR crore,
# water KL / INR crore, LTIFR injuries per million hours.
BENCH = pd.DataFrame({
    "ghg":    [3, 1, 15, 25, 20, 1200, 500, 1500],
    "energy": [40, 12, 180, 300, 240, 9000, 5000, 12000],
    "water":  [50, 20, 400, 600, 300, 800, 2500, 5000],
    "ltifr":  [0.05, 0.05, 0.30, 0.30, 0.50, 0.90, 1.20, 0.80],
}, index=SECTORS)
LOG_SD = 0.6
# Rater B uses ONE economy-wide benchmark per KPI (absolute, not sector-relative):
# the geometric mean of the sector medians.
ABS_BENCH = np.exp(np.log(BENCH).mean())
ABS_LOG_SD = 1.6

CUTOFF = 60          # fund cut-off on the 0-100 score
LEAK_COL = "ESG_Fund_Ownership_Pct"   # planted leakage (see generate_data.py)
CONTROVERSY_CAP = (2, 50)   # Rater A gate: 2+ controversies cap the final score at 50
ASSURANCE_CAP = 75          # Rater A gate: no BRSR Core assurance, no score above 75
TRANSITION_BONUS = 0.35     # Rater A: points per renewable % above 40, any sector
DISCLOSURE_CAP = 45         # Rater A gate: a core KPI left blank, no score above 45

# Rater A weights pillars by sector materiality (heavy industry: environment matters most;
# finance and IT: people and governance matter most). Rater B uses one weighting for all.
HEAVY = {"Cement", "Steel & metals", "Power & utilities"}
LIGHT = {"IT services", "Banking & financials"}
A_WEIGHTS = {"heavy": (0.65, 0.20, 0.15), "light": (0.15, 0.40, 0.45), "other": (0.40, 0.30, 0.30)}


def a_weights(sector):
    return A_WEIGHTS["heavy" if sector in HEAVY else "light" if sector in LIGHT else "other"]


def _lognorm_cdf(x, median, sd):
    z = (np.log(np.maximum(x, 1e-9)) - np.log(median)) / sd
    return 0.5 * (1 + np.vectorize(erf)(z / sqrt(2)))


def _yes(s):
    return (s.astype(str) == "Yes").astype(float)


# ---------------------------------------------------------------- Rater A


def rater_a_pillars(df):
    """E, S, G pillar points for Rater A. Mostly threshold rules, as rating methods are.
    Missing KPI = worst tier in sector plus a non-disclosure penalty."""
    med = BENCH.loc[df["Sector"]].reset_index(drop=True)
    d = df.reset_index(drop=True)
    tiers = []
    for col, key in [("GHG_Intensity", "ghg"), ("Energy_Intensity", "energy"),
                     ("Water_Intensity", "water")]:
        good = 1 - _lognorm_cdf(d[col].fillna(1e12), med[key], LOG_SD)   # sector-relative, 1 = best
        tiers.append(np.floor(np.minimum(good, 0.999) * 5))              # quintile tier 0..4
    intens_pts = 2.5 * np.mean(tiers, axis=0)                            # 0..10
    re = d["Renewable_Energy_Pct"]
    re_pts = np.where(re > 40, 20, np.where(re >= 20, 10, 0)) + 0.40 * re
    waste_pts = np.where(d["Waste_Recycled_Pct"] >= 60, 4, 0)
    E = 30 + intens_pts + re_pts + waste_pts - 6 * d["Water_Intensity"].isna()
    if "Water_Discharge_Treated_Pct" in d:      # remaining BRSR Core indicators, attributes 2 and 4
        E = E + 3 * (d["Water_Discharge_Treated_Pct"] >= 90) - 2 * (d["Hazardous_Waste_Pct"] > 30)

    worst_ltifr = med["ltifr"] * np.exp(1.645 * LOG_SD)          # sector 95th percentile
    lt = d["LTIFR"].fillna(worst_ltifr)
    lt_pts = np.where(lt > 1.0, -15, np.where(lt < 0.3, 6, 0)) - 6 * d["LTIFR"].isna()
    S = (45 + lt_pts + 8 * (d["Women_Workforce_Pct"] >= 30) + 3 * (d["MSME_Sourcing_Pct"] >= 30)
         - 5 * (d["Consumer_Complaints"] > 5))
    if "Fatalities" in d:                       # attributes 5, 6 and 7
        S = (S - 8 * (d["Fatalities"] >= 1) + 3 * (d["Wellbeing_Spend_Pct_Revenue"] >= 1)
             + 4 * (d["Female_Wages_Pct"] >= 25) - 3 * (d["POSH_Upheld"] >= 1)
             + 2 * (d["Smaller_Towns_Wages_Pct"] >= 30))

    idp, rpt = d["Independent_Directors_Pct"], d["Related_Party_Share_Pct"]
    assured = _yes(d["BRSR_Core_Assured"])
    G = (45 + 10 * (idp >= 50) - 10 * (rpt > 20) + 5 * assured
         - np.minimum(5 * d["Controversies"], 15))
    # Leadership bonus: clean, independent AND assured boards
    G = G + 6 * ((d["Controversies"] == 0) & (idp >= 50) & (assured == 1))
    if "Customer_Data_Breach_Pct" in d:         # attributes 8 and 9
        G = (G - 4 * (d["Customer_Data_Breach_Pct"] > 0) - 3 * (d["Days_Payable"] > 90)
             - 2 * (d["Top10_Dealers_Pct"] > 60))
    return pd.DataFrame({"E": E, "S": S, "G": G})


# Fixed scaling constants: Rater A maps raw points to its published 0-100 scale (mean 55, SD 15)
A_RAW_MEAN, A_RAW_SD = 45.15, 11.82


def rater_a(df, rng=None, noise_sd=5.0):
    p = rater_a_pillars(df)
    w = np.array([a_weights(s) for s in df["Sector"]])
    raw = w[:, 0] * p["E"] + w[:, 1] * p["S"] + w[:, 2] * p["G"]
    score = 55 + 15 * (raw - A_RAW_MEAN) / A_RAW_SD
    # Transition bonus, applied to every sector: +0.35 points per renewable % above 40
    score = score + TRANSITION_BONUS * np.maximum(df["Renewable_Energy_Pct"].to_numpy() - 40, 0)
    if rng is not None:
        score = score + rng.normal(0, noise_sd, len(score))
    n, cap = CONTROVERSY_CAP
    score = np.where(df["Controversies"].to_numpy() >= n, np.minimum(score, cap), score)
    score = np.where(_yes(df["BRSR_Core_Assured"]).to_numpy() == 0, np.minimum(score, ASSURANCE_CAP), score)
    silent = (df["Water_Intensity"].isna() | df["LTIFR"].isna()).to_numpy()
    score = np.where(silent, np.minimum(score, DISCLOSURE_CAP), score)
    score = pd.Series(score)
    return np.clip(score, 0, 100).round(1).to_numpy()


# ---------------------------------------------------------------- Rater B
def rater_b_pillars(df):
    """Different scope and weights: absolute intensities, Scope 3 rewarded, MSME ignored,
    missing KPI = sector median."""
    med = BENCH.loc[df["Sector"]].reset_index(drop=True)
    d = df.reset_index(drop=True)
    pct = []
    for col, key in [("GHG_Intensity", "ghg"), ("Energy_Intensity", "energy"),
                     ("Water_Intensity", "water")]:
        x = d[col].fillna(med[key])                                    # missing -> sector median
        pct.append(100 * (1 - _lognorm_cdf(x, ABS_BENCH[key], ABS_LOG_SD)))
    intens = np.mean(pct, axis=0)
    E = (0.65 * intens + 0.15 * d["Renewable_Energy_Pct"] + 0.10 * d["Waste_Recycled_Pct"]
         + 15 * _yes(d["Scope3_Disclosed"]))
    lt = d["LTIFR"].fillna(med["ltifr"])
    S = (50 - 8 * np.log1p(lt) + 0.5 * d["Women_Workforce_Pct"]
         - 1.5 * np.minimum(d["Consumer_Complaints"], 10))
    if "Fatalities" in d:
        S = S - 4 * np.minimum(d["Fatalities"], 3) + 0.2 * d["Female_Wages_Pct"]
        E = E + 0.05 * d["Water_Discharge_Treated_Pct"]
    G = (45 + 0.4 * d["Independent_Directors_Pct"] - 0.2 * d["Related_Party_Share_Pct"]
         + 3 * _yes(d["BRSR_Core_Assured"]) - np.minimum(3 * d["Controversies"], 12))
    if "Customer_Data_Breach_Pct" in d:
        G = G - 0.1 * d["Customer_Data_Breach_Pct"]
    return pd.DataFrame({"E": E, "S": S, "G": G})


B_RAW_MEAN, B_RAW_SD = 55.24, 19.67


def rater_b(df, rng=None, noise_sd=13.0):
    p = rater_b_pillars(df)
    raw = 0.60 * p["E"] + 0.20 * p["S"] + 0.20 * p["G"]
    score = 55 + 15 * (raw - B_RAW_MEAN) / B_RAW_SD
    if rng is not None:
        score = score + rng.normal(0, noise_sd, len(score))
    return np.clip(score, 0, 100).round(1).to_numpy()
