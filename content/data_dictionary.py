"""Data dictionary for the Features screen: what each column means, its unit, and open sources.

Companies and values are fictional; the definitions follow the public frameworks linked below.
"""

SOURCES = {
    "brsr_core": ("SEBI BRSR Core circular (12 Jul 2023)",
                  "https://www.sebi.gov.in/legal/circulars/jul-2023/brsr-core-framework-for-assurance-and-esg-disclosures-for-value-chain_73854.html"),
    "brsr": ("SEBI BRSR circular (10 May 2021)",
             "https://www.sebi.gov.in/legal/circulars/may-2021/business-responsibility-and-sustainability-reporting-by-listed-entities_50096.html"),
    "ghg": ("GHG Protocol Corporate Standard (WRI/WBCSD)",
            "https://www.wri.org/research/greenhouse-gas-protocol-0"),
    "scope2": ("GHG Protocol Scope 2 Guidance",
               "https://www.wri.org/research/ghg-protocol-scope-2-guidance"),
    "scope3": ("GHG Protocol Scope 3 Standard",
               "https://ghgprotocol.org/standards/scope-3-standard"),
    "gri": ("GRI Standards (free download)",
            "https://www.globalreporting.org/how-to-use-the-gri-standards/gri-standards-english-language/"),
    "gri303": ("GRI 303: Water and Effluents",
               "https://www.globalreporting.org/publications/documents/english/gri-303-water-and-effluents-2018/"),
    "gri306": ("GRI 306: Waste",
               "https://www.globalreporting.org/publications/documents/english/gri-306-effluents-and-waste-2016/"),
    "gri403": ("GRI 403: Occupational Health and Safety",
               "https://www.globalreporting.org/publications/documents/english/gri-403-occupational-health-and-safety-2018/"),
    "ilo": ("ILOSTAT: occupational safety and health statistics",
            "https://ilostat.ilo.org/methods/concepts-and-definitions/description-occupational-safety-and-health-statistics/"),
    "posh": ("POSH Act 2013 (India Code)", "https://www.indiacode.nic.in/handle/123456789/2104"),
    "msmed": ("MSMED Act 2006 (India Code)", "https://www.indiacode.nic.in/handle/123456789/2013"),
    "amfi": ("AMFI categorisation of stocks", "https://www.amfiindia.com/otherdata/categorisation-of-stocks"),
    "berg": ("Berg, Kölbel & Rigobon (2022), Review of Finance",
             "https://academic.oup.com/rof/article/26/6/1315/6590670"),
    "leak": ("Kaufman, Rosset & Perlich (2012), ACM TKDD", "https://doi.org/10.1145/2382577.2382579"),
}

