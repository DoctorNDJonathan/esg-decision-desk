"""Shared UI helpers: cached data and runs, round header, lock / next buttons, debrief box."""
import streamlit as st

import config as C
from engine import data, shocks as SH, simulate

COL = dict(accent="#B5562F", teal="#25707B", moss="#3F6F4B", ochre="#E0A231",
           danger="#B23A22", ink="#221B15", muted="#857259", grid="#E3D6C1", card="#FFFDF9")
ROUND_NAMES = ["Brief", "Understand", "Prepare", "Features", "Model", "Evaluate", "Deploy", "What-if"]
FIT_KEYS = ("missing", "features", "model", "depth", "min_leaf")


@st.cache_data
def load():
    return data.load()


def clean_features():
    return data.clean_features()


def all_features():
    return data.all_features()


def _key(dec):
    return tuple(sorted((k, tuple(v) if isinstance(v, list) else v) for k, v in dec.items() if k in FIT_KEYS))


@st.cache_data(max_entries=64)
def _shocked(skey):
    this, nxt = load()
    nxt, mandate = SH.apply(SH.unkey(skey), nxt)
    return this, nxt, mandate


@st.cache_resource(max_entries=256, show_spinner="Growing the tree…")
def _run(key, cutoff, skey=()):
    d = {k: (list(v) if isinstance(v, tuple) else v) for k, v in key}
    this, nxt, mandate = _shocked(skey)
    return simulate.run({**d, "cutoff": cutoff, "mandate": mandate}, this, nxt)


def active_shocks():
    """Shocks the instructor has announced to this student's class (empty when practising alone)."""
    return st.session_state.get("shocks", [])


def mandate():
    return _shocked(SH.key(active_shocks()))[2]


def run(dec, shocked=True):
    """Run the engine on the decisions so far; cached across all students.
    Shocks change next year's filers only, so train and validation numbers are unaffected."""
    return _run(_key(dec), dec.get("cutoff", C.CUTOFF), SH.key(active_shocks()) if shocked else ())


@st.cache_data(show_spinner="Trying every depth from 1 to 15…")
def _curve(key):
    d = {k: (list(v) if isinstance(v, tuple) else v) for k, v in key}
    return simulate.depth_curve(d, this=load()[0], nxt=load()[1])


def depth_curve(dec):
    return _curve(_key({k: v for k, v in dec.items() if k in ("missing", "features", "min_leaf")}))


def plotly_layout(fig, height=340, **kw):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=50, b=10), paper_bgcolor=COL["card"],
                      plot_bgcolor=COL["card"], font=dict(color=COL["ink"]), **kw)
    fig.update_xaxes(gridcolor=COL["grid"])
    fig.update_yaxes(gridcolor=COL["grid"])
    return fig


STYLE = """<style>
[class*="st-key-debrief_"] { background: #EBF4F5; border-color: #A0C9CF !important; }
[data-testid="stMetricValue"] { font-weight: 600; }
</style>"""


def header(i, title, situation):
    st.caption(f"ROUND {i} OF 6 · {ROUND_NAMES[i].upper()}" if 0 < i < 7 else
               ("BRIEFING" if i == 0 else "WHAT-IF"))
    st.header(title)
    st.markdown(situation)


def is_locked(r):
    return st.session_state.locked.get(r, False)


def lock_button(r, decisions, disabled=False, label="Lock decision"):
    """Stores the decisions and freezes the round. Returns True once locked."""
    if is_locked(r):
        return True
    if st.button(label, type="primary", disabled=disabled, key=f"lock_{r}"):
        st.session_state.decisions.update(decisions)
        st.session_state.locked[r] = True
        st.rerun()
    return False


def show_code(code):
    with st.expander("Show me the code", icon=":material/code:"):
        st.code(code, language="python")


def debrief(md):
    st.subheader("Debrief")
    with st.container(border=True, key=f"debrief_{st.session_state.round}"):
        st.markdown(md)


def next_button(label="Next round"):
    if st.button(label, type="primary", key=f"next_{st.session_state.round}"):
        st.session_state.round += 1
        st.rerun()


def points(p):
    st.metric("Decision quality this round", f"{p} / 2")
