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
    leaves = 2 ** max(shown, 1)
    fig = Figure(figsize=(max(8, (2.3 if shown <= 3 else 2.4) * leaves), 1.9 * (shown + 1) + 0.6), layout="constrained")
    FigureCanvasAgg(fig)                         # plot_tree needs a renderer to size its boxes
    ax = fig.subplots()
    plot_tree(tree, max_depth=shown, feature_names=[n.removeprefix("missingindicator_") + "_left_blank"
                                                    if n.startswith("missingindicator_") else n for n in names],
              filled=True, rounded=True, impurity=False, precision=2, fontsize=10 if shown <= 3 else 8, ax=ax)
    return fig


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
