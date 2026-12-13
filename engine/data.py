"""Loading and splitting. Plain Python (no Streamlit) so tests and notebooks reuse it."""
import pandas as pd
from sklearn.model_selection import train_test_split

import config as C

NOT_FEATURES = (C.ID_COL, C.TARGET, C.RATER_B)


def load():
    """Return (this_year, next_year) data frames."""
    return pd.read_csv(C.COMPANIES_CSV), pd.read_csv(C.NEXT_CSV)


def all_features():
    cols = pd.read_csv(C.COMPANIES_CSV, nrows=1).columns
    return [c for c in cols if c not in NOT_FEATURES]


def clean_features():
    """Every input column except the planted leak."""
    return [c for c in all_features() if c != C.LEAK_COL]


def validation_split(df):
    """Hold out 25% of this year's companies for honest validation (seed 42)."""
    return train_test_split(df, test_size=C.VALID_SHARE, random_state=C.SEED)
