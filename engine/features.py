"""Feature engineering for Round 2 (Prepare).

Built as a scikit-learn transformer so that anything it learns (sector medians) comes from the
training rows only and travels inside the model pipeline to validation and next year's filers
(Kuhn & Johnson, 2019, Feature Engineering and Selection, ch. 3; Kaufman et al., 2012, ACM TKDD).
"""
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

INTENSITY = ["GHG_Intensity", "Energy_Intensity", "Water_Intensity"]
CORE_BLANKS = ["Water_Intensity", "LTIFR"]
OPTIONS = {   # key -> (label, new column(s))
    "blank_count": ("Count the core KPIs each company left blank", "KPIs_Left_Blank"),
    "sector_relative": ("Divide GHG, energy and water intensity by the sector's median",
                        "GHG_Intensity_vs_Sector, Energy_Intensity_vs_Sector, Water_Intensity_vs_Sector"),
    "log_ghg": ("Replace GHG intensity with its log (base 10)", "GHG_Intensity_log"),
}


class EngineerFeatures(BaseEstimator, TransformerMixin):
    """Adds engineered columns to a DataFrame of BRSR inputs. `which` lists keys of OPTIONS.
    A column is only built when the columns it needs were kept in Round 3."""

    def __init__(self, which=()):
        self.which = which

    def fit(self, X, y=None):
        self.feature_names_in_ = np.asarray(X.columns, dtype=object)
        self.medians_ = {}
        if "sector_relative" in self.which and "Sector" in X:
            for c in INTENSITY:
                if c in X:
                    self.medians_[c] = (X.groupby("Sector")[c].median().to_dict(), float(X[c].median()))
        self.names_out_ = list(self.transform(X.head(1)).columns)
        return self

    def transform(self, X):
        X = X.copy()
        if "blank_count" in self.which and any(c in X for c in CORE_BLANKS):
            X["KPIs_Left_Blank"] = X[[c for c in CORE_BLANKS if c in X]].isna().sum(axis=1)
        for c, (by_sector, overall) in self.medians_.items():
            X[f"{c}_vs_Sector"] = X[c] / X["Sector"].map(by_sector).astype(float).fillna(overall)
        if "log_ghg" in self.which and "GHG_Intensity" in X:   # same position, so the tree sees the same order
            X["GHG_Intensity"] = np.log10(X["GHG_Intensity"].astype(float))
            X = X.rename(columns={"GHG_Intensity": "GHG_Intensity_log"})
        return X

    def get_feature_names_out(self, input_features=None):
        return np.asarray(self.names_out_, dtype=object)

    def to_raw(self, name, threshold, sector=None):
        """(raw column, raw threshold) for a split on an engineered column, or None."""
        if name == "GHG_Intensity_log":
            return "GHG_Intensity", float(10 ** threshold)
        if name.endswith("_vs_Sector") and name[:-10] in self.medians_:
            by_sector, overall = self.medians_[name[:-10]]
            return name[:-10], float(threshold * by_sector.get(sector, overall))
        return None
