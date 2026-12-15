"""Builds the student's personalised Colab notebook from the code that ran in the app."""
import nbformat as nbf

from content import code_snippets as S


def build(d):
    md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
    name = d.get("name") or "Analyst"
    model = f"a decision tree regressor (depth {d.get('depth', 6)}, min leaf {d.get('min_leaf', 1)})"
    eng = ", ".join(d.get("engineered") or ()) or "none"
    cells = [
        md(f"# ESG Decision Desk: {name}'s decision trail\n\nCompanies and ratings are fictional. Each section "
           "repeats one decision you made in the simulator. Run the cells in order; the numbers match the app. "
           "Under each heading, write **why** you made that choice, in your own words."),
        code(S.setup()),
        md(f"## 1. Understand: I looked at {', '.join(d['charts'])}\n\n**Why:** "), code(S.r1(d["charts"])),
        md(f"## 3. Features: I kept {len(d['features'])} columns\n\n(Run before Round 2, which may need "
           "the list.)\n\n**Why:** "), code(S.r3(d["features"])),
        md(f"## 2. Prepare: missing values, I chose `{d['missing']}`; engineered features: {eng}\n\n**Why:** "),
        code(S.r2(d["missing"], d.get("engineered", ()))),
        md(f"## 4. Model: I chose {model}\n\n**Why:** "),
        code(S.r4(d.get("depth", 6), d.get("min_leaf", 1))),
        md(f"## 5. Evaluate: my cut-off is {d['cutoff']}\n\n**Why:** "), code(S.r5(d["cutoff"])),
        md("## 6. Deploy: next year's filers\n\n**What would I do differently?** "), code(S.r6(d["cutoff"])),
    ]
    nb = nbf.v4.new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3"}
    return nbf.writes(nb)
