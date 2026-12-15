import pandas as pd
import streamlit as st

from content import code_snippets as S, debriefs as D
from engine import rules, scoring
from rounds import charts, common as U


def render(s):
    U.header(4, "Tune your decision tree",
             "The investment committee wants a model it can **read aloud**, so the fund uses a **decision tree "
             "regressor**. Choose how many levels of questions it may ask and how few companies a leaf may rest on.")
    U.locked_note("r4")
    locked = U.is_locked("r4")
    s.setdefault("r4_depth", 3)
    s.setdefault("r4_leaf", 1)
    c1, c2 = st.columns(2)
    depth = c1.slider("Maximum depth (levels of questions)", 1, 15, key="r4_depth", disabled=locked,
                      help="How many yes/no questions the tree may ask, one after another, before it gives a "
                           "score. Each extra level splits the companies into smaller groups. A shallow tree is "
                           "easy to read aloud but may miss patterns; a very deep tree memorises this year's "
                           "companies and does worse on new ones (overfitting).")
    leaf = c2.slider("Minimum companies per leaf", 1, 30, key="r4_leaf", disabled=locked,
                     help="A leaf is a final answer box: every company that ends there gets the same predicted "
                          "score, the average of the training companies in it. This sets the smallest number of "
                          "companies a leaf must hold. 1 lets the tree memorise single companies (overfits); "
                          "higher values give steadier, more defensible averages but can blur real differences.")
    if not U.lock_button("r4", {"depth": depth, "min_leaf": leaf}):
        return
    d = s.decisions
    mine = U.run(d)
    curve = U.depth_curve(d)
    best_d = int(curve.loc[curve["val_rmse"].idxmin(), "depth"])
    best = U.run({**d, "depth": best_d})
    rows = []
    for name, r in [(f"Your tree (depth {d['depth']}, min leaf {d['min_leaf']})", mine),
                    (f"Same settings at the best depth ({best_d})", best)]:
        t, v = r.metrics("train"), r.metrics("valid")
        rows.append({"Tree": name, "Train RMSE": round(t["rmse"], 2), "Train R²": round(t["r2"], 3),
                     "Validation RMSE": round(v["rmse"], 2), "Validation R²": round(v["r2"], 3)})
    st.dataframe(pd.DataFrame(rows).set_index("Tree"), width="stretch")
    st.caption("RMSE is in score points (lower is better). R² is the share of the score's spread explained "
               "(1 = perfect).")
    c1, c2 = st.columns(2)
    c1.plotly_chart(charts.depth_curve(curve, d["depth"]), width="stretch")
    c2.plotly_chart(charts.overfit_bars(curve), width="stretch")
    st.subheader("Your tree as a picture")
    top = min(4, mine.model.named_steps["model"].get_depth())
    show = st.slider("Levels of questions to draw", 1, top, min(3, top), key="r4_tree_levels",
                     help="Deeper levels get too small to read on screen, so the picture stops at 4. "
                          "Grey '(...)' boxes mean the tree keeps asking questions below. Use the "
                          "full-screen button on the picture to zoom.") if top > 1 else 1
    fig = rules.tree_figure(mine.model, show)
    st.pyplot(fig, width="stretch")
    st.caption("Read from the top. Each box asks one question: go **left if true**, right if false. "
               "**samples** = training companies that reach the box; **value** = their average Rater A "
               "score, which is the prediction if the tree stopped there (darker = higher). "
               "For *_left_blank* and *Sector_...* questions, <= 0.5 means 'no'.")
    st.subheader("Your tree as rules (first three levels)")
    st.code(rules.rules_text(mine.model, max_depth=3), language="text", wrap_lines=True)
    sizes = rules.leaf_sizes(mine.model)
    small = int((sizes < 5).sum())
    st.plotly_chart(charts.leaf_hist(sizes.to_frame()), width="stretch")
    U.show_code(S.r4(d["depth"], d["min_leaf"]))
    p = scoring.r4_model(mine.metrics("valid")["rmse"], curve["val_rmse"].min())
    U.points(p)
    best = int(curve.loc[curve["val_rmse"].idxmin(), "depth"])
    d15 = curve.iloc[-1]
    U.debrief(D.R4.format(d15_train=d15["train_r2"], d15_val=d15["val_r2"], best=best, small_leaves=small,
                          tree_rmse=curve["val_rmse"].min()))
    U.next_button()
