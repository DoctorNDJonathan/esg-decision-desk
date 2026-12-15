"""Every number the app or the docs quote must reproduce here (docs/verified_numbers.json)."""
import hashlib
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pytest

import config as C
from content import code_snippets as S
from engine import data, notebook, raters, rules, scoring, simulate

matplotlib.use("Agg")
ROOT = Path(__file__).resolve().parents[1]
V = json.loads((ROOT / "docs/verified_numbers.json").read_text())
BEST = V["best_depth"]
CLEAN = data.clean_features()
LEAK = CLEAN + [C.LEAK_COL]


def close(got, want, tol=1e-4):
    return abs(got - want) <= tol


@pytest.fixture(scope="module")
def frames():
    return data.load()


def run(frames, **dec):
    return simulate.run(dec, *frames)


# ---------------------------------------------------------------- data and raters
def test_generator_is_reproducible(tmp_path):
    sys.path.insert(0, str(ROOT / "scripts"))
    import generate_data
    generate_data.main(tmp_path)
    for name in ["companies.csv", "next_year.csv"]:
        new = hashlib.md5((tmp_path / name).read_bytes()).hexdigest()
        old = hashlib.md5((C.DATA_DIR / name).read_bytes()).hexdigest()
        assert new == old, name


def test_target_distribution(frames):
    a = frames[0][C.TARGET]
    assert close(a.mean(), V["rater_a"]["mean"], 0.005) and close(a.std(), V["rater_a"]["sd"], 0.005)
    assert close((a >= C.CUTOFF).mean(), V["rater_a"]["share_at_or_above_cutoff"])


def test_rater_divergence(frames):
    this = frames[0]
    corr = np.corrcoef(this[C.TARGET], this[C.RATER_B])[0, 1]
    assert close(corr, V["raters"]["corr_a_b"]) and 0.45 <= corr <= 0.65


def test_leak_blank_next_year_and_gates_hold(frames):
    this, nxt = frames
    assert this[C.LEAK_COL].notna().all() and nxt[C.LEAK_COL].isna().all()
    silent = this[C.MISSING_COLS].isna().any(axis=1)
    assert (this.loc[silent, C.TARGET] <= raters.DISCLOSURE_CAP).all()
    assert (this.loc[this["Controversies"] >= 2, C.TARGET] <= 50).all()
    assert (this.loc[this["BRSR_Core_Assured"] == "No", C.TARGET] <= raters.ASSURANCE_CAP).all()


def test_all_phase1_checks_pass():
    assert all(V["checks_pass"].values())


# ---------------------------------------------------------------- models
def test_depth_curve_matches(frames):
    curve = simulate.depth_curve({"features": CLEAN}, this=frames[0], nxt=frames[1])
    for row, want in zip(curve.to_dict("records"), V["depth_curve"]):
        for k in ["train_rmse", "train_r2", "val_rmse", "val_r2"]:
            assert close(row[k], want[k]), (row["depth"], k)
    assert int(curve.loc[curve["val_rmse"].idxmin(), "depth"]) == V["best_depth"]


@pytest.mark.parametrize("key, dec", [
    ("mean_baseline", dict(model="baseline", features=CLEAN)),
    ("linear_clean", dict(model="linear", features=CLEAN)),
    ("tree_clean_best", dict(model="tree", depth=BEST, features=CLEAN)),
    ("tree_leak_best", dict(model="tree", depth=BEST, features=LEAK)),
    ("linear_leak", dict(model="linear", features=LEAK)),
    ("tree_depth15", dict(model="tree", depth=15, features=CLEAN)),
])
def test_model_metrics_match(frames, key, dec):
    r = run(frames, **dec)
    for which, part in [("train", "train"), ("valid", "validation"), ("next", "next_year")]:
        got, want = r.metrics(which), V[key][part]
        for k in ["rmse", "mae", "r2", "shortlist_accuracy"]:
            assert close(got[k], want[k]), (key, part, k)
        assert got["wrongly_included"] == want["wrongly_included"]
        assert got["wrongly_excluded"] == want["wrongly_excluded"]


def test_leak_looks_great_then_fails(frames):
    clean, leak = run(frames, depth=BEST, features=CLEAN), run(frames, depth=BEST, features=LEAK)
    assert leak.metrics("valid")["r2"] > 0.9 > clean.metrics("valid")["r2"]
    assert leak.metrics("next")["r2"] < clean.metrics("next")["r2"] - 0.3


@pytest.mark.parametrize("opt", ["drop", "zero", "median", "median_flag"])
def test_missing_options_match(frames, opt):
    r = run(frames, missing=opt, depth=BEST, features=CLEAN)
    want = V["missing_options"][opt]
    assert len(r.train) == want["rows_used"] and close(r.metrics("valid")["rmse"], want["rmse"])


def test_extrapolation_and_overlap(frames):
    r = run(frames, depth=BEST, features=CLEAN)
    ex = r.extrapolation()
    assert ex["n_above"] == V["extrapolation"]["n_above_60"]
    assert close(ex["mean_error_above"], V["extrapolation"]["mean_error_above_60"], 0.005)
    assert r.rater_overlap() == V["tree_clean_best_overlap"]


# ---------------------------------------------------------------- downloaded code = app
PATHS = [dict(missing="median_flag", model="tree", depth=BEST, min_leaf=1, cutoff=60, features=CLEAN),
         dict(missing="zero", model="tree", depth=15, min_leaf=1, cutoff=55, features=LEAK),
         dict(missing="drop", model="linear", cutoff=62, features=CLEAN),
         dict(missing="median", model="tree", depth=4, min_leaf=10, cutoff=60, features=CLEAN[:-3]),
         dict(missing="median_flag", model="baseline", cutoff=60, features=CLEAN)]


