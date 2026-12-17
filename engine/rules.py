"""Turn a fitted decision tree regressor into rules a committee can read aloud
(Rudin, 2019, Nature Machine Intelligence 1, 206-215), and trace one company's path."""
import numpy as np
import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from sklearn.tree import plot_tree


def _parts(pipe):
    prep, tree = pipe.named_steps["prep"], pipe.named_steps["model"]
    if not hasattr(tree, "tree_"):
        raise ValueError("rules need a decision tree model")
    return prep, tree, list(prep.get_feature_names_out())


def condition(name, threshold, go_left, categories=()):
    """Plain-English test for one split. go_left=True means value <= threshold."""
    if name.startswith("missingindicator_"):
        col = name.removeprefix("missingindicator_")
        return f"{col} was {'reported' if go_left else 'left blank'}"
    for cat in categories:                       # one-hot column such as Sector_Cement
        if name.startswith(cat + "_"):
            level = name[len(cat) + 1:]
            return f"{cat} is {'not ' if go_left else ''}{level}"
    num = f"{threshold:,.0f}" if abs(threshold) >= 10_000 else f"{threshold:.3g}"
    return f"{name} {'<=' if go_left else '>'} {num}"


def _categories(prep):
    cat = [t for t in prep.transformers_ if t[0] == "cat"]
    return list(cat[0][2]) if cat else []


def rules(pipe, max_depth=None):
    """List of dicts: conditions, predicted score, companies in the leaf (training rows)."""
    prep, tree, names = _parts(pipe)
    cats, t = _categories(prep), tree.tree_
    out = []

    def walk(node, conds, depth):
        leaf = t.children_left[node] == -1 or (max_depth is not None and depth == max_depth)
        if leaf:
            out.append({"conditions": conds, "score": float(t.value[node][0][0]),
                        "companies": int(t.n_node_samples[node])})
            return
        f, thr = names[t.feature[node]], t.threshold[node]
        walk(t.children_left[node], conds + [condition(f, thr, True, cats)], depth + 1)
        walk(t.children_right[node], conds + [condition(f, thr, False, cats)], depth + 1)

    walk(0, [], 0)
    return out


def rules_text(pipe, max_depth=None):
    lines = []
    for r in rules(pipe, max_depth):
        cond = " AND ".join(r["conditions"]) or "always"
        lines.append(f"IF {cond} THEN score ~ {r['score']:.1f}  ({r['companies']} companies)")
    return "\n".join(lines)


def path(pipe, company):
    """Steps one company takes through the tree. `company` is a one-row DataFrame of inputs."""
    prep, tree, names = _parts(pipe)
    cats, t = _categories(prep), tree.tree_
    x = np.asarray(pipe[:-1].transform(company), dtype=float)[0]
    steps, node = [], 0
    while t.children_left[node] != -1:
        f, thr = t.feature[node], t.threshold[node]
        left = x[f] <= thr
        value = x[f]
        steps.append({"test": condition(names[f], thr, left, cats), "feature": names[f],
                      "value": float(value), "threshold": float(thr), "went_left": bool(left)})
        node = t.children_left[node] if left else t.children_right[node]
    return {"steps": steps, "score": float(t.value[node][0][0]),
            "companies": int(t.n_node_samples[node]), "spread": float(np.sqrt(t.impurity[node]))}


def leaf_sizes(pipe):
    _, tree, _ = _parts(pipe)
    t = tree.tree_
    return pd.Series(t.n_node_samples[t.children_left == -1], name="companies_in_leaf")


