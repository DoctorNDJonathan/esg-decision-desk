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
