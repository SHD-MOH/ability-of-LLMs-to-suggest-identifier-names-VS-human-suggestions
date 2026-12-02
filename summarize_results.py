import glob
import os
from typing import Optional
import pandas as pd

RESULT_DIR = "result"
RULES_CSV = os.path.join(RESULT_DIR, "rules_result.csv")
FINAL_CSV = os.path.join(RESULT_DIR, "final result.csv")
FINAL_TXT = os.path.join(RESULT_DIR, "final result.txt")

ORDER = [
    ("Beginner", "Human", "Beginner_human"),
    ("Beginner", "AI", "Beginner_ai"),
    ("Intermediate", "Human", "Intermediate_human"),
    ("Intermediate", "AI", "Intermediate_ai"),
    ("Advanced", "Human", "Advanced_human"),
    ("Advanced", "AI", "Advanced_ai"),
]


def _is_true(series: pd.Series) -> pd.Series:
    if series.dtype == bool:
        return series
    return series.astype(str).str.strip().str.lower().isin({"1", "true", "yes", "y", "violation"})


def _find_col(df: pd.DataFrame, candidates: list) -> Optional[str]:
    lower_map = {c.lower().strip(): c for c in df.columns}
    for cand in candidates:
        if cand.lower() in lower_map:
            return lower_map[cand.lower()]
    for c in df.columns:
        cl = c.lower()
        for cand in candidates:
            if cand.lower() in cl:
                return c
    return None


def build_rules_summary() -> pd.DataFrame:
    df = pd.read_csv(RULES_CSV)
    ds_col = _find_col(df, ["dataset", "folder", "split", "group"])
    if ds_col is None:
        raise ValueError(f"Could not find dataset column in {RULES_CSV}. Columns: {list(df.columns)}")

    gen_col = _find_col(df, ["generic", "is_generic"])
    num_col = _find_col(df, ["numbered_suffix", "numbered suffix", "numbered", "is_numbered"])
    conv_col = _find_col(df, ["bad_convention", "bad convention", "convention", "is_bad_convention"])
    any_col = _find_col(df, ["any_violation", "any violation", "has_violation", "violation", "any"])

    rows = []
    for level, source, folder_key in ORDER:
        sub = df[df[ds_col].astype(str).str.strip() == folder_key]
        total = len(sub)

        def pct(col_name: Optional[str]) -> float:
            if total == 0 or col_name is None:
                return 0.0
            return round(float(_is_true(sub[col_name]).mean() * 100.0), 2)

        if any_col:
            any_pct = pct(any_col)
        else:
            masks = [
                _is_true(sub[c]).to_numpy()
                for c in (gen_col, num_col, conv_col)
                if c is not None
            ]
            if total == 0 or not masks:
                any_pct = 0.0
            else:
                any_mask = masks[0]
                for m in masks[1:]:
                    any_mask = any_mask | m
                any_pct = round(float(any_mask.mean() * 100.0), 2)

        rows.append({
            "Level": level,
            "Source": source,
            "# Identifiers": total,
            "Generic": f"{pct(gen_col):.2f}%",
            "Numbered Suffix": f"{pct(num_col):.2f}%",
            "Bad Convention": f"{pct(conv_col):.2f}%",
            "Any Violation": f"{any_pct:.2f}%",
        })

    return pd.DataFrame(rows)


def build_judge_summary() -> pd.DataFrame:
    rows = []
    for level, source, folder_key in ORDER:
        path = os.path.join(RESULT_DIR, f"LLM_as_a_judge_{folder_key}.csv")
        if not os.path.exists(path):
            matches = glob.glob(os.path.join(RESULT_DIR, f"*{folder_key}*.csv"))
            path = matches[0] if matches else ""

        if not path or not os.path.exists(path):
            rows.append({
                "Level": level,
                "Source": source,
                "# Evaluated": 0,
                "Avg Score": None,
                "Score 5 (%)": "0.00%",
                "Score <= 2 (%)": "0.00%",
            })
            continue

        jdf = pd.read_csv(path)
        score_col = _find_col(jdf, ["score", "rating", "grade"])
        scores = pd.to_numeric(jdf[score_col], errors="coerce").dropna() if score_col else pd.Series(dtype=float)
        n = len(scores)

        rows.append({
            "Level": level,
            "Source": source,
            "# Evaluated": n,
            "Avg Score": round(float(scores.mean()), 2) if n > 0 else None,
            "Score 5 (%)": f"{(scores == 5).mean() * 100:.2f}%" if n > 0 else "0.00%",
            "Score <= 2 (%)": f"{(scores <= 2).mean() * 100:.2f}%" if n > 0 else "0.00%",
        })

    return pd.DataFrame(rows)


def main():
    os.makedirs(RESULT_DIR, exist_ok=True)
    rules_summary = build_rules_summary()
    judge_summary = build_judge_summary()

    # 1) Save both tables into one CSV file: result/final result.csv
    with open(FINAL_CSV, "w", encoding="utf-8", newline="") as f:
        f.write("=== RULES SUMMARY TABLE ===\n")
        rules_summary.to_csv(f, index=False)
        f.write("\n=== LLM-AS-A-JUDGE SUMMARY TABLE ===\n")
        judge_summary.to_csv(f, index=False)

    # 2) Save formatted plain-text tables into: result/final result.txt
    with open(FINAL_TXT, "w", encoding="utf-8") as f:
        f.write("=== RULES SUMMARY TABLE ===\n")
        f.write(rules_summary.to_string(index=False))
        f.write("\n\n=== LLM-AS-A-JUDGE SUMMARY TABLE ===\n")
        f.write(judge_summary.to_string(index=False))
        f.write("\n")


if __name__ == "__main__":
    main()