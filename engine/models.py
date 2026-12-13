"""Model pipelines: mean baseline, linear regression, decision tree regressor.

Categorical columns are picked with make_column_selector(dtype_exclude="number") because
pandas 3 stores text as a `str` dtype, not `object`.
"""
from sklearn.compose import ColumnTransformer, make_column_selector
from sklearn.dummy import DummyRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor

import config as C

MISSING_OPTIONS = ["drop", "zero", "median", "median_flag"]
MODEL_KINDS = ["baseline", "linear", "tree"]


def numeric_imputer(missing):
    if missing == "zero":
        return SimpleImputer(strategy="constant", fill_value=0)
    return SimpleImputer(strategy="median", add_indicator=(missing == "median_flag"))


def build(kind="tree", missing="median_flag", depth=5, min_leaf=1):
    """missing='drop' trains on complete rows only; at prediction time blanks get the median."""
    num = [numeric_imputer(missing)] + ([StandardScaler()] if kind == "linear" else [])
    prep = ColumnTransformer([
        ("num", make_pipeline(*num), make_column_selector(dtype_include="number")),
        ("cat", make_pipeline(SimpleImputer(strategy="most_frequent"),
                              OneHotEncoder(handle_unknown="ignore")),
         make_column_selector(dtype_exclude="number")),
    ], verbose_feature_names_out=False)
    est = {"baseline": DummyRegressor(strategy="mean"),
           "linear": LinearRegression(),
           "tree": DecisionTreeRegressor(max_depth=depth, min_samples_leaf=min_leaf,
                                         random_state=C.SEED)}[kind]
    return Pipeline([("prep", prep), ("model", est)])