@pytest.mark.parametrize("d", PATHS)
def test_notebook_code_matches_engine(frames, d):
    code = S.full(d).replace(S.DATA_URL, str(C.DATA_DIR))
    ns = {}
    exec(code, ns)
    r = simulate.run(d, *frames)
    np.testing.assert_allclose(ns["p_next"], r.next_p, rtol=0, atol=1e-9)
    m = r.metrics("next", d["cutoff"])
    assert abs(ns["rmse_next"] - m["rmse"]) < 1e-9
    acc = scoring.shortlist_accuracy(frames[1][C.TARGET], r.next_p, d["cutoff"])
    assert abs(ns["shortlist_acc"] - acc) < 1e-9
    assert abs(m["shortlist_accuracy"] - acc) < 1e-9          # engine and rubric agree


def test_notebook_builds():
    import nbformat
    d = dict(PATHS[0], charts=["score_hist", "score_by_sector", "ghg_raw_scatter"], name="Test")
    nb = nbformat.reads(notebook.build(d), as_version=4)
    nbformat.validate(nb)
    assert sum(c.cell_type == "code" for c in nb.cells) == 7


# ---------------------------------------------------------------- rules
def test_depth3_rules_are_readable(frames):
    r = run(frames, depth=3, features=CLEAN)
    text = rules.rules_text(r.model)
    lines = text.splitlines()
    assert 2 <= len(lines) <= 8 and all(ln.startswith("IF ") and "THEN score" in ln for ln in lines)
    assert "was left blank" in text                      # the tree finds Rater A's disclosure gate
    assert sum(x["companies"] for x in rules.rules(r.model)) == len(r.train)


def test_tree_figure_draws_the_fitted_tree(frames):
    r = run(frames, depth=BEST, features=CLEAN)
    root = rules.rules(r.model, max_depth=1)[0]["conditions"][0].split(" <= ")[0]
    sizes = []
    for levels in (1, 3, 4):
        text = [t.get_text() for t in rules.tree_figure(r.model, levels).axes[0].texts]
        assert text[0].startswith(root) and f"samples = {len(r.train)}" in text[0]
        boxes = sum("samples =" in t for t in text)
        assert boxes <= 2 ** (levels + 1) - 1               # boxes stop at the cap; "(...)" below
        sizes.append(boxes)
    assert sizes == sorted(sizes) and sizes[0] < sizes[-1]


def test_split_points_are_where_the_prediction_steps(frames):
    r = run(frames, depth=BEST, features=CLEAN)
    root = r.model.named_steps["model"].tree_
    names = list(r.model.named_steps["prep"].get_feature_names_out())
    col = names[root.feature[0]]
    pts = rules.split_points(r.model, col)
    assert root.threshold[0] in pts and pts == sorted(pts)
    assert rules.split_points(r.model, "not_a_column") == []


def test_path_reproduces_every_prediction(frames):
    r = run(frames, depth=BEST, features=CLEAN)
    X = r.nxt[r.features]
    for i in range(len(X)):
        p = rules.path(r.model, X.iloc[[i]])
        assert abs(p["score"] - r.next_p[i]) < 1e-9
        assert len(p["steps"]) <= BEST


# ---------------------------------------------------------------- rubric
def _tree_scores(frames, **dec):
    best = simulate.depth_curve({k: v for k, v in dec.items() if k in ("missing", "features", "min_leaf")},
                                this=frames[0], nxt=frames[1])["val_rmse"].min()
    return run(frames, **dec).metrics("valid")["rmse"], best


def test_careful_path_scores_12(frames):
    d = dict(charts=["score_hist", "score_by_sector", "missing_vs_score"], missing="median_flag",
             features=CLEAN, model="tree", depth=BEST, min_leaf=1, cutoff=62, slide="shortlist_errors")
    v, best = _tree_scores(frames, **{k: d[k] for k in ("missing", "features", "model", "depth", "min_leaf")})
    parts, total = scoring.total(d, v, best)
    assert total == 12, parts


def test_careless_path_scores_at_most_3(frames):
    d = dict(charts=["ghg_raw_scatter", "companies_by_band", "women_hist"], missing="zero",
             features=LEAK, model="tree", depth=15, min_leaf=1, cutoff=50, slide="rmse_by_depth")
    v, best = _tree_scores(frames, **{k: d[k] for k in ("missing", "features", "model", "depth", "min_leaf")})
    parts, total = scoring.total(d, v, best)
    assert total <= 3, parts


def test_sample_notebook_matches_engine(frames):
    """notebooks/companion_colab.ipynb was executed end to end; its printed results equal the engine's."""
    import nbformat
    nb = nbformat.read(ROOT / "notebooks/companion_colab.ipynb", as_version=4)
    last = [o["text"] for c in nb.cells if c.cell_type == "code" for o in c.get("outputs", [])
            if o.get("name") == "stdout"][-1]
    d = dict(PATHS[0], cutoff=62)
    r = simulate.run(d, *frames)
    acc = scoring.shortlist_accuracy(frames[1][C.TARGET], r.next_p, 62)
    assert f"next-year RMSE: {round(r.metrics('next', 62)['rmse'], 2)}" in last
    assert f"shortlist accuracy: {round(acc, 3)}" in last


def test_data_dictionary_covers_every_feature():
    from content import data_dictionary as DD
    feats = data.all_features()
    assert set(feats) <= set(DD.ENTRIES)
    for meaning, unit, keys in DD.ENTRIES.values():
        assert meaning and unit and keys and all(k in DD.SOURCES for k in keys)
    assert DD.table(feats).count("\n") == len(feats) + 1
