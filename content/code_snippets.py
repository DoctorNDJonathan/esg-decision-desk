"""The Python shown in each round's "Show me the code" panel and written into the student's
notebook. Run in order in Colab, the snippets reproduce engine/simulate.py exactly."""
import inspect

import config as C
from engine import features as FE

DATA_URL = C.DATA_URL

CHART_CODE = {
    "score_hist": f'df[target].plot.hist(bins=30, title="Rater A score"); plt.axvline({C.CUTOFF}, ls="--")',
    "score_by_sector": 'df.boxplot(column=target, by="Sector", rot=45)',
    "ghg_within_sector": 'sns.scatterplot(data=df, x="GHG_Intensity", y=target, hue="Sector"); plt.xscale("log")',
    "missing_vs_score": ('df.groupby(df[["Water_Intensity", "LTIFR"]].isna().any(axis=1))[target].mean()'
                         '.plot.bar(title="Mean score: KPI left blank?")'),
    "ghg_raw_scatter": 'df.plot.scatter(x="GHG_Intensity", y=target, logx=True)',
    "companies_by_band": 'df["Market_Cap_Band"].value_counts().plot.bar()',
    "complaints_hist": 'df["Consumer_Complaints"].plot.hist(bins=20)',
    "women_hist": 'df["Women_Workforce_Pct"].plot.hist(bins=20)',
}


def setup():
    return f'''import pandas as pd, numpy as np
import matplotlib.pyplot as plt, seaborn as sns
from sklearn.model_selection import train_test_split

df = pd.read_csv("{DATA_URL}/companies.csv")     # fictional companies
target = "{C.TARGET}"
train, valid = train_test_split(df, test_size={C.VALID_SHARE}, random_state={C.SEED})
print(df.shape, "| mean score:", round(df[target].mean(), 1))'''


def r1(charts):
    return "\n".join(f"{CHART_CODE[c]}\nplt.show()" for c in charts)


def r2(missing, engineered=()):
    head = 'print(train[["Water_Intensity", "LTIFR"]].isna().mean().round(3))   # share left blank\n'
    if missing == "zero":
        code = head + 'impute = dict(strategy="constant", fill_value=0)   # blanks become 0'
    elif missing == "drop":
        code = head + ('train = train.dropna(subset=[c for c in ["Water_Intensity", "LTIFR"] if c in features])'
                       '   # run after Round 3\nimpute = dict(strategy="median", add_indicator=False)')
    else:
        flag = missing == "median_flag"
        code = head + f'impute = dict(strategy="median", add_indicator={flag})   # add_indicator adds "was blank" columns'
    return code + "\n\n" + engineering(engineered)


def engineering(engineered=()):
    """Feature engineering: the same transformer the app uses (engine/features.py)."""
    if not engineered:
        return "engineered = ()   # no feature engineering"
    return (f"# Feature engineering (engine/features.py): fitted on training rows only\n"
            f"{inspect.getsource(FE)}\nengineered = {tuple(engineered)!r}")


def r3(features):
    return f"features = {list(features)!r}"


def r4(depth=6, min_leaf=1):
    tree = f"DecisionTreeRegressor(max_depth={depth}, min_samples_leaf={min_leaf}, random_state={C.SEED})"
    return f'''from sklearn.compose import ColumnTransformer, make_column_selector
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeRegressor
from sklearn.metrics import mean_squared_error, r2_score

prep = ColumnTransformer([
    ("num", SimpleImputer(**impute), make_column_selector(dtype_include="number")),
    ("cat", make_pipeline(SimpleImputer(strategy="most_frequent"), OneHotEncoder(handle_unknown="ignore")),
     make_column_selector(dtype_exclude="number"))], verbose_feature_names_out=False)
steps = [("eng", EngineerFeatures(engineered))] if engineered else []
model = Pipeline(steps + [("prep", prep), ("model", {tree})]).fit(train[features], train[target])
p_valid = model.predict(valid[features])
print("train R2:", round(r2_score(train[target], model.predict(train[features])), 3))
print("validation RMSE:", round(mean_squared_error(valid[target], p_valid) ** 0.5, 2),
      "| R2:", round(r2_score(valid[target], p_valid), 3))'''


def r5(cutoff):
    return f'''cutoff = {cutoff}
in_true, in_pred = valid[target] >= {C.CUTOFF}, p_valid >= cutoff
print("wrongly included:", (~in_true & in_pred).sum(), "| wrongly excluded:", (in_true & ~in_pred).sum())
print((valid[target] - p_valid).groupby(valid["Sector"]).apply(lambda e: (e ** 2).mean() ** 0.5).round(2))'''


def r6(cutoff):
    return f'''nxt = pd.read_csv("{DATA_URL}/next_year.csv")      # next year's new filers
p_next = model.predict(nxt[features])
rmse_next = mean_squared_error(nxt[target], p_next) ** 0.5
shortlist_acc = ((p_next >= {cutoff}) == (nxt[target] >= {C.CUTOFF})).mean()
print("next-year RMSE:", round(rmse_next, 2), "| shortlist accuracy:", round(shortlist_acc, 3))
both = ((nxt[target] >= {C.CUTOFF}) & (nxt["{C.RATER_B}"] >= {C.CUTOFF})).sum()
print("Rater A shortlist:", (nxt[target] >= {C.CUTOFF}).sum(), "| also on Rater B's:", both)'''


def full(d):
    """Every round's code in order: what the notebook runs."""
    return "\n\n".join([setup(), r3(d["features"]), r2(d["missing"], d.get("engineered", ())),
                        r4(d.get("depth", 6), d.get("min_leaf", 1)),
                        r5(d["cutoff"]), r6(d["cutoff"])])
