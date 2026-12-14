"""Headless click-through of every screen (streamlit.testing)."""
import json

from streamlit.testing.v1 import AppTest

import config as C
from engine import data

ALL = data.all_features()
CLEAN = data.clean_features()
BEST = json.loads((C.ROOT / "docs/verified_numbers.json").read_text())["best_depth"]


def walk(charts, missing, features, model, depth, cutoff, slide, leaf=1):
    at = AppTest.from_file(str(C.ROOT / "app.py"), default_timeout=300).run()
    at.button(key="login_solo").click().run()
    at.button(key="next_0").click().run()
    at.multiselect(key="r1_pick").set_value(charts).run()
    at.button(key="lock_r1").click().run(); at.button(key="next_1").click().run()
    at.radio(key="r2_choice").set_value(missing).run()
    at.button(key="lock_r2").click().run(); at.button(key="next_2").click().run()
    at.multiselect(key="r3_feats").set_value(features).run()
    at.button(key="lock_r3").click().run(); at.button(key="next_3").click().run()
    at.radio(key="r4_kind").set_value(model).run()
    if model == "tree":
        at.slider(key="r4_depth").set_value(depth).run()
        at.slider(key="r4_leaf").set_value(leaf).run()
    at.button(key="lock_r4").click().run(); at.button(key="next_4").click().run()
    at.slider(key="r5_cut").set_value(cutoff).run()
    at.button(key="lock_r5").click().run(); at.button(key="next_5").click().run()
    at.radio(key="r6_pick").set_value(slide).run()
    at.button(key="lock_r6").click().run()
    assert not at.exception, at.exception
    return at


def metric(at, label):
    return next(m.value for m in at.metric if m.label == label)


def test_careful_analyst_path():
    at = walk(["score_hist", "score_by_sector", "missing_vs_score"], "median_flag", CLEAN, "tree", BEST, 62,
              "shortlist_errors")
    assert metric(at, "Decision quality") == "12 / 12"
    at.button(key="to_whatif").click().run()
    assert not at.exception, at.exception
    assert any(m.label == "Predicted score" for m in at.metric)


def test_careless_path():
    at = walk(["ghg_raw_scatter", "companies_by_band", "women_hist"], "zero", ALL, "tree", 15, 50,
              "rmse_by_depth")
    total = int(metric(at, "Decision quality").split(" / ")[0])
    assert total <= 3
    assert any("Leakage" in e.value for e in at.error)


def test_linear_path_runs():
    at = walk(["score_hist", "score_by_sector", "ghg_within_sector"], "median_flag", CLEAN, "linear", 6, 60,
              "rater_overlap")
    assert metric(at, "Decision quality") == "12 / 12"
