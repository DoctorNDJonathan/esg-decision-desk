"""Turn a fitted decision tree regressor into rules a committee can read aloud
(Rudin, 2019, Nature Machine Intelligence 1, 206-215), and trace one company's path."""
import numpy as np
import pandas as pd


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
    return f"{name} {'<=' if go_left else '>'} {threshold:.3g}"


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
    x = np.asarray(prep.transform(company), dtype=float)[0]
    steps, node = [], 0
    while t.children_left[node] != -1:
        f, thr = t.feature[node], t.threshold[node]
        left = x[f] <= thr
        value = x[f]
        steps.append({"test": condition(names[f], thr, left, cats), "feature": names[f],
                      "value": float(value), "threshold": float(thr)})
        node = t.children_left[node] if left else t.children_right[node]
    return {"steps": steps, "score": float(t.value[node][0][0]),
            "companies": int(t.n_node_samples[node])}


def leaf_sizes(pipe):
    _, tree, _ = _parts(pipe)
    t = tree.tree_
    return pd.Series(t.n_node_samples[t.children_left == -1], name="companies_in_leaf")
