# ESG Rating Desk: the two (fictional) rating methods

Companies, KPIs and ratings in this app are **fictional**. The inputs follow the nine attributes of SEBI's
BRSR Core (SEBI circular SEBI/HO/CFD/CFD-SEC-2/P/CIR/2023/122, 12 July 2023). The two raters below are
invented for teaching. They show one real fact: providers differ in **scope, measurement and weights**, so
their scores disagree (Berg, Kölbel & Rigobon, 2022, *Review of Finance* 26(6), 1315–1344).

Code: `engine/raters.py`. Data: `scripts/generate_data.py` (seed 42). Numbers: `docs/verified_numbers_esg.md`.

## Rater A (the score students predict)

**1. Pillar points.** Every rule is a threshold, as in most published rating methods.

| Pillar | Rule | Points |
| --- | --- | --- |
| E | Base | 30 |
| E | GHG, energy and water intensity: quintile *within the company's sector* (lower is better), averaged | 0 to 10 |
| E | Renewable energy: 20–40% / above 40% | +10 / +20 |
| E | Renewable energy, continuous | +0.40 per % |
| E | Waste recycled at least 60% | +4 |
| E | Water intensity not disclosed (scored as worst quintile as well) | −6 |
| S | Base | 45 |
| S | LTIFR above 1.0 / below 0.3 | −15 / +6 |
| S | LTIFR not disclosed (scored as sector 95th percentile as well) | −6 |
| S | Women at least 30% of workforce | +8 |
| S | MSME sourcing at least 30% | +3 |
| S | More than 5 complaints per ₹1,000 crore revenue | −5 |
| G | Base | 45 |
| G | Independent directors at least 50% | +10 |
| G | Related-party share above 20% | −10 |
| G | BRSR Core assured | +5 |
| G | Controversies | −5 each (max −15) |
| G | Leadership: no controversies AND independent board AND assured | +6 |

**2. Sector materiality weights (E / S / G).** Heavy industry (cement, steel & metals, power) 65 / 20 / 15.
IT and banking 15 / 40 / 45. FMCG, pharma, auto 40 / 30 / 30.

**3. Scale.** Raw points are mapped to a 0–100 scale with fixed constants (raw mean 45.32, raw SD 10.61 →
mean 55, SD 15).

**4. Transition bonus.** +0.35 points for every renewable % above 40, in every sector.

**5. Analyst judgement.** Random noise, N(0, 5).

**6. Gates (caps applied last).**
- 2 or more controversies: score capped at 50.
- Not BRSR Core assured: score capped at 75.
- Water intensity or LTIFR left blank: score capped at 45. *Rater A penalises silence.*

**7.** Clip to 0–100, round to one decimal.

## Rater B (revealed in Round 6 only)

| Difference from Rater A | Rater B |
| --- | --- |
| Weights | E 60 / S 20 / G 20, the same for every sector |
| Intensities | **Absolute**: one economy-wide benchmark, so cement and steel always look worse than IT |
| Scope 3 | Disclosure rewarded (+15 E points) |
| MSME sourcing | Ignored |
| Missing KPI | Filled with the **sector median** (no penalty for silence) |
| Rules | Mostly continuous, no gates |
| Analyst judgement | N(0, 13) |

Scale constants: raw mean 52.9, raw SD 17.9 → mean 55, SD 15.

Result (this year): corr(Rater A, Rater B) = 0.534, inside the 0.38–0.71 range Berg et al. (2022) report
between real providers. See `docs/verified_numbers_esg.md` for the overlap of the two shortlists.

## How the data were generated (summary)

- 600 companies "this year", 200 new filers "next year"; 8 sectors; Large / Mid / Small bands.
- A hidden quality factor per company drives most KPIs, so good companies tend to be good on many KPIs.
  Heavy-industry sectors have lower average quality.
- Intensities are lognormal around sector medians (cement, steel and power far above IT and banking).
  GHG intensity depends only weakly on quality *within* a sector, so it is mostly a **sector** signal.
- Renewables are capped at 60% this year. About 30% of next year's filers (mostly stronger firms) signed
  renewable power deals and reach up to 90%, beyond anything in the training data.
- Many IT, banking and FMCG firms report LTIFR of exactly 0 (no lost-time injuries). So "fill blanks
  with 0" mixes silent companies with genuinely safe ones.
- **Missing not at random:** weaker companies leave Water intensity (about 14%) and LTIFR (about 9%) blank
  more often; office-based firms leave LTIFR blank more often.
- **Planted leakage:** `ESG_Fund_Ownership_Pct` = share of the company held by ESG funds at year end.
  Funds buy *after* the rating is published, so it is computed from the Rater A score
  (0.15 × score − 4 + N(0, 0.6), floored at 0). New filers have no rating yet, so it is blank next year.
  (Kaufman, Rosset, Perlich & Stitelman, 2012, *ACM TKDD* 6(4).)

## References
- SEBI (2023). Circular SEBI/HO/CFD/CFD-SEC-2/P/CIR/2023/122, *BRSR Core*, 12 July 2023.
- SEBI (2023). Circular SEBI/HO/IMD/IMD-I-PoD1/P/CIR/2023/125, *ESG schemes*, 20 July 2023.
- Berg, F., Kölbel, J. F. & Rigobon, R. (2022). Aggregate confusion: The divergence of ESG ratings.
  *Review of Finance*, 26(6), 1315–1344. https://doi.org/10.1093/rof/rfac033
- Kaufman, S., Rosset, S., Perlich, C. & Stitelman, O. (2012). Leakage in data mining. *ACM TKDD*, 6(4).
