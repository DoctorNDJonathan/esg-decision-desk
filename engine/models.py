"""Model pipeline: (optional feature engineering) -> imputation and one-hot encoding -> decision tree regressor.

Categorical columns are picked with make_column_selector(dtype_exclude="number") because
pandas 3 stores text as a `str` dtype, not `object`.
"""
from sklearn.compose import ColumnTransformer, make_column_selector
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeRegressor

import config as C
from engine.features import EngineerFeatures

MISSING_OPTIONS = ["drop", "zero", "median", "median_flag"]


def numeric_imputer(missing):
    if missing == "zero":
        return SimpleImputer(strategy="constant", fill_value=0)
    return SimpleImputer(strategy="median", add_indicator=(missing == "median_flag"))


def build(missing="median_flag", depth=5, min_leaf=1, engineered=()):
    """missing='drop' trains on complete rows only; at prediction time blanks get the median."""
    prep = ColumnTransformer([
        ("num", numeric_imputer(missing), make_column_selector(dtype_include="number")),
        ("cat", make_pipeline(SimpleImputer(strategy="most_frequent"),
                              OneHotEncoder(handle_unknown="ignore")),
         make_column_selector(dtype_exclude="number")),
    ], verbose_feature_names_out=False)
    tree = DecisionTreeRegressor(max_depth=depth, min_samples_leaf=min_leaf, random_state=C.SEED)
    eng = [("eng", EngineerFeatures(tuple(engineered)))] if engineered else []
    return Pipeline(eng + [("prep", prep), ("model", tree)])
