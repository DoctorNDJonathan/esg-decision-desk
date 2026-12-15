"""Charts. Labels are neutral on purpose in Round 1: students judge usefulness themselves.
Every axis has a title with units."""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

import config as C
from rounds.common import COL, plotly_layout

SCORE = "Rater A score (0–100)"


SHORT = {"score_hist": "Spread of scores", "score_by_sector": "Score by sector",
         "ghg_within_sector": "GHG vs score, by sector", "missing_vs_score": "Score: KPI blank vs reported",
         "ghg_raw_scatter": "GHG vs score, all companies", "companies_by_band": "Companies by band",
         "complaints_hist": "Consumer complaints", "women_hist": "Women in workforce"}


def r1(key, df):
    t = SHORT[key]
    if key == "score_hist":
        fig = px.histogram(df, x=C.TARGET, nbins=30, title=t, color_discrete_sequence=[COL["teal"]],
                           labels={C.TARGET: SCORE})
        fig.add_vline(x=C.CUTOFF, line_dash="dash", line_color=COL["accent"], annotation_text="fund cut-off 60")
        fig.update_yaxes(title="Companies")
    elif key == "score_by_sector":
        order = df.groupby("Sector")[C.TARGET].median().sort_values().index
        fig = px.box(df, x=C.TARGET, y="Sector", title=t, color_discrete_sequence=[COL["teal"]],
                     category_orders={"Sector": list(order)}, labels={C.TARGET: SCORE})
        fig.add_vline(x=C.CUTOFF, line_dash="dash", line_color=COL["accent"])
    elif key == "ghg_within_sector":
        fig = px.scatter(df, x="GHG_Intensity", y=C.TARGET, color="Sector", log_x=True, title=t,
                         labels={"GHG_Intensity": "GHG intensity (tCO2e per ₹ crore, log scale)",
                                 C.TARGET: SCORE})
    elif key == "missing_vs_score":
        blank = df[C.MISSING_COLS].isna().any(axis=1).map({True: "Left a KPI blank", False: "Reported all"})
        g = df.groupby(blank)[C.TARGET].agg(["mean", "size"]).reset_index()
        g.columns = ["Disclosure", "mean", "n"]
        fig = px.bar(g, x="Disclosure", y="mean", text=g.apply(lambda r: f"{r['mean']:.1f} (n={r['n']})", axis=1),
                     title=t, color_discrete_sequence=[COL["teal"]],
                     labels={"mean": "Mean Rater A score (0–100)", "Disclosure": ""})
    elif key == "ghg_raw_scatter":
        fig = px.scatter(df, x="GHG_Intensity", y=C.TARGET, log_x=True, title=t,
                         color_discrete_sequence=[COL["teal"]],
                         labels={"GHG_Intensity": "GHG intensity (tCO2e per ₹ crore, log scale)",
                                 C.TARGET: SCORE})
    elif key == "companies_by_band":
        g = df["Market_Cap_Band"].value_counts().reindex(["Large", "Mid", "Small"]).reset_index()
        fig = px.bar(g, x="Market_Cap_Band", y="count", title=t, text_auto=True,
                     color_discrete_sequence=[COL["teal"]],
                     labels={"Market_Cap_Band": "Market-cap band", "count": "Companies"})
    elif key == "complaints_hist":
        fig = px.histogram(df, x="Consumer_Complaints", title=t, color_discrete_sequence=[COL["teal"]],
                           labels={"Consumer_Complaints": "Complaints per ₹1,000 crore revenue"})
        fig.update_yaxes(title="Companies")
    else:
        fig = px.histogram(df, x="Women_Workforce_Pct", title=t, color_discrete_sequence=[COL["teal"]],
                           labels={"Women_Workforce_Pct": "Women in workforce (%)"})
        fig.update_yaxes(title="Companies")
    return plotly_layout(fig, showlegend=key == "ghg_within_sector")


