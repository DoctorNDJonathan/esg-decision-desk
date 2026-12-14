"""Generate the fictional ESG Decision Desk data (seeded, reproducible).

Writes data/companies.csv (600 companies, "this year") and data/next_year.csv
(200 new filers, hidden until Round 6). Run:  python scripts/generate_data.py
Companies, KPIs and ratings are all fictional. Columns follow SEBI's BRSR Core
attributes (SEBI circular SEBI/HO/CFD/CFD-SEC-2/P/CIR/2023/122, 12 July 2023).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine import raters as R  # noqa: E402

SEED = 42
N_THIS, N_NEXT = 600, 200

# Sector profiles (centre of each KPI before company quality is applied)
RE_MEAN = dict(zip(R.SECTORS, [30, 22, 25, 20, 22, 15, 12, 18]))         # renewables %
WOMEN = dict(zip(R.SECTORS, [36, 28, 20, 18, 10, 7, 7, 9]))              # women %
COMPLAINTS = dict(zip(R.SECTORS, [1.0, 8.0, 5.0, 2.0, 4.0, 1.0, 1.0, 1.5]))
CONTRO = dict(zip(R.SECTORS, [0.4, 0.6, 0.5, 0.6, 0.6, 1.0, 1.1, 1.0]))
HEAVY_Q = dict(zip(R.SECTORS, [0.5, 0.3, 0.2, 0.0, -0.1, -0.7, -0.8, -0.7]))  # sector quality shift


def make_companies(rng, n, next_year=False, start_id=1, rng_core=None):
    sector = rng.choice(R.SECTORS, size=n, p=R.SECTOR_SHARE)
    band = rng.choice(R.BANDS, size=n, p=R.BAND_SHARE)
    big = (band == "Large").astype(float) - (band == "Small").astype(float)
    q = rng.normal(0, 1, n) + np.vectorize(HEAVY_Q.get)(sector) + 0.2 * big   # latent ESG quality
    med = R.BENCH.loc[sector].to_numpy()

    def e(sd):
        return rng.normal(0, sd, n)

    ghg = med[:, 0] * np.exp(-0.10 * q + e(0.45))
    energy = med[:, 1] * (ghg / med[:, 0]) ** 0.8 * np.exp(e(0.25))
    water = med[:, 2] * np.exp(-0.25 * q + e(0.5))
    re_centre = np.vectorize(RE_MEAN.get)(sector) + 9 * q + e(10)
    if next_year:   # new filers: about 30% (mostly stronger firms) signed renewable power deals
        ppa = rng.random(n) < 0.6 / (1 + np.exp(-1.5 * q))
        re = np.clip(re_centre + 35 * ppa, 0, 90)
    else:
        re = np.clip(re_centre, 0, 60)
    waste = np.clip(50 + 12 * q + e(15), 10, 95)
    scope3 = np.where(rng.random(n) < 1 / (1 + np.exp(-(-0.35 + 0.8 * q + 0.5 * big))), "Yes", "No")
    ltifr = med[:, 3] * np.exp(-0.30 * q + e(0.5))
    # Offices rarely log a lost-time injury: many IT, banking and FMCG firms report exactly 0
    zero_p = np.isin(sector, ["IT services", "Banking & financials"]) * 0.45 + (sector == "FMCG") * 0.15
    ltifr = np.where(rng.random(n) < zero_p, 0.0, ltifr)
    women = np.clip(np.vectorize(WOMEN.get)(sector) + 4 * q + e(5), 5, 45)
    msme = np.clip(25 + 4 * q + e(10), 5, 50)
    compl = rng.poisson(np.vectorize(COMPLAINTS.get)(sector) * np.exp(-0.3 * q))
    indep = np.clip(50 + 6 * q + e(8), 33, 75)
    rpt = np.clip(12 - 4 * q + e(8), 0, 40)
    p_ass = np.select([band == "Large", band == "Mid"], [0.75, 0.40], 0.15)
    assured = np.where(rng.random(n) < np.clip(p_ass + 0.08 * q, 0.02, 0.98), "Yes", "No")
    contro = rng.poisson(np.vectorize(CONTRO.get)(sector) * np.exp(-0.5 * q))

    df = pd.DataFrame({
        "Company_ID": [f"{'N' if next_year else 'C'}{i:04d}" for i in range(start_id, start_id + n)],
        "Sector": sector, "Market_Cap_Band": band,
        "GHG_Intensity": ghg.round(2), "Energy_Intensity": energy.round(1),
        "Renewable_Energy_Pct": re.round(1), "Water_Intensity": water.round(1),
        "Waste_Recycled_Pct": waste.round(1), "Scope3_Disclosed": scope3,
        "LTIFR": ltifr.round(3), "Women_Workforce_Pct": women.round(1),
        "MSME_Sourcing_Pct": msme.round(1), "Consumer_Complaints": compl,
        "Independent_Directors_Pct": indep.round(1), "Related_Party_Share_Pct": rpt.round(1),
        "BRSR_Core_Assured": assured, "Controversies": contro,
    })
    if rng_core is not None:
        df = add_core_columns(df, q, rng_core)
    # Missing disclosures, missing NOT at random: weaker companies stay silent more often
    w = 1 / (1 + np.exp(1.6 * q))                 # weight high when quality is low
    df.loc[rng.random(n) < 0.15 * w / w.mean(), "Water_Intensity"] = np.nan
    # Office-based firms (IT, banking, FMCG) that do not track injuries tend to leave LTIFR blank
    wl = w * np.where(np.isin(sector, ["IT services", "Banking & financials", "FMCG"]), 2.5, 1.0)
    df.loc[rng.random(n) < 0.10 * wl / wl.mean(), "LTIFR"] = np.nan
    if "Water_Consumption_KL" in df:            # a blank intensity means the total is blank too
        df.loc[df["Water_Intensity"].isna(), "Water_Consumption_KL"] = np.nan
    return df


# Sector profiles for the remaining BRSR Core indicators
SCOPE1_SHARE = dict(zip(R.SECTORS, [0.10, 0.15, 0.45, 0.50, 0.45, 0.90, 0.80, 0.92]))
WASTE_MED = dict(zip(R.SECTORS, [0.05, 0.02, 2.0, 1.5, 3.0, 20.0, 40.0, 60.0]))   # MT per INR crore
HAZ_MED = dict(zip(R.SECTORS, [8, 5, 6, 25, 12, 10, 20, 15]))                      # hazardous share %
FATAL = dict(zip(R.SECTORS, [0.01, 0.01, 0.10, 0.10, 0.20, 0.50, 0.80, 0.60]))     # mean fatalities a year
REVENUE = {"Large": 25_000, "Mid": 4_000, "Small": 700}                             # INR crore, median


def add_core_columns(df, q, rng):
    """The remaining BRSR Core indicators (SEBI Annexure I, 12 July 2023). Drawn from a separate
    random stream so the original columns stay exactly as verified in Phase 1."""
    n, s = len(df), df["Sector"].to_numpy()
    v = np.vectorize

    def e(sd):
        return rng.normal(0, sd, n)

    rev = v(REVENUE.get)(df["Market_Cap_Band"].to_numpy()) * np.exp(e(0.5))
    ghg_total = df["GHG_Intensity"].to_numpy() * rev
    s1 = v(SCOPE1_SHARE.get)(s)
    waste_int = v(WASTE_MED.get)(s) * np.exp(-0.2 * q + e(0.5))
    women = df["Women_Workforce_Pct"].to_numpy()
    posh = rng.poisson(0.002 * rev ** 0.5 * women / 20)
    concentrated = np.clip(35 - 6 * q + e(12), 5, 95)
    new = {
        "Revenue_Cr": rev.round(0),
        "Scope1_Emissions_tCO2e": (ghg_total * s1).round(0),                          # 1 GHG
        "Scope2_Emissions_tCO2e": (ghg_total * (1 - s1)).round(0),
        "Water_Consumption_KL": (df["Water_Intensity"].to_numpy() * rev).round(0),    # 2 Water
        "Water_Discharge_Treated_Pct": np.clip(70 + 10 * q + e(15), 20, 100).round(1),
        "Total_Energy_GJ": (df["Energy_Intensity"].to_numpy() * rev).round(0),        # 3 Energy
        "Waste_Intensity": waste_int.round(3),                                          # 4 Circularity
        "Total_Waste_MT": (waste_int * rev).round(0),
        "Hazardous_Waste_Pct": np.clip(v(HAZ_MED.get)(s) * np.exp(e(0.4)), 0, 80).round(1),
        "Wellbeing_Spend_Pct_Revenue": np.clip(0.8 * np.exp(0.3 * q + e(0.5)), 0.05, 5).round(2),  # 5
        "Fatalities": rng.poisson(v(FATAL.get)(s) * np.exp(-0.5 * q) * (rev / 4000) ** 0.3),
        "Permanent_Disabilities": rng.poisson(v(FATAL.get)(s) * 2 * np.exp(-0.4 * q)),
        "Female_Wages_Pct": np.clip(women * np.exp(-0.15 + e(0.15)), 2, 45).round(1),  # 6 Gender
        "POSH_Complaints": posh,
        "POSH_Upheld": rng.binomial(posh, np.clip(0.35 - 0.1 * q, 0.05, 0.9)),
        "Smaller_Towns_Wages_Pct": np.clip(20 + 4 * q + e(12), 0, 80).round(1),        # 7 Inclusive
        "Customer_Data_Breach_Pct": np.where(rng.random(n) < 0.25 / (1 + np.exp(q)) * 2,
                                             np.clip(rng.uniform(2, 40, n), 0, 100), 0).round(1),  # 8
        "Days_Payable": np.clip(60 - 8 * q + e(20), 10, 200).round(0),
        "Trading_House_Purchase_Pct": np.clip(15 + e(10), 0, 70).round(1),             # 9 Openness
        "Top10_Trading_Houses_Pct": np.clip(concentrated + e(10), 5, 100).round(1),
        "Dealer_Sales_Pct": np.where(np.isin(s, ["FMCG", "Auto", "Pharma", "Cement"]),
                                     np.clip(60 + e(15), 10, 95), np.clip(10 + e(8), 0, 60)).round(1),
        "Top10_Dealers_Pct": np.clip(concentrated + e(10), 5, 100).round(1),
    }
    cols = list(df.columns)
    at = cols.index("Market_Cap_Band") + 1
    out = pd.concat([df, pd.DataFrame(new, index=df.index)], axis=1)
    return out[cols[:at] + list(new) + cols[at:]]


def main(out=None):
    rng = np.random.default_rng(SEED)
    rng_core = np.random.default_rng(SEED + 1)        # separate stream for the added Core indicators
    this = make_companies(rng, N_THIS, rng_core=rng_core)
    nxt = make_companies(rng, N_NEXT, next_year=True, rng_core=rng_core)
    for df in (this, nxt):
        df["Rater_A_Score"] = R.rater_a(df, rng)
        df["Rater_B_Score"] = R.rater_b(df, rng)
    # Planted leakage: ESG funds buy AFTER the rating is published, so their year-end holding
    # is decided FROM the Rater A score. New filers have no rating yet, so it is blank for them.
    own = np.clip(0.15 * this["Rater_A_Score"] - 4 + rng.normal(0, 0.6, len(this)), 0, None)
    this.insert(this.columns.get_loc("Rater_A_Score"), R.LEAK_COL, own.round(2))
    nxt.insert(nxt.columns.get_loc("Rater_A_Score"), R.LEAK_COL, np.nan)
    out = Path(out) if out else ROOT / "data"
    this.to_csv(out / "companies.csv", index=False)
    nxt.to_csv(out / "next_year.csv", index=False)
    print(f"wrote {len(this)} + {len(nxt)} companies")


if __name__ == "__main__":
    main()
