"""Class leaderboard: ranked on decision quality (process), then next-year shortlist accuracy (outcome)."""
import pandas as pd
import streamlit as st

from rounds import classroom as CR


def table(code):
    """Finished students ranked; students still working listed after them with their round."""
    cl = CR.get(code)
    rows = [{"Student": n, "Decision quality": v.get("quality"), "Shortlist accuracy": v.get("accuracy"),
             "Attempts": v.get("attempts"), "Round": v.get("round", 0)} for n, v in (cl["students"].items() if cl else [])]
    f = pd.DataFrame(rows, columns=["Student", "Decision quality", "Shortlist accuracy", "Attempts", "Round"])
    done = f.dropna(subset=["Decision quality"]).sort_values(["Decision quality", "Shortlist accuracy"],
                                                            ascending=False)
    key = done["Decision quality"] * 10 + done["Shortlist accuracy"].fillna(0)   # accuracy <= 1 only breaks ties
    done.insert(0, "Rank", key.rank(method="min", ascending=False).astype(int))
    working = f[f["Decision quality"].isna()].sort_values("Round", ascending=False)
    return done.reset_index(drop=True), working.reset_index(drop=True)


def rank_of(code, name):
    done, _ = table(code)
    hit = done[done["Student"] == name]
    return (int(hit["Rank"].iloc[0]), len(done)) if len(hit) else (None, len(done))


def show(code, me=None):
    done, working = table(code)
    if done.empty:
        st.info("No one has finished Round 6 yet. The board fills in as students lock their scorecards.")
    else:
        styled = done.style.apply(
            lambda r: ["font-weight: 700; background-color: #EBF4F5" if r["Student"] == me else ""] * len(r), axis=1)
        st.dataframe(styled, hide_index=True, width="stretch",
                     column_config={"Shortlist accuracy": st.column_config.NumberColumn(format="percent"),
                                    "Decision quality": st.column_config.NumberColumn(format="%d / 12"),
                                    "Round": None})
    if len(working):
        st.caption("Still working: " + ", ".join(f"{n} (round {r})" for n, r in
                                                 zip(working["Student"], working["Round"])))
    st.caption("Each student's best attempt (of up to 3) counts. Ranked on decision quality first, because a sound process is what you control. "
               "Shortlist accuracy breaks ties; it also depends on luck and on any shocks.")


@st.fragment(run_every=15)
def _live(code, me):
    show(code, me)


def render(s):
    st.caption("CLASS LEADERBOARD")
    st.header("How the class is doing")
    _live(s.class_code, s.student)
    if st.button("Back to my round", type="primary", key="board_back"):
        s.show_board = False
        st.rerun()