def rmse_bars(rows, title, highlight=None):
    g = pd.DataFrame(rows)
    colors = [COL["accent"] if o == highlight else COL["muted"] for o in g["Option"]]
    fig = go.Figure(go.Bar(x=g["Option"], y=g["RMSE"], text=g["RMSE"].map("{:.2f}".format),
                           textposition="outside", cliponaxis=False, marker_color=colors))
    fig.update_yaxes(title="Validation RMSE (score points, lower is better)", rangemode="tozero")
    return plotly_layout(fig, title=title)


def signal_bars(sig):
    fig = px.bar(sig.reset_index(), x="r2", y="feature", orientation="h", color_discrete_sequence=[COL["teal"]],
                 labels={"r2": "Signal on its own (R² of a 2-level tree on that one column)", "feature": ""})
    return plotly_layout(fig, height=max(420, 18 * len(sig)))


def depth_curve(curve, depth=None):
    fig = go.Figure([
        go.Scatter(x=curve["depth"], y=curve["train_rmse"], name="Training (seen)", mode="lines+markers",
                   line=dict(color=COL["muted"])),
        go.Scatter(x=curve["depth"], y=curve["val_rmse"], name="Validation (unseen)", mode="lines+markers",
                   line=dict(color=COL["teal"], width=3))])
    best = int(curve.loc[curve["val_rmse"].idxmin(), "depth"])
    fig.add_vline(x=best, line_dash="dot", line_color=COL["moss"], annotation_text=f"best validation: {best}")
    if depth:
        fig.add_vline(x=depth, line_dash="dash", line_color=COL["accent"], annotation_text=f"yours: {depth}",
                      annotation_position="bottom right")
    fig.update_xaxes(title="Tree depth (levels of questions)", dtick=1)
    fig.update_yaxes(title="RMSE (score points)", rangemode="tozero")
    return plotly_layout(fig, title="Error by tree depth", legend=dict(orientation="h", y=-0.25))


def leaf_hist(sizes):
    fig = px.histogram(sizes, x="companies_in_leaf", nbins=30, color_discrete_sequence=[COL["teal"]],
                       labels={"companies_in_leaf": "Training companies in the leaf"})
    fig.update_yaxes(title="Leaves")
    return plotly_layout(fig, title="How many companies stand behind each prediction?", height=300)


def actual_vs_pred(frame, cutoff, title):
    f = frame.copy()
    f["Outcome"] = np.select(
        [f["In_by_model"] & f["In_by_rater_a"], f["In_by_model"] & ~f["In_by_rater_a"],
         ~f["In_by_model"] & f["In_by_rater_a"]],
        ["Correctly included", "Wrongly included", "Wrongly excluded"], "Correctly excluded")
    cmap = {"Correctly included": COL["moss"], "Correctly excluded": COL["muted"],
            "Wrongly included": COL["danger"], "Wrongly excluded": COL["ochre"]}
    fig = px.scatter(f, x="Predicted", y=C.TARGET, color="Outcome", color_discrete_map=cmap, title=title,
                     hover_data=["Company_ID", "Sector"],
                     labels={"Predicted": "Predicted score (0–100)", C.TARGET: "Actual Rater A score (0–100)"})
    fig.add_vline(x=cutoff, line_dash="dash", line_color=COL["accent"], annotation_text=f"your cut-off {cutoff}")
    fig.add_hline(y=C.CUTOFF, line_dash="dot", line_color=COL["ink"], annotation_text="mandate 60")
    return plotly_layout(fig, height=400)


def sector_errors(tab):
    t = tab.reset_index().sort_values("rmse")
    fig = px.bar(t, x="rmse", y="Sector", orientation="h", text=t["rmse"].map("{:.1f}".format),
                 color_discrete_sequence=[COL["teal"]], labels={"rmse": "RMSE (score points)", "Sector": ""})
    return plotly_layout(fig, title="Error by sector (validation)", height=320)