# column: (plain meaning, unit, [source keys])
ENTRIES = {
    "Sector": ("Industry group. Raters weigh E, S and G differently by sector.", "8 sectors", ["berg"]),
    "Market_Cap_Band": ("Company size by market value, using India's mutual-fund bands.", "Large / Mid / Small", ["amfi"]),
    "Revenue_Cr": ("Annual revenue; the denominator for every intensity.", "₹ crore", ["brsr_core"]),
    "Scope1_Emissions_tCO2e": ("Direct greenhouse-gas emissions from sources the company owns.", "tCO2e", ["brsr_core", "ghg"]),
    "Scope2_Emissions_tCO2e": ("Indirect emissions from electricity and heat the company buys.", "tCO2e", ["brsr_core", "scope2"]),
    "GHG_Intensity": ("Scope 1 + 2 emissions per unit of revenue.", "tCO2e per ₹ crore", ["brsr_core", "ghg"]),
    "Scope3_Disclosed": ("Whether value-chain (Scope 3) emissions are reported.", "Yes / No", ["scope3"]),
    "Total_Energy_GJ": ("All energy consumed.", "GJ", ["brsr_core", "gri"]),
    "Energy_Intensity": ("Energy used per unit of revenue.", "GJ per ₹ crore", ["brsr_core", "gri"]),
    "Renewable_Energy_Pct": ("Share of energy from renewable sources.", "% of energy", ["brsr_core", "scope2"]),
    "Water_Consumption_KL": ("Water withdrawn and not returned.", "KL", ["brsr_core", "gri303"]),
    "Water_Intensity": ("Water consumed per unit of revenue. Often left blank.", "KL per ₹ crore", ["brsr_core", "gri303"]),
    "Water_Discharge_Treated_Pct": ("Share of discharged water that was treated first.", "% of discharge", ["brsr_core", "gri303"]),
    "Total_Waste_MT": ("All waste generated.", "tonnes", ["brsr_core", "gri306"]),
    "Waste_Intensity": ("Waste generated per unit of revenue.", "tonnes per ₹ crore", ["brsr_core", "gri306"]),
    "Hazardous_Waste_Pct": ("Share of waste that is hazardous.", "% of waste", ["brsr_core", "gri306"]),
    "Waste_Recycled_Pct": ("Share of waste recycled, reused or recovered.", "% of waste", ["brsr_core", "gri306"]),
    "Wellbeing_Spend_Pct_Revenue": ("Spending on employee health, insurance and wellbeing.", "% of revenue", ["brsr_core"]),
    "Fatalities": ("Work-related deaths of employees and workers.", "count", ["brsr_core", "gri403", "ilo"]),
    "Permanent_Disabilities": ("Injuries causing permanent disability.", "count", ["brsr_core", "gri403"]),
    "LTIFR": ("Lost-time injuries per million hours worked. Often left blank.", "per million hours", ["brsr_core", "gri403", "ilo"]),
    "Women_Workforce_Pct": ("Share of the workforce who are women.", "%", ["brsr", "gri"]),
    "Female_Wages_Pct": ("Share of gross wages paid to women.", "% of wages", ["brsr_core"]),
    "POSH_Complaints": ("Sexual-harassment complaints received.", "count", ["brsr_core", "posh"]),
    "POSH_Upheld": ("Sexual-harassment complaints upheld.", "count", ["brsr_core", "posh"]),
    "Smaller_Towns_Wages_Pct": ("Share of wages paid in smaller towns and rural areas.", "% of wage cost", ["brsr_core"]),
    "MSME_Sourcing_Pct": ("Share of purchases from micro, small and medium enterprises.", "% of purchases", ["brsr_core", "msmed"]),
    "Days_Payable": ("Average days taken to pay suppliers.", "days", ["brsr_core", "msmed"]),
    "Customer_Data_Breach_Pct": ("Share of cyber-security events that exposed customer data.", "% of events", ["brsr_core", "gri"]),
    "Consumer_Complaints": ("Consumer complaints relative to revenue.", "per ₹ 1,000 crore", ["brsr"]),
    "Trading_House_Purchase_Pct": ("Share of purchases made through trading houses.", "% of purchases", ["brsr_core"]),
    "Top10_Trading_Houses_Pct": ("Share of trading-house purchases from the top 10.", "%", ["brsr_core"]),
    "Dealer_Sales_Pct": ("Share of sales made through dealers or distributors.", "% of sales", ["brsr_core"]),
    "Top10_Dealers_Pct": ("Share of dealer sales going to the top 10.", "%", ["brsr_core"]),
    "Related_Party_Share_Pct": ("Share of purchases and sales with related parties.", "%", ["brsr_core"]),
    "Independent_Directors_Pct": ("Share of the board that is independent.", "% of board", ["brsr", "gri"]),
    "BRSR_Core_Assured": ("Whether an independent assurer checked the Core figures.", "Yes / No", ["brsr_core"]),
    "Controversies": ("ESG controversies in the past 3 years.", "count", ["berg"]),
    "ESG_Fund_Ownership_Pct": ("Shares held by ESG funds at year end, measured after ratings are published.",
                               "% of shares", ["leak"]),
}


def table(columns):
    """Markdown table for the given columns, in that order."""
    rows = ["| Column | What it measures | Unit | Open sources |", "| --- | --- | --- | --- |"]
    for c in columns:
        meaning, unit, keys = ENTRIES[c]
        links = "; ".join(f"[{SOURCES[k][0]}]({SOURCES[k][1]})" for k in keys)
        rows.append(f"| `{c}` | {meaning} | {unit} | {links} |")
    return "\n".join(rows)
