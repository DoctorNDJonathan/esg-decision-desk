"""Instructor answer key. Every number is read from docs/verified_numbers.json (scripts/verify_numbers.py)."""
import json

import config as C


def numbers():
    return json.loads((C.ROOT / "docs/verified_numbers.json").read_text())


def markdown():
    v = numbers()
    t, lk, li, d15 = v["tree_clean_best"], v["tree_leak_best"], v["linear_clean"], v["tree_depth15"]
    mo, sc, ex = v["missing_options"], v["sector_confound"], v["extrapolation"]
    return f"""
| Round | Trap | What the numbers show | Best decision |
| --- | --- | --- | --- |
| 1 Understand | Sector confound in raw GHG intensity | R² {sc['pooled_r2']:.2f} pooled vs {sc['within_sector_r2_weighted']:.2f} within sector | Look at score by sector and at who leaves KPIs blank |
| 2 Prepare | Water intensity and LTIFR are missing not at random; Rater A caps blank filers at 45 | Validation RMSE: fill 0 {mo['zero']['rmse']:.2f}, median {mo['median']['rmse']:.2f}, median + flag {mo['median_flag']['rmse']:.2f} | Median + a "was blank" flag |
| 3 Features | `{C.LEAK_COL}` is set after the rating and is blank next year | With it: validation R² {lk['validation']['r2']:.2f}, next year {lk['next_year']['r2']:.2f} | Drop it |
| 4 Model | Deep trees overfit | Depth 15: train R² {d15['train']['r2']:.2f}, validation {d15['validation']['r2']:.2f}. Best depth {v['best_depth']}: validation R² {t['validation']['r2']:.3f} | Depth near {v['best_depth']}, or linear regression (validation R² {li['validation']['r2']:.3f}) |
| 5 Evaluate | The model's error straddles the cut-off | Best tree validation RMSE {t['validation']['rmse']:.2f} points | Shortlist on a predicted score 0-5 points above the mandate |
| 6 Deploy | Renewables above {C.RE_CEILING}% next year are outside the training range; Rater B disagrees | Mean error {ex['mean_error_above_60']:+.2f} above {C.RE_CEILING}% vs {ex['mean_error_at_or_below_60']:+.2f} below | Show the shortlist with its errors (slide A) |

**Careful path** (clean features, median + flag, depth {v['best_depth']}): next-year RMSE {t['next_year']['rmse']:.2f},
shortlist accuracy {t['next_year']['shortlist_accuracy']:.0%}, decision quality 12/12.
**Careless path** (leak kept, fill 0, depth 15, cut-off 50): about 1/12.

Linear regression beats the tree on validation (R² {li['validation']['r2']:.3f} vs {t['validation']['r2']:.3f}), but the tree
does better next year (R² {t['next_year']['r2']:.3f} vs {li['next_year']['r2']:.3f}). Both earn full Round 4 marks.
Full figures: `docs/verified_numbers.md`.
"""