def extrapolation(frame):
    f = frame.assign(Group=np.where(frame["Renewable_Energy_Pct"] > C.RE_CEILING,
                                    "Above this year's 60% ceiling", "Within this year's range"))
    fig = px.scatter(f, x="Renewable_Energy_Pct", y="Error", color="Group",
                     color_discrete_map={"Above this year's 60% ceiling": COL["accent"],
                                         "Within this year's range": COL["muted"]},
                     labels={"Renewable_Energy_Pct": "Renewable energy (% of energy)",
                             "Error": "Actual − predicted (score points)"},
                     title="Next year: renewables vs prediction error")
    fig.add_vline(x=C.RE_CEILING, line_dash="dash", line_color=COL["ink"])
    fig.add_hline(y=0, line_color=COL["grid"])
    return plotly_layout(fig, height=360, legend=dict(orientation="h", y=-0.25))


def overlap_bars(ov):
    labels = ["Rater A shortlist", "Rater B shortlist", "On both"]
    vals = [ov["rater_a"], ov["rater_b"], ov["a_and_b"]]
    fig = go.Figure(go.Bar(x=labels, y=vals, text=vals, textposition="outside", cliponaxis=False,
                           marker_color=[COL["teal"], COL["ochre"], COL["moss"]]))
    fig.update_yaxes(title="Next-year companies (score ≥ 60)")
    return plotly_layout(fig, title="Same companies, two raters, two funds", height=320)


def overfit_bars(curve):
    fig = go.Figure([go.Bar(x=curve["depth"], y=curve["train_r2"], name="Training R²", marker_color=COL["muted"]),
                     go.Bar(x=curve["depth"], y=curve["val_r2"], name="Validation R²", marker_color=COL["teal"])])
    fig.update_xaxes(title="Tree depth", dtick=1)
    fig.update_yaxes(title="R² (1 = perfect)")
    return plotly_layout(fig, title="R² by depth", height=320, legend=dict(orientation="h", y=-0.25))


# ---------------------------------------------------------------- Round 1: Ishikawa and EDA
PILLAR_COL = {"E": COL["moss"], "S": COL["teal"], "G": COL["accent"]}
PILLAR_NAME = {"E": "Environment", "S": "Social", "G": "Governance"}


def fishbone(bones, weights_note=""):
    """Ishikawa (cause-and-effect) diagram: causes grouped on bones, the effect at the head.
    Matplotlib Figure (not pyplot), so it is safe in Streamlit."""
    from matplotlib.figure import Figure
    fig = Figure(figsize=(15, 8.2), layout="constrained")
    ax = fig.subplots()
    ax.set_xlim(-0.3, 15.2)
    ax.set_ylim(-5.4, 5.4)
    ax.axis("off")
    ax.annotate("", xy=(12.35, 0), xytext=(0, 0),
                arrowprops=dict(arrowstyle="-|>", lw=3, color=COL["ink"], mutation_scale=25))
    ax.text(13.7, 0, "EFFECT\nRater A\nESG score\n(0–100)", ha="center", va="center", fontsize=13, weight="bold",
            color=COL["ink"], bbox=dict(boxstyle="round,pad=0.6", fc="#F5EBDD", ec=COL["ink"], lw=1.5))
    xs = [1.2, 5.0, 8.8]
    for i, (pillar, label, cols) in enumerate(bones):
        top = i < 3
        sign = 1 if top else -1
        x0, y0, x1 = xs[i % 3], 4.3 * sign, xs[i % 3] + 2.6
        c = PILLAR_COL[pillar]
        ax.plot([x0, x1], [y0, 0], color=c, lw=2.5)
        ax.text(x0, y0 + 0.45 * sign, f"{pillar} · {label}", ha="center", va="center", fontsize=11, weight="bold",
                color="white", bbox=dict(boxstyle="round,pad=0.35", fc=c, ec=c))
        n = len(cols)
        for j, col in enumerate(cols):
            f = (j + 0.6) / (n + 0.2)
            y = y0 * (1 - f)
            x = x0 + (x1 - x0) * f
            ax.plot([x - 0.25, x], [y, y], color=c, lw=1)
            ax.text(x - 0.3, y, col.replace("_", " "), ha="right", va="center", fontsize=8.5, color=COL["ink"])
    ax.text(0, -5.25, weights_note, fontsize=9, color=COL["muted"], va="bottom")
    return fig


