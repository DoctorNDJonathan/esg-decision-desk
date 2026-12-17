"""Shared UI helpers: cached data and runs, round header, lock / next buttons, debrief box."""
import streamlit as st

import config as C
from engine import data, shocks as SH, simulate

COL = dict(accent="#B5562F", teal="#25707B", moss="#3F6F4B", ochre="#E0A231",
           danger="#B23A22", ink="#221B15", muted="#857259", grid="#E3D6C1", card="#FFFDF9")
ROUND_NAMES = ["Brief", "Understand", "Prepare", "Features", "Model", "Evaluate", "Deploy", "What-if"]
FIT_KEYS = ("missing", "engineered", "features", "depth", "min_leaf")
MAX_ATTEMPTS = 3
# widget key -> decision it shows once the round is locked (restored when a student moves between rounds)
WIDGETS = {"r0_name": "name", "r1_pick": "charts", "r2_choice": "missing", "r2_eng": "engineered",
           "r3_feats": "features", "r4_depth": "depth", "r4_leaf": "min_leaf", "r5_cut": "cutoff", "r6_pick": "slide"}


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
    return _curve(_key({k: v for k, v in dec.items() if k in ("missing", "engineered", "features", "min_leaf")}))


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


def scroll_image(png, alt, focus=0.5):
    """A picture wider than the screen, in a box that scrolls sideways (swipe on a phone).
    Opens scrolled to `focus` (share of the width), e.g. where a tree's root sits. Shown in a small iframe so the
    scroll position can be set; returns nothing."""
    import base64
    import struct

    import streamlit.components.v1 as components
    w, h = struct.unpack(">II", png[16:24])                  # PNG header: width, height in pixels
    b64 = base64.b64encode(png).decode()
    components.html(
        f'<div id="box" style="overflow-x:auto;border:1px solid {COL["grid"]};border-radius:8px;background:#fff">'
        f'<img src="data:image/png;base64,{b64}" alt="{alt}" width="{w}" height="{h}" '
        'style="max-width:none;display:block"></div>'
        '<p style="font:13px sans-serif;color:#857259;margin:4px 0 0">Scroll or swipe sideways to see every '
        'branch. The picture opens at the first question (the root).</p>'
        '<script>const b=document.getElementById("box");'
        f'b.scrollLeft=Math.max(0,{focus:.4f}*b.scrollWidth-b.clientWidth/2);</script>', height=h + 60)


SHOCK_BG = "#FCEBDD"   # warm amber wash: the page looks different while a shock is in force

SHOCK_STYLE = f"""<style>
.stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {{ background: {SHOCK_BG} !important; }}
[data-testid="stSidebar"] {{ background: #F6DCC6 !important; }}
.shock-banner {{ background:{COL['accent']}; color:#fff; border-radius:8px; padding:8px 14px; margin-bottom:8px;
                 font-weight:600; }}
</style>"""

METRIC_CSS = """<style>
.sm { margin-bottom: 0.6rem; }
.sm .l { font-size: 0.875rem; color: rgba(34,27,21,0.75); }
.sm .v { font-size: 2.1rem; font-weight: 600; line-height: 1.2; color: #221B15; }
.sm .v sub { font-size: 0.95rem; font-weight: 500; color: #857259; margin-left: 6px; vertical-align: sub; }
.sm .d { font-size: 0.85rem; }
@media (max-width: 640px) { .sm .v { font-size: 1.7rem; } }
</style>"""


def shock_banner():
    """Called once per page when shocks are active: colours the page and says why."""
    sh = active_shocks()
    if not sh:
        return
    st.markdown(SHOCK_STYLE + METRIC_CSS, unsafe_allow_html=True)
    titles = "; ".join(SH.describe(x)[0] for x in sh)
    st.markdown(f'<div class="shock-banner">⚡ Shock in force ({len(sh)}): {titles}. Small grey numbers '
                f'<sub>like this</sub> show the score without the shock.</div>', unsafe_allow_html=True)


def metric(where, label, value, base=None, delta=None, help=None, delta_color="normal"):
    """st.metric, plus the value without shocks as a subscript when a shock is in force.
    `base` is the same number formatted the same way, computed without shocks."""
    if base is None or not active_shocks():
        where.metric(label, value, delta, help=help, delta_color=delta_color)
        return
    import html
    d = f'<div class="d">{html.escape(str(delta))}</div>' if delta else ""
    tip = f' title="{html.escape(help)}"' if help else ""
    where.markdown(f'<div class="sm"{tip}><div class="l">{html.escape(label)}</div>'
                   f'<div class="v">{html.escape(str(value))}<sub>{html.escape(str(base))} without shock</sub></div>'
                   f'{d}</div>', unsafe_allow_html=True)


def header(i, title, situation):
    back_button()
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


def debrief(md, part=""):
    st.subheader("Debrief")
    with st.container(border=True, key=f"debrief_{st.session_state.round}{part}"):
        st.markdown(md)


def go(r):
    """Move to round r. Widgets show the locked decisions again (Streamlit forgets a widget's value
    once it leaves the screen)."""
    s = st.session_state
    for key, dec in WIDGETS.items():
        if dec in s.decisions and s.decisions[dec] is not None:
            v = s.decisions[dec]
            s[key] = list(v) if isinstance(v, (list, tuple)) else v
    s.round = r
    s.max_round = max(s.get("max_round", 0), r)


def next_button(label="Next round"):
    st.button(label, type="primary", key=f"next_{st.session_state.round}", on_click=go,
              args=(st.session_state.round + 1,))


def back_button():
    """Go back one stage to look again. Locked rounds stay locked: change them with a new attempt."""
    r = st.session_state.round
    if r == 0:
        return
    label = "Back to the brief" if r == 1 else f"Back to {ROUND_NAMES[r - 1]}"
    st.button(label, icon=":material/arrow_back:", key=f"back_{r}", type="tertiary", on_click=go, args=(r - 1,))


def locked_note(r):
    """Shown when a student returns to a round they have already locked."""
    s = st.session_state
    if is_locked(r) and s.get("max_round", 0) > s.round:
        left = MAX_ATTEMPTS - s.get("attempt", 1)
        st.info("You locked this round. You can look but not change it now. "
                + (f"To change it, finish Round 6 and start a new attempt ({left} left)." if left > 0
                   else "You have used all your attempts."), icon=":material/lock:")


def points(p):
    st.metric("Decision quality this round", f"{p} / 2")