def counterfactuals(pipe, company, cutoff, scales, medians, allowed=None, top=3):
    """Cheapest single-KPI changes that move this company across the cut-off.

    Only values just past the tree's own split points can change its prediction, so those are the
    candidates. Cost = size of the change in standard deviations of that KPI (scales). A blank KPI
    starts from the median, and the change also means disclosing it.
    """
    base = float(pipe.predict(company)[0])
    want_up = base < cutoff
    sector = company["Sector"].iloc[0] if "Sector" in company else None
    out = []
    for col in company.columns:
        if col not in scales or (allowed is not None and col not in allowed):
            continue
        thr = split_points(pipe, col, sector)
        if not thr:
            continue
        old = company[col].iloc[0]
        blank = pd.isna(old)
        start = medians[col] if blank else float(old)
        for th in thr:
            for new in (th - 1e-6 * max(1.0, abs(th)), th + 1e-6 * max(1.0, abs(th))):
                trial = company.copy()
                trial[col] = new
                p = float(pipe.predict(trial)[0])
                if (p >= cutoff) == want_up:
                    out.append({"kpi": col, "from": None if blank else float(old), "to": float(new),
                                "disclose": bool(blank), "new_score": p,
                                "cost_sd": float(abs(new - start) / scales[col])})
    best = {}
    for c in sorted(out, key=lambda c: c["cost_sd"]):
        best.setdefault(c["kpi"], c)
    return {"score": base, "changes": sorted(best.values(), key=lambda c: c["cost_sd"])[:top]}


def tree_figure(pipe, max_depth=3):
    """Draw the fitted tree with scikit-learn's plot_tree, showing at most `max_depth` levels
    (deeper branches appear as "(...)"). Each box shows the split, the training companies in it
    and their average score. Uses a matplotlib Figure, not pyplot, so it is safe in Streamlit."""
    prep, tree, names = _parts(pipe)
    shown = min(max_depth, tree.get_depth())
    leaves = shown_leaves(pipe, shown)
    per = 2.3 if shown <= 3 else (2.4 if shown == 4 else 1.9)
    fig = Figure(figsize=(max(8, per * max(leaves, 2 ** min(shown, 4) if shown <= 4 else leaves)),
                          1.9 * (shown + 1) + 0.6), layout="constrained")
    FigureCanvasAgg(fig)                         # plot_tree needs a renderer to size its boxes
    ax = fig.subplots()
    plot_tree(tree, max_depth=shown, feature_names=[n.removeprefix("missingindicator_") + "_left_blank"
                                                    if n.startswith("missingindicator_") else n for n in names],
              filled=True, rounded=True, impurity=False, precision=2, fontsize=10 if shown <= 3 else (8 if shown == 4 else 7), ax=ax)
    return fig


def shown_leaves(pipe, levels):
    """Boxes on the bottom row of a picture cut at `levels`: real leaves above it plus nodes at it."""
    _, tree, _ = _parts(pipe)
    t = tree.tree_

    def count(node, depth):
        if t.children_left[node] == -1 or depth == levels:
            return 1
        return count(t.children_left[node], depth + 1) + count(t.children_right[node], depth + 1)

    return count(0, 0)


def tree_png(pipe, levels, dpi=100):
    """PNG bytes of the tree picture, for pictures too wide for the screen (shown in a scroll box)."""
    return tree_png_root(pipe, levels, dpi)[0]


def tree_png_root(pipe, levels, dpi=100):
    """(PNG bytes, x position of the root box as a share of the picture's width, 0-1)."""
    import io
    fig = tree_figure(pipe, levels)
    fig.canvas.draw()
    box = fig.axes[0].texts[0].get_window_extent()
    root = float((box.x0 + box.x1) / 2 / fig.bbox.width)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi)
    return buf.getvalue(), root


def split_points(pipe, col, sector=None):
    """Sorted thresholds where the tree splits on KPI `col` (raw units), including splits on a
    column engineered from it in Round 2 (log, or relative to `sector`'s median). A tree's
    prediction is constant between these, so a what-if score only moves when a value crosses one."""
    _, tree, names = _parts(pipe)
    t = tree.tree_
    inner = t.children_left != -1
    out = set()
    if col in names:
        out |= {float(x) for x in np.unique(t.threshold[inner & (t.feature == names.index(col))])}
    eng = pipe.named_steps.get("eng")
    if eng is not None:
        for i, name in enumerate(names):
            if name.startswith(col + "_") and (name.endswith("_log") or name.endswith("_vs_Sector")):
                for x in np.unique(t.threshold[inner & (t.feature == i)]):
                    raw = eng.to_raw(name, float(x), sector)
                    if raw and raw[0] == col:
                        out.add(raw[1])
    return sorted(out)