def univariate(df, col):
    if pd.api.types.is_numeric_dtype(df[col]):
        fig = px.histogram(df, x=col, nbins=30, marginal="box", color_discrete_sequence=[COL["teal"]],
                           title=f"Univariate: spread of {col}", labels={col: col.replace("_", " ")})
        fig.update_yaxes(title="Companies", row=1, col=1)
    else:
        g = df[col].fillna("(blank)").value_counts().reset_index()
        fig = px.bar(g, x=col, y="count", text_auto=True, color_discrete_sequence=[COL["teal"]],
                     title=f"Univariate: companies by {col}", labels={col: "", "count": "Companies"})
    return plotly_layout(fig, height=360)


def bivariate(df, col, by_sector=True, log_x=False):
    if pd.api.types.is_numeric_dtype(df[col]):
        fig = px.scatter(df, x=col, y=C.TARGET, color="Sector" if by_sector else None, log_x=log_x,
                         color_discrete_sequence=None if by_sector else [COL["teal"]],
                         hover_data=[C.ID_COL], title=f"Bivariate: {col} vs Rater A score",
                         labels={col: col.replace("_", " "), C.TARGET: SCORE})
    else:
        order = df.groupby(col)[C.TARGET].median().sort_values().index
        fig = px.box(df, x=C.TARGET, y=col, color_discrete_sequence=[COL["teal"]],
                     category_orders={col: list(order)}, title=f"Bivariate: Rater A score by {col}",
                     labels={C.TARGET: SCORE, col: ""})
    fig.add_hline(y=C.CUTOFF, line_dash="dot", line_color=COL["accent"]) if pd.api.types.is_numeric_dtype(df[col]) \
        else fig.add_vline(x=C.CUTOFF, line_dash="dot", line_color=COL["accent"])
    return plotly_layout(fig, height=400, legend=dict(orientation="h", y=-0.3))


def corr_matrix(df, cols):
    """Spearman (rank) correlations of the numeric columns and the score, ordered by strength
    with the score. Rank correlation suits skewed KPIs such as intensities."""
    num = [c for c in cols if pd.api.types.is_numeric_dtype(df[c])]
    m = df[num + [C.TARGET]].corr(method="spearman")
    order = [C.TARGET] + list(m[C.TARGET].drop(C.TARGET).abs().sort_values(ascending=False).index)
    return m.loc[order, order]


def corr_heatmap(m, title, height=None):
    n = len(m)
    fig = go.Figure(go.Heatmap(
        z=m.values, x=list(m.columns), y=list(m.index), zmin=-1, zmax=1,
        colorscale=[[0, COL["accent"]], [0.5, "#EFEAE3"], [1, COL["teal"]]],
        colorbar=dict(title="ρ"), hovertemplate="%{y} × %{x}<br>Spearman ρ = %{z:.2f}<extra></extra>",
        text=m.values, texttemplate="%{text:.1f}" if n <= 20 else None, textfont=dict(size=9)))
    fig.update_yaxes(autorange="reversed", tickfont=dict(size=9))
    fig.update_xaxes(tickangle=-60, tickfont=dict(size=9))
    return plotly_layout(fig, height=height or max(420, 20 * n + 160), title=title)


def redundant_pairs(m, threshold=0.7):
    out = []
    cols = [c for c in m.columns if c != C.TARGET]
    for i, a in enumerate(cols):
        for b in cols[i + 1:]:
            if abs(m.loc[a, b]) >= threshold:
                out.append({"Column A": a, "Column B": b, "Spearman ρ": round(float(m.loc[a, b]), 2)})
    return pd.DataFrame(out, columns=["Column A", "Column B", "Spearman ρ"]).sort_values(
        "Spearman ρ", key=abs, ascending=False)
