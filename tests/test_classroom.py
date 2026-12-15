"""Shocks (engine) and the classroom flow: instructor opens a class, announces a shock, a student sees it."""
import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

import config as C
from engine import data, raters, scoring, shocks as SH, simulate

THIS, NXT = data.load()
REF = {"missing": "median_flag", "depth": 6, "features": data.clean_features()}


def test_no_shocks_changes_nothing():
    out, mandate = SH.apply([], NXT)
    assert mandate == C.CUTOFF
    assert out.equals(NXT.reset_index(drop=True))
    a = simulate.run(REF, THIS, NXT)
    b = simulate.run({**REF, "mandate": mandate}, THIS, out)
    assert a.metrics("next") == b.metrics("next")


def test_mandate_moves_truth_next_year_only():
    out, mandate = SH.apply([{"kind": "mandate", "cutoff": 70}], NXT)
    assert mandate == 70
    r = simulate.run({**REF, "mandate": mandate}, THIS, out)
    base = simulate.run(REF, THIS, NXT)
    assert r.metrics("valid") == base.metrics("valid")
    assert r.frame("next")["In_by_rater_a"].sum() == int((NXT[C.TARGET] >= 70).sum())
    assert scoring.r5_cutoff(72, 70) == 2 and scoring.r5_cutoff(62, 70) == 0


def test_ban_blanks_column():
    out, _ = SH.apply([{"kind": "ban", "column": "LTIFR"}], NXT)
    assert out["LTIFR"].isna().all()
    assert THIS["LTIFR"].notna().any()


def test_restate_scales_sector_emissions_only():
    out, _ = SH.apply([{"kind": "restate", "sector": "Cement", "pct": 50}], NXT)
    rows = NXT["Sector"].to_numpy() == "Cement"
    assert np.allclose(out.loc[rows, "GHG_Intensity"], NXT.loc[rows, "GHG_Intensity"].to_numpy() * 1.5)
    assert np.allclose(out.loc[~rows, "GHG_Intensity"], NXT.loc[~rows, "GHG_Intensity"].to_numpy())
    assert out[C.TARGET].equals(NXT[C.TARGET].reset_index(drop=True))


def test_controversy_and_disclosure_follow_rater_a_caps():
    out, _ = SH.apply([{"kind": "controversy", "sector": "Pharma", "pct": 100}], NXT)
    ph = out["Sector"] == "Pharma"
    assert (out.loc[ph, C.TARGET] <= raters.CONTROVERSY_CAP[1]).all()
    out, _ = SH.apply([{"kind": "disclosure_gap", "pct": 50}], NXT)
    hit = out["LTIFR"].isna() & NXT["LTIFR"].reset_index(drop=True).notna()
    assert hit.sum() > 0 and (out.loc[hit, C.TARGET] <= raters.DISCLOSURE_CAP).all()
    assert (NXT.reset_index(drop=True).loc[hit, C.TARGET] < C.CUTOFF).all()   # only weaker filers


def test_shocks_are_deterministic_and_validated():
    s = [{"kind": "controversy", "sector": "Auto", "pct": 40}]
    assert SH.apply(s, NXT)[0].equals(SH.apply(s, NXT)[0])
    for bad in ({"kind": "nope"}, {"kind": "ban", "column": "Nope"}, {"kind": "mandate", "cutoff": 10}):
        with pytest.raises(ValueError):
            SH.validate(bad)


def _app():
    return AppTest.from_file(str(C.ROOT / "app.py"), default_timeout=300).run()


def test_instructor_shock_reaches_student():
    inst = _app()
    inst.text_input(key="login_pw").input(C.INSTRUCTOR_CODE)
    inst.button[[b.label for b in inst.button].index("Open the instructor desk")].click().run()
    inst.text_input(key="new_title").input("Test class")
    inst.button[[b.label for b in inst.button].index("Open a new class")].click().run()
    code = inst.session_state["class_code"]
    assert code and len(code) == 6

    stu = _app()
    stu.text_input(key="login_code").input("ZZZZZZ")
    stu.text_input(key="login_name").input("Asha")
    stu.button[[b.label for b in stu.button].index("Join class")].click().run()
    assert any("No class" in e.value for e in stu.error)
    stu.text_input(key="login_code").input(code.lower())
    stu.button[[b.label for b in stu.button].index("Join class")].click().run()
    assert stu.session_state["role"] == "student"

    inst.selectbox(key="sh_kind").set_value("mandate").run()
    inst.button(key="sh_add").click().run()
    assert not inst.exception, inst.exception
    assert any(m.label == "Next-year shortlist accuracy" for m in inst.metric)

    stu.run()
    assert not stu.exception, stu.exception
    assert any("Fund mandate tightened" in m.value for m in stu.markdown)
    inst.run()
    assert "Asha" in inst.dataframe[0].value["Student"].tolist()


def test_wrong_passcode_refused():
    at = _app()
    at.text_input(key="login_pw").input("wrong")
    at.button[[b.label for b in at.button].index("Open the instructor desk")].click().run()
    assert any("not right" in e.value for e in at.error)
    assert at.session_state["role"] is None


