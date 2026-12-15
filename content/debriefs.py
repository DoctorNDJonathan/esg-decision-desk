"""Plain-language debriefs shown after each round is locked. Numbers are filled in from live
results computed by engine/ (never typed in by hand). One business lesson per round."""

R1 = """**Which charts earned their place?** Four of the eight help: the **spread of scores** (only
{share_above:.0%} of companies reach the cut-off of 60), **score by sector**, **GHG vs score coloured by
sector** and **score when a KPI is left blank**.

The pooled GHG scatter is a trap. Across all companies, GHG intensity explains **{pooled_r2:.0%}** of the
score, but **within** a sector only **{within_r2:.0%}**. Sector drives both emissions and the rating, so
the pooled chart mostly shows the difference between cement and IT.

*Business lesson:* look at the outcome's spread and the sector mix first, and compare like with like.
*Reference:* Hastie, Tibshirani & Friedman (2009), *Elements of Statistical Learning*, ch. 2."""

R2 = """**Silence is not a zero.** Companies that left water intensity or LTIFR blank score
**{blank_mean:.1f}** on average, against **{report_mean:.1f}** for those that reported. Rater A caps
non-disclosers at 45.

- *Drop rows* throws away {dropped} training companies and still has to guess for blank filers next year.
- *Fill with 0* tells the model "zero water, zero injuries", the best possible values. Many office firms
  really do report an LTIFR of 0, so silent firms hide among the safest ones.
- *Median* hides the gap. *Median + "was blank" flag* keeps the rows **and** lets a tree split on silence.

*Business lesson:* ask **why** a value is missing before choosing how to fill it.
*Reference:* Little & Rubin (2019), *Statistical Analysis with Missing Data*, 3rd ed., Wiley."""

R3_LOCKED = """Locked: **{n} columns**. Their consequences show up in later rounds.

Before you move on, ask of every column: *would I know this before the rating exists?*"""

R3 = """*Business lesson:* for every column ask, **would I know this before the rating exists?**
*Reference:* Kaufman, Rosset, Perlich & Stitelman (2012), Leakage in data mining, *ACM TKDD* 6(4)."""

R4 = """**A deeper tree memorises.** At depth 15 the tree scores R² **{d15_train:.2f}** on companies it has
seen but only **{d15_val:.2f}** on validation. Validation error is lowest at depth **{best}**.

**Trust a leaf only as far as its size.** Your tree has **{small_leaves}** leaves built on fewer than 5
companies. Each one gives a confident-looking score from a handful of examples. Raise *minimum
companies per leaf* to stop that.

**Why a tree?** Its rules can be read aloud to the investment committee and checked against the rater's
method (Rudin, 2019). The price is that one tree is unstable: small changes in the data can change its
splits, and it predicts in steps (Hastie et al., 2009, §9.2). The best tree here has validation RMSE
**{tree_rmse:.2f}** points.

*Business lesson:* choose complexity on unseen data, not on the data you trained on.
*References:* Breiman et al. (1984), *Classification and Regression Trees*; Rudin (2019), *Nature Machine
Intelligence* 1, 206–215."""

R5 = """**RMSE is not the decision.** Your model's validation RMSE is **{rmse:.2f}** points, but what the fund
feels is the shortlist: **{wi} wrongly included** (greenwashing risk) and **{we} wrongly excluded**
(missed investments). Errors far from 60 change nothing; errors near 60 change the fund.

Raising the cut-off a little above 60 trades wrong inclusions for wrong exclusions. Errors also differ by
sector: the worst sector's RMSE is **{worst_rmse:.1f}** ({worst_sector}), the best's **{best_rmse:.1f}**.

*Business lesson:* judge a model by the decisions it changes, not only by its error.
*Reference:* SEBI circular SEBI/HO/IMD/IMD-I-PoD1/P/CIR/2023/125 (ESG schemes), 20 July 2023."""

R6_LEAK = """**Leakage.** You kept `ESG_Fund_Ownership_Pct`. ESG funds buy *after* a rating is published, so
this column was computed from the very score you were predicting. Validation R² looked excellent
(**{val_r2:.2f}**). Next year's filers have no rating yet, so the column is blank and R² fell to
**{next_r2:.2f}**. Shortlist accuracy: **{acc:.0%}**.
*Reference:* Kaufman et al. (2012), *ACM TKDD* 6(4)."""

R6_CLEAN = """**No leakage.** You left out `ESG_Fund_Ownership_Pct`, which is decided from the rating itself and
is blank for new filers. Next-year R²: **{next_r2:.2f}**, close to what validation promised
(**{val_r2:.2f}**)."""

R6_EXTRA = """**Trees cannot predict beyond what they have seen.** This year no company had more than 60%
renewables. Next year {n_above} do, and the tree treats 85% like 60%: their scores are under-predicted by
**{err_above:.1f}** points on average, against **{err_rest:.1f}** for the rest. {model_note}

**A model learns its rater's method, not the truth.** Rater B weights pillars differently, scores
intensity in absolute terms and ignores silence. Of Rater A's **{a}** next-year shortlist, only **{ab}**
are also on Rater B's **{b}**. Real ratings disagree in the same way: Berg, Kölbel & Rigobon (2022)
find correlations between providers of 0.38 to 0.71. Two raters, two different funds.

*Business lessons:* check that new data sits inside the range you trained on; and say whose rating your
model reproduces.
*References:* Berg, Kölbel & Rigobon (2022), *Review of Finance* 26(6), 1315–1344;
Hastie et al. (2009), §9.2."""

WHATIF = """**Counterfactual advice.** The cheapest change is the one that crosses a split the tree already uses.
A change that does not cross a split changes nothing, however large. This is advice about the
**model**, not proof that the company has become more sustainable.
*Reference:* Wachter, Mittelstadt & Russell (2018), Counterfactual explanations without opening the black
box, *Harvard Journal of Law & Technology* 31(2)."""

R2_FE = """**Feature engineering is a hypothesis, tested on unseen companies.** At each option's best depth,
validation RMSE is **{raw:.2f}** with raw columns, **{count:.2f}** with the count of blank KPIs,
**{rel:.2f}** with sector-relative intensities and **{log:.2f}** with log GHG intensity.

- *Count of blank KPIs* gives the tree one column for Rater A's disclosure gate, so one split can find
  the silent companies.
- *Sector-relative intensity* copies how Rater A benchmarks emissions, yet it need not help: the tree can
  already split on `Sector`, and every extra column is one more chance to fit noise.
- *Log GHG* builds the **same tree** on the training data, because a tree only uses the order of values.
  Only the cut point between two training companies moves, which can flip an unseen company or two.

*Business lesson:* build features from how the outcome is decided (here, the rater's method), then keep
only those that help on data the model has not seen.
*References:* Kuhn & Johnson (2019), *Feature Engineering and Selection*, CRC Press;
Hastie, Tibshirani & Friedman (2009), *Elements of Statistical Learning*, §9.2."""
