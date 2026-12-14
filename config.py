"""Settings and paths for ESG Decision Desk. Companies and ratings are fictional."""
from pathlib import Path

SEED = 42
ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
COMPANIES_CSV = DATA_DIR / "companies.csv"   # "this year": students model on these
NEXT_CSV = DATA_DIR / "next_year.csv"        # new filers, hidden until Round 6
DATA_URL = "https://raw.githubusercontent.com/DoctorNDJonathan/esg-decision-desk/main/data"

TARGET = "Rater_A_Score"
RATER_B = "Rater_B_Score"
ID_COL = "Company_ID"
LEAK_COL = "ESG_Fund_Ownership_Pct"          # planted: decided FROM the rating; blank next year
MISSING_COLS = ["Water_Intensity", "LTIFR"]  # planted: missing not at random
VALID_SHARE = 0.25
CUTOFF = 60                                   # fund cut-off on the 0-100 score
RE_CEILING = 60                               # highest renewables % seen this year
INSTRUCTOR_CODE = "bana2026"                  # public default; set INSTRUCTOR_CODE in Streamlit secrets for a real class
