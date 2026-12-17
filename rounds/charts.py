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
    """Horizontal bars: one bar per leaf size, length = how many leaves hold that many companies."""
    g = sizes["companies_in_leaf"].value_counts().sort_index().rename_axis("size").reset_index(name="leaves")
    fig = go.Figure(go.Bar(x=g["leaves"], y=g["size"], orientation="h", marker_color=COL["teal"],
                           text=g["leaves"], textposition="outside", cliponaxis=False,
                           hovertemplate="%{x} leaves hold %{y} training companies each<extra></extra>"))
    fig.update_xaxes(title="Number of leaves", rangemode="tozero")
    fig.update_yaxes(title="Training companies in the leaf", type="category" if len(g) <= 25 else "linear")
    return plotly_layout(fig, title="How many companies stand behind each leaf?",
                         height=min(640, max(300, 22 * len(g) + 120)))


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


def fishbone_html(bones, weights_note=""):
    """Responsive Ishikawa (cause-and-effect) diagram in HTML and CSS.

    Wide screens: three bones above and three below a spine that points to the effect.
    Narrow screens (phones): the effect comes first and the bones stack as full-width cards,
    so text keeps a readable size instead of shrinking with a fixed-size picture."""
    import html
    cards = []
    for i, (pillar, label, cols) in enumerate(bones):
        c = PILLAR_COL[pillar]
        items = "".join(f"<li>{html.escape(x.replace('_', ' '))}</li>" for x in cols)
        pos = "fb-up" if i < 3 else "fb-down"
        cards.append(f'<div class="fb-bone {pos}" style="--c:{c}"><div class="fb-tag">{pillar} · '
                     f'{html.escape(label)}</div><ul>{items}</ul></div>')
    legend = "".join(f'<span><i style="background:{PILLAR_COL[p]}"></i>{PILLAR_NAME[p]}</span>' for p in "ESG")
    return f"""
<style>
.fb {{ display:grid; grid-template-columns: repeat(3, minmax(0,1fr)) minmax(120px,170px); gap:10px 14px;
       font-family: inherit; color:{COL['ink']}; }}
.fb-bone {{ position:relative; border:1px solid var(--c); border-left:6px solid var(--c); border-radius:8px;
            background:{COL['card']}; padding:8px 10px; }}
.fb-tag {{ font-weight:700; color:#fff; background:var(--c); display:inline-block; border-radius:6px;
           padding:2px 8px; font-size:0.85rem; margin-bottom:4px; }}
.fb-bone ul {{ margin:0; padding-left:1.1rem; font-size:0.82rem; line-height:1.35; }}
.fb-up::after, .fb-down::before {{ content:""; position:absolute; left:55%; width:3px; height:18px;
            background:var(--c); transform:skewX(-35deg); }}
.fb-up::after {{ bottom:-19px; }}
.fb-down::before {{ top:-19px; transform:skewX(35deg); }}
.fb-legend {{ grid-row:1; }}
.fb-up {{ grid-row:2; }} .fb-down {{ grid-row:4; }}
.fb-spine {{ grid-column:1 / 4; grid-row:3; align-self:center; height:4px; background:{COL['ink']}; position:relative;
             margin:6px 0; }}
.fb-spine::after {{ content:""; position:absolute; right:-14px; top:-8px; border-left:16px solid {COL['ink']};
                    border-top:10px solid transparent; border-bottom:10px solid transparent; }}
.fb-head {{ grid-column:4; grid-row:2 / 5; align-self:center; text-align:center; font-weight:700;
            background:#F5EBDD; border:2px solid {COL['ink']}; border-radius:12px; padding:14px 8px;
            font-size:1rem; }}
.fb-head small {{ display:block; font-weight:400; font-size:0.78rem; }}
.fb-note {{ grid-column:1 / -1; grid-row:5; font-size:0.78rem; color:{COL['muted']}; }}
.fb-legend {{ grid-column:1 / -1; font-size:0.8rem; display:flex; gap:14px; flex-wrap:wrap; }}
.fb-legend i {{ display:inline-block; width:12px; height:12px; border-radius:3px; margin-right:5px;
                vertical-align:-1px; }}
@media (max-width: 760px) {{
  .fb {{ grid-template-columns: 1fr; }}
  .fb-head, .fb-legend, .fb-up, .fb-down, .fb-note {{ grid-column:1; grid-row:auto; }}
  .fb-head {{ order:-2; }} .fb-legend {{ order:-1; }}
  .fb-head::after {{ content:"▲ causes below point to this effect"; display:block; font-weight:400;
                     font-size:0.75rem; margin-top:4px; }}
  .fb-spine, .fb-up::after, .fb-down::before {{ display:none; }}
  .fb-bone ul {{ columns: 2; column-gap: 1.4rem; }}
}}
@media (max-width: 420px) {{ .fb-bone ul {{ columns: 1; }} }}
</style>
<div class="fb" role="img" aria-label="Ishikawa diagram: six groups of BRSR Core causes of the Rater A ESG score">
  <div class="fb-legend">{legend}</div>
  {''.join(cards[:3])}
  <div class="fb-spine"></div>
  <div class="fb-head">EFFECT<br>Rater A ESG score<small>(0–100)</small></div>
  {''.join(cards[3:])}
  <div class="fb-note">{html.escape(weights_note)}</div>
</div>"""