def model_fixes(runs, company, actual, mandate, cutoff):
    """How the student's own settings would have treated this company: one row per tree depth.
    `runs` maps depth -> fitted pipeline. The decision is right when (prediction >= cutoff)
    matches (actual >= mandate)."""
    rows = []
    for depth, pipe in runs.items():
        p = float(pipe.predict(company)[0])
        rows.append({"depth": depth, "predicted": p, "right": (p >= cutoff) == (actual >= mandate)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- executive-summary statements
# Rules restated as plain sentences a committee can share: conditions on the same column are merged
# into one range, column names become words, and only the groups that matter are reported
# (Rudin, 2019, Nature Machine Intelligence 1, 206-215; Miller, 2019, Artificial Intelligence 267, 1-38).
PLAIN = {
    "GHG_Intensity": ("GHG intensity", " tCO2e per ₹ crore"), "Energy_Intensity": ("energy intensity", " GJ per ₹ crore"),
    "Water_Intensity": ("water intensity", " KL per ₹ crore"), "Waste_Intensity": ("waste intensity", " t per ₹ crore"),
    "Renewable_Energy_Pct": ("renewable energy", "%"), "Waste_Recycled_Pct": ("waste recycled", "%"),
    "Hazardous_Waste_Pct": ("hazardous waste", "% of waste"), "Water_Discharge_Treated_Pct": ("treated discharge", "%"),
    "Women_Workforce_Pct": ("women in the workforce", "%"), "Female_Wages_Pct": ("wages paid to women", "%"),
    "Independent_Directors_Pct": ("independent directors", "% of the board"),
    "Related_Party_Share_Pct": ("related-party trade", "%"), "Customer_Data_Breach_Pct": ("data breaches", "% of cyber events"),
    "LTIFR": ("lost-time injury rate (LTIFR)", ""), "Days_Payable": ("days to pay suppliers", " days"),
    "MSME_Sourcing_Pct": ("buying from small suppliers (MSMEs)", "%"), "Wellbeing_Spend_Pct_Revenue": ("wellbeing spend", "% of revenue"),
    "Smaller_Towns_Wages_Pct": ("wages paid in smaller towns", "%"), "Revenue_Cr": ("revenue", " ₹ crore"),
    "Scope1_Emissions_tCO2e": ("Scope 1 emissions", " tCO2e"), "Scope2_Emissions_tCO2e": ("Scope 2 emissions", " tCO2e"),
    "Total_Energy_GJ": ("energy use", " GJ"), "Water_Consumption_KL": ("water use", " KL"), "Total_Waste_MT": ("waste", " t"),
    "ESG_Fund_Ownership_Pct": ("ESG-fund ownership", "%"),
    "Dealer_Sales_Pct": ("sales through dealers", "%"), "Top10_Dealers_Pct": ("sales to the top 10 dealers", "%"),
    "Trading_House_Purchase_Pct": ("buying through trading houses", "%"),
    "Top10_Trading_Houses_Pct": ("buying from the top 10 trading houses", "%"),
}
COUNTS = {"Controversies": "controversies", "Fatalities": "fatalities", "Permanent_Disabilities": "permanent disabilities",
          "POSH_Complaints": "harassment complaints", "POSH_Upheld": "upheld harassment complaints",
          "Consumer_Complaints": "consumer complaints per ₹1,000 crore", "KPIs_Left_Blank": "core KPIs left blank"}

YESNO = {"BRSR_Core_Assured": ("have their BRSR Core figures assured", "do not have their BRSR Core figures assured"),
         "Scope3_Disclosed": ("disclose Scope 3 emissions", "do not disclose Scope 3 emissions")}


def _num(x):
    return f"{x:,.0f}" if abs(x) >= 100 else f"{x:.3g}"


def _base(name):
    """Raw column behind a model column (engineered and one-hot names map back to their source)."""
    if name.startswith("missingindicator_"):
        return name.removeprefix("missingindicator_")
    for suf in ("_log", "_vs_Sector"):
        if name.endswith(suf):
            return name[: -len(suf)]
    return name


def _walk_raw(pipe, max_depth=None):
    prep, tree, names = _parts(pipe)
    t = tree.tree_
    out = []

    def walk(node, conds, depth):
        if t.children_left[node] == -1 or (max_depth is not None and depth == max_depth):
            out.append({"conds": conds, "score": float(t.value[node][0][0]), "companies": int(t.n_node_samples[node])})
            return
        f, thr = names[t.feature[node]], float(t.threshold[node])
        walk(t.children_left[node], conds + [(f, thr, True)], depth + 1)
        walk(t.children_right[node], conds + [(f, thr, False)], depth + 1)

    walk(0, [], 0)
    return out, _categories(prep)


def describe(conds, cats=()):
    """Merge a list of (column, threshold, went_left) tests into plain phrases, in order of first use."""
    groups = {}
    for name, thr, left in conds:
        cat = next((c for c in cats if name.startswith(c + "_")), None)
        key = cat or name
        g = groups.setdefault(key, {"lo": None, "hi": None, "is": None, "not": [], "cat": cat})
        if cat:
            level = name[len(cat) + 1:]
            if left:
                g["not"].append(level)
            else:
                g["is"] = level
        elif left:
            g["hi"] = thr if g["hi"] is None else min(g["hi"], thr)
        else:
            g["lo"] = thr if g["lo"] is None else max(g["lo"], thr)
    sector, phrases = None, []
    for key, g in groups.items():
        if g["cat"] == "Sector":
            sector = f"in {g['is']}" if g["is"] else "outside " + _and(g["not"])
        elif g["cat"] in YESNO:
            yes = g["is"] == "Yes" or (g["is"] is None and "No" in g["not"])
            phrases.append(YESNO[g["cat"]][0 if yes else 1])
        elif g["cat"] == "Market_Cap_Band":
            phrases.append(f"are {g['is']}-cap" if g["is"] else f"are not {_or(g['not'])}-cap")
        elif g["cat"]:
            label = key.replace("_", " ").lower()
            phrases.append(f"have {label} {g['is']}" if g["is"] else f"do not have {label} {_or(g['not'])}")
        elif key.startswith("missingindicator_"):
            label = PLAIN.get(_base(key), (_base(key).replace("_", " "),))[0]
            phrases.append(f"left {label} blank" if g["lo"] is not None else f"reported {label}")
        elif key in COUNTS:
            lo = None if g["lo"] is None else int(np.floor(g["lo"])) + 1
            hi = None if g["hi"] is None else int(np.floor(g["hi"]))
            w = COUNTS[key]
            if hi == 0:
                phrases.append(f"have no {w}")
            elif lo is not None and hi is not None:
                phrases.append(f"have {lo} to {hi} {w}" if lo < hi else f"have {lo} {w}")
            elif lo is not None:
                phrases.append(f"have {lo} or more {w}")
            else:
                phrases.append(f"have {hi} or fewer {w}")
        elif key.endswith("_vs_Sector"):
            label = PLAIN.get(_base(key), (_base(key),))[0]
            parts = []
            if g["lo"] is not None:
                parts.append(f"above {g['lo']:.2g}×")
            if g["hi"] is not None:
                parts.append(f"at most {g['hi']:.2g}×")
            phrases.append(f"have {label} " + " and ".join(parts) + " their sector's median")
        else:
            lo, hi = g["lo"], g["hi"]
            if key.endswith("_log"):
                lo, hi = (None if lo is None else 10 ** lo), (None if hi is None else 10 ** hi)
            label, unit = PLAIN.get(_base(key), (_base(key).replace("_", " "), ""))
            if lo is not None and hi is not None:
                phrases.append(f"have {label} between {_num(lo)} and {_num(hi)}{unit}")
            elif lo is not None:
                phrases.append(f"have {label} above {_num(lo)}{unit}")
            else:
                phrases.append(f"have {label} of {_num(hi)}{unit} or less")
    return sector, phrases


def _and(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def _or(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " or " + xs[-1]


def group_phrase(conds, cats=()):
    """'Companies in Cement that have renewable energy above 32% and have no controversies'."""
    sector, phrases = describe(conds, cats)
    s = "Companies" + (f" {sector}" if sector else "")
    return s + (" that " + _and(phrases) if phrases else "") if (sector or phrases) else "All companies"


def drivers(pipe, top=3):
    """Raw columns that carry most of the tree's splitting power (impurity importance)."""
    _, tree, names = _parts(pipe)
    imp = pd.Series(tree.feature_importances_, index=names)
    cats = [c for c in ("Sector", "Market_Cap_Band", "Scope3_Disclosed", "BRSR_Core_Assured")]
    by = imp.groupby([next((c for c in cats if n.startswith(c + "_")), _base(n)) for n in imp.index]).sum()
    by = by[by > 0].sort_values(ascending=False)
    return by.head(top)


def _word(col):
    if col == "Sector":
        return "sector"
    return PLAIN.get(col, (COUNTS.get(col, col.replace("_", " ")),))[0]


def summary(pipe, cutoff=60, depth=3, top=2, min_share=0.03):
    """Executive-summary statements for a fitted tree: what drives the score, which groups score highest
    and lowest, and how many companies clear the cut-off. Groups are the tree's nodes `depth` levels down."""
    groups, cats = _walk_raw(pipe, max_depth=depth)
    n = sum(g["companies"] for g in groups)
    big = [g for g in groups if g["companies"] >= max(5, min_share * n)] or groups
    d = drivers(pipe)
    out = []
    if len(d):
        out.append(f"**What moves the score most:** {_and([_word(c) for c in d.index])} "
                   f"(together {d.sum():.0%} of what the tree learned).")
    hi = sorted(big, key=lambda g: -g["score"])[:top]
    lo = sorted([g for g in big if g not in hi], key=lambda g: g["score"])[:top]
    for i, g in enumerate(hi):
        out.append(f"**{'Score highest' if i == 0 else 'Next highest'} (about {g['score']:.0f}):** "
                   f"{group_phrase(g['conds'], cats)} ({g['companies']} companies).")
    for i, g in enumerate(lo):
        out.append(f"**{'Score lowest' if i == 0 else 'Next lowest'} (about {g['score']:.0f}):** "
                   f"{group_phrase(g['conds'], cats)} ({g['companies']} companies).")
    ok = [g for g in groups if g["score"] >= cutoff]
    share = sum(g["companies"] for g in ok) / n if n else 0
    out.append(f"**Against the {cutoff} cut-off:** {len(ok)} of {len(groups)} groups average {cutoff} or more; "
               f"they hold {share:.0%} of the training companies.")
    return out


def path_summary(pipe, company):
    """One sentence for one company: the group the tree placed it in and that group's average."""
    p = path(pipe, company)
    prep, tree, names = _parts(pipe)
    conds = [(s["feature"], s["threshold"], s["went_left"]) for s in p["steps"]]
    phrase = group_phrase(conds, _categories(prep))
    phrase = phrase[0].lower() + phrase[1:]
    return (f"The tree placed this company with **{phrase}**. Those {p['companies']} training companies "
            f"average **{p['score']:.1f}**.")