def test_student_full_path_with_shocks():
    from tests.test_app_walkthrough import BEST, CLEAN, metric
    inst = _app()
    inst.text_input(key="login_pw").input(C.INSTRUCTOR_CODE)
    inst.button[[b.label for b in inst.button].index("Open the instructor desk")].click().run()
    inst.button[[b.label for b in inst.button].index("Open a new class")].click().run()
    code = inst.session_state["class_code"]
    for kind in ("mandate", "disclosure_gap"):
        inst.selectbox(key="sh_kind").set_value(kind).run()
        inst.button(key="sh_add").click().run()

    at = _app()
    at.text_input(key="login_code").input(code)
    at.text_input(key="login_name").input("Ravi")
    at.button[[b.label for b in at.button].index("Join class")].click().run()
    at.button(key="next_0").click().run()
    at.multiselect(key="r1_pick").set_value(["score_hist", "score_by_sector", "missing_vs_score"]).run()
    at.button(key="lock_r1").click().run(); at.button(key="next_1").click().run()
    at.radio(key="r2_choice").set_value("median_flag").run()
    at.button(key="lock_r2").click().run(); at.button(key="next_2").click().run()
    at.multiselect(key="r3_feats").set_value(CLEAN).run()
    at.button(key="lock_r3").click().run(); at.button(key="next_3").click().run()
    at.slider(key="r4_depth").set_value(BEST).run()
    at.button(key="lock_r4").click().run(); at.button(key="next_4").click().run()
    assert any("mandate moved" in w.value for w in at.warning)
    at.slider(key="r5_cut").set_value(67).run()
    at.button(key="lock_r5").click().run(); at.button(key="next_5").click().run()
    at.radio(key="r6_pick").set_value("shortlist_errors").run()
    at.button(key="lock_r6").click().run()
    assert not at.exception, at.exception
    assert metric(at, "Decision quality") == "12 / 12"          # 67 is within 5 of the new mandate 65
    assert any("Without them, your shortlist accuracy" in m.value for m in at.markdown)
    inst.run()
    row = inst.dataframe[0].value.set_index("Student").loc["Ravi"]
    assert row["Round"] == 6 and 0 < row["Shortlist accuracy"] <= 1


def test_answer_key_uses_verified_numbers():
    import json
    from content import answer_key
    v = json.loads((C.ROOT / "docs/verified_numbers.json").read_text())
    md = answer_key.markdown()
    assert f"Best depth {v['best_depth']}" in md
    assert f"{v['tree_leak_best']['next_year']['r2']:.2f}" in md
    assert f"{v['missing_options']['median_flag']['rmse']:.2f}" in md


def test_instructor_views_and_practise_shock():
    from tests.test_app_walkthrough import BEST, CLEAN, walk
    inst = _app()
    inst.text_input(key="login_pw").input(C.INSTRUCTOR_CODE)
    inst.button[[b.label for b in inst.button].index("Open the instructor desk")].click().run()
    inst.button[[b.label for b in inst.button].index("Open a new class")].click().run()
    assert [t.label for t in inst.tabs] == ["Class", "Shocks", "Results", "Answer key"]
    assert any("Careful path" in m.value for m in inst.markdown)
    assert not inst.exception

    at = walk(["score_hist", "score_by_sector", "missing_vs_score"], "median_flag", CLEAN, BEST, 62,
              "shortlist_errors")
    assert not any("Without them" in m.value for m in at.markdown)
    at.selectbox(key="solo_kind").set_value("controversy").run()
    at.button(key="solo_apply").click().run()
    assert not at.exception, at.exception
    assert any("Without them, your shortlist accuracy" in m.value for m in at.markdown)
    at.selectbox(key="reopen_from").set_value(1).run()
    at.button(key="new_attempt").click().run()                # a new attempt replaces "start again"
    assert at.session_state["role"] == "solo" and at.session_state["round"] == 1
    assert at.session_state["attempt"] == 2 and not at.session_state["locked"]


def test_leaderboard_ranks_on_decision_quality_then_accuracy():
    from rounds import classroom as CR, leaderboard
    code = CR.create_class("Board test")
    for name, q, acc in [("A", 10, 0.95), ("B", 12, 0.80), ("C", 12, 0.90), ("D", None, None)]:
        CR.join(code, name)
        if q is not None:
            CR.report(code, name, round=6, quality=q, accuracy=acc)
        else:
            CR.report(code, name, round=3)
    done, working = leaderboard.table(code)
    assert done["Student"].tolist() == ["C", "B", "A"]
    assert done["Rank"].tolist() == [1, 2, 3]
    assert working["Student"].tolist() == ["D"]
    assert leaderboard.rank_of(code, "B") == (2, 3) and leaderboard.rank_of(code, "D") == (None, 3)


def test_student_opens_leaderboard():
    from rounds import classroom as CR
    code = CR.create_class("Board view")
    CR.join(code, "Z"); CR.report(code, "Z", round=6, quality=11, accuracy=0.86)
    at = _app()
    at.text_input(key="login_code").input(code)
    at.text_input(key="login_name").input("Y")
    at.button[[b.label for b in at.button].index("Join class")].click().run()
    at.button(key="open_board").click().run()
    assert not at.exception, at.exception
    assert any(h.value == "How the class is doing" for h in at.header)
    at.button(key="board_back").click().run()
    assert not any(h.value == "How the class is doing" for h in at.header)
