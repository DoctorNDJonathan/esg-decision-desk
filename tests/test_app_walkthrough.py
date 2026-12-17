"""Headless click-through of every screen (streamlit.testing)."""
import json

from streamlit.testing.v1 import AppTest

import config as C
from engine import data

ALL = data.all_features()
CLEAN = data.clean_features()
BEST = json.loads((C.ROOT / "docs/verified_numbers.json").read_text())["best_depth"]


def walk(charts, missing, features, depth, cutoff, slide, leaf=1, engineered=()):
    at = AppTest.from_file(str(C.ROOT / "app.py"), default_timeout=300).run()
    at.button(key="login_solo").click().run()
    at.button(key="next_0").click().run()
    at.multiselect(key="r1_pick").set_value(charts).run()
    at.button(key="lock_r1").click().run(); at.button(key="next_1").click().run()
    at.radio(key="r2_choice").set_value(missing).run()
    if engineered:
        at.multiselect(key="r2_eng").set_value(list(engineered)).run()
    at.button(key="lock_r2").click().run(); at.button(key="next_2").click().run()
    at.multiselect(key="r3_feats").set_value(features).run()
    at.button(key="lock_r3").click().run(); at.button(key="next_3").click().run()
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


def check_whatif_moves(at):
    """Two scores; the what-if one changes when a KPI the tree uses crosses a split."""
    asis, whatif = metric(at, "Predicted score (as-is)"), metric(at, "Predicted score (what-if)")
    assert asis == whatif                                    # nothing moved yet
    cid = at.selectbox(key="wi_company").value
    moved = False
    for sl in [x for x in at.slider if x.key.startswith(f"wi_{cid}_") and "not used" not in x.label]:
        for v in (sl.min, sl.max):
            sl.set_value(v).run()
            if metric(at, "Predicted score (what-if)") != whatif:
                moved = True
                break
        if moved:
            break
    assert moved, "moving a KPI the tree uses should change the what-if score"
    assert metric(at, "Predicted score (as-is)") == asis


def test_careful_analyst_path():
    at = walk(["score_hist", "score_by_sector", "missing_vs_score"], "median_flag", CLEAN, BEST, 62,
              "shortlist_errors")
    assert metric(at, "Decision quality") == "12 / 12"
    at.button(key="to_whatif").click().run()
    assert not at.exception, at.exception
    check_whatif_moves(at)


def test_careless_path():
    at = walk(["ghg_raw_scatter", "companies_by_band", "women_hist"], "zero", ALL, 15, 50,
              "rmse_by_depth")
    total = int(metric(at, "Decision quality").split(" / ")[0])
    assert total <= 3
    assert any("Leakage" in e.value for e in at.error)
    at.button(key="to_whatif").click().run()                 # leak-driven tree: its main KPI gets a slider too
    check_whatif_moves(at)


def test_engineered_path_and_wrong_decisions():
    at = walk(["score_hist", "score_by_sector", "ghg_within_sector"], "median_flag", CLEAN, 5, 60,
              "rater_overlap", engineered=["blank_count", "sector_relative"])
    assert metric(at, "Decision quality") == "12 / 12"
    assert not at.exception, at.exception


def test_back_button_keeps_locked_decisions():
    at = walk(["score_hist", "score_by_sector", "missing_vs_score"], "median_flag", CLEAN, BEST, 62,
              "shortlist_errors")
    for r in (6, 5, 4, 3):
        at.button(key=f"back_{r}").click().run()
        assert not at.exception, at.exception
    assert at.radio(key="r2_choice").value == "median_flag" and at.radio(key="r2_choice").disabled
    assert any("You locked this round" in i.value for i in at.info)
    at.button(key="back_2").click().run()
    assert at.multiselect(key="r1_pick").value == ["score_hist", "score_by_sector", "missing_vs_score"]
    for r in (1, 2, 3):
        at.button(key=f"next_{r}").click().run()
    assert at.slider(key="r4_depth").value == BEST
    assert not at.exception, at.exception


def test_three_attempts_with_versions():
    at = walk(["score_hist", "score_by_sector", "missing_vs_score"], "median_flag", CLEAN, 15, 62,
              "shortlist_errors")
    first = int(metric(at, "Decision quality").split(" / ")[0])
    at.selectbox(key="reopen_from").set_value(4).run()
    at.button(key="new_attempt").click().run()
    assert at.session_state["round"] == 4 and at.session_state["attempt"] == 2
    at.slider(key="r4_depth").set_value(BEST).run()
    at.button(key="lock_r4").click().run(); at.button(key="next_4").click().run()
    at.button(key="lock_r5").click().run(); at.button(key="next_5").click().run()
    at.button(key="lock_r6").click().run()
    assert not at.exception, at.exception
    vs = at.session_state["versions"]
    assert [v["Attempt"] for v in vs] == [1, 2] and vs[1]["Depth"] == BEST and vs[0]["Depth"] == 15
    assert vs[1]["Decision quality"] == 12 >= first
    assert any("Depth 15 → " in m.value for m in at.markdown)
    at.button(key="new_attempt").click().run()                # attempt 3 is the last
    for r in range(at.session_state["round"], 6):
        at.button(key=f"lock_r{r}").click().run(); at.button(key=f"next_{r}").click().run()
    at.button(key="lock_r6").click().run()
    assert len(at.session_state["versions"]) == 3
    assert not [b for b in at.button if b.key == "new_attempt"]
    assert any("all three attempts" in i.value for i in at.info)


def test_shock_colours_page_and_shows_unshocked_scores():
    at = walk(["score_by_sector", "ghg_within_sector", "missing_vs_score"], "median_flag", CLEAN, BEST, 60,
              "shortlist_errors")
    at.button(key="solo_apply").click().run()
    assert not at.exception, at.exception
    html = " ".join(m.value for m in at.markdown)
    assert "shock-banner" in html and "#FCEBDD" in html
    assert "without shock</sub>" in html
    at.button(key="to_whatif").click().run()
    assert not at.exception, at.exception
    assert "without shock</sub>" in " ".join(m.value for m in at.markdown)
