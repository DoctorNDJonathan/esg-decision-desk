"""Real BRSR figures for five listed Indian companies, for comparison with the fictional data.

Every value below is transcribed from the company's own Business Responsibility and Sustainability
Report (BRSR), the SEBI-mandated filing for the top 1,000 listed companies (SEBI circular
SEBI/HO/CFD/CMD-2/P/CIR/2021/562, 10 May 2021). `None` means the figure was not found in the filing
we read, so it is left blank rather than guessed. Shares (%) are computed here from the two reported
figures named in `DERIVED`. These rows are NOT used to train any model: the training data stays fictional.
"""

# Indian digit grouping (6,25,30,455) is written here as plain integers.
COMPANIES = [
    {"Company": "Infosys Ltd", "Sector": "IT services", "FY": "2023-24",
     "Scope1_tCO2e": 7_150, "Scope2_tCO2e": 55_881, "Energy_GJ": 839_448, "Renewable_GJ": 485_753,
     "Water_KL": 2_261_619, "Women_perm": 124_569, "Perm_employees": 317_240,
     "note": "",
     "sources": [("Infosys BRSR 2023-24 (Principle 6, Essential Indicators 1, 3, 7; Section A, Q20)",
                  "https://www.infosys.com/investors/reports-filings/annual-report/annual/documents/2023-24/"
                  "business-responsibility-and-sustainability-report.pdf")]},
    {"Company": "Hindustan Unilever Ltd", "Sector": "FMCG", "FY": "2023-24",
     "Scope1_tCO2e": 14_622, "Scope2_tCO2e": 220_234, "Energy_GJ": 3_726_603, "Renewable_GJ": 3_570_604,
     "Water_KL": 2_969_699, "Women_perm": 2_300, "Perm_employees": 8_245,
     "note": "Scope 2 is the gross figure; HUL also reports net Scope 2 of 96 tCO2e after renewable purchases.",
     "sources": [("HUL BRSR 2023-24, Principle 6",
                  "https://hul-performance-highlights.hul.co.in/performance-highlights-fy-2023-2024/brsr/sectionc6.html"),
                 ("HUL BRSR 2023-24, Section A (employees)",
                  "https://hul-performance-highlights.hul.co.in/performance-highlights-fy-2023-2024/brsr/sectiona.html")]},
    {"Company": "Cipla Ltd", "Sector": "Pharma", "FY": "2023-24",
     "Scope1_tCO2e": 37_398 + 697_682, "Scope2_tCO2e": 207_238, "Energy_GJ": 2_018_011, "Renewable_GJ": 582_974,
     "Water_KL": 1_498_961, "Women_perm": None, "Perm_employees": None,
     "note": "Scope 1 = energy-based 37,398 + refrigerant 6,97,682 tCO2e, reported as two parts (global). "
             "The BRSR points to the annual report for the gender split, so women % is left blank.",
     "sources": [("Cipla BRSR 2023-24 (BSE filing), pages 178-180",
                  "https://bseindia.com/xml-data/corpfiling/AttachLive/7df04df6-1591-4b69-9127-ec80043a747f.pdf")]},
    {"Company": "HDFC Asset Management Co. Ltd", "Sector": "Banking & financials", "FY": "2023-24",
     "Scope1_tCO2e": 267, "Scope2_tCO2e": 2_826, "Energy_GJ": 17_860, "Renewable_GJ": None,
     "Water_KL": 7_184, "Women_perm": 419, "Perm_employees": 1_509,
     "note": "Renewable energy is shown as a dash in the filing, so the renewable share is left blank.",
     "sources": [("HDFC AMC BRSR 2023-24 (BSE filing)",
                  "https://bseindia.com/xml-data/corpfiling/AttachHis/72789976-2818-49d1-8401-8d0d7c93e01b.pdf")]},
    {"Company": "UltraTech Cement Ltd", "Sector": "Cement", "FY": "2022-23",
     "Scope1_tCO2e": 62_530_455, "Scope2_tCO2e": 1_695_036, "Energy_GJ": 288_583_920, "Renewable_GJ": 1_244_900,
     "Water_KL": 26_211_862, "Women_perm": 812, "Perm_employees": 16_822,
     "note": "Energy is reported in terajoules (2,88,583.92 TJ total; 1,244.90 TJ renewable); 1 TJ = 1,000 GJ. "
             "Scope 2 reported as 16,95,035.71 tCO2e.",
     "sources": [("UltraTech BRSR 2022-23 (BSE filing)",
                  "https://bseindia.com/xml-data/corpfiling/AttachHis/af7bf28e-4b46-4584-9749-370ab9b5396d.pdf")]},
]

DERIVED = {"Renewable_Energy_Pct": ("Renewable_GJ", "Energy_GJ"), "Women_Workforce_Pct": ("Women_perm", "Perm_employees")}

REAL_FIELDS = ["Scope 1 (tCO2e)", "Scope 2 (tCO2e)", "Energy (GJ)", "Renewable energy (%)", "Water consumed (KL)",
               "Women, permanent employees (%)"]


def table():
    """One row per company with the fields we could verify; blanks where the filing did not give them."""
    import pandas as pd
    rows = []
    for c in COMPANIES:
        pct = {k: (round(100 * c[a] / c[b], 1) if c[a] is not None and c[b] else None) for k, (a, b) in DERIVED.items()}
        rows.append({"Company": c["Company"], "Sector": c["Sector"], "FY": c["FY"],
                     "Scope 1 (tCO2e)": c["Scope1_tCO2e"], "Scope 2 (tCO2e)": c["Scope2_tCO2e"],
                     "Energy (GJ)": c["Energy_GJ"], "Renewable energy (%)": pct["Renewable_Energy_Pct"],
                     "Water consumed (KL)": c["Water_KL"], "Women, permanent employees (%)": pct["Women_Workforce_Pct"]})
    return pd.DataFrame(rows)


def compare(this):
    """Where each real company's renewable share and women share would sit among the fictional companies
    of the same sector (percentile, 0-100). Shows how the fictional data relate to real filings."""
    import pandas as pd
    out = []
    t = table()
    for _, r in t.iterrows():
        peers = this[this["Sector"] == r["Sector"]]
        row = {"Company": r["Company"], "Sector": r["Sector"]}
        for real, fake, short in (("Renewable energy (%)", "Renewable_Energy_Pct", "Renewable"),
                                  ("Women, permanent employees (%)", "Women_Workforce_Pct", "Women")):
            v = r[real]
            row[f"{short} % (real)"] = v
            row[f"{short}: percentile vs fictional peers"] = (
                None if pd.isna(v) else round(100 * float((peers[fake].dropna() < v).mean())))
        out.append(row)
    return pd.DataFrame(out)


def sources_md():
    lines = []
    for c in COMPANIES:
        links = "; ".join(f"[{t}]({u})" for t, u in c["sources"])
        lines.append(f"- **{c['Company']}** (FY {c['FY']}): {links}." + (f" {c['note']}" if c["note"] else ""))
    return "\n".join(lines)
