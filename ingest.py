"""Simple CSV ingestion to create a consolidated campaign_data.json

Place CSVs in the ./data directory. This script will read all CSV files and
write a single JSON file at ./data/campaign_data.json for MVP usage.

This is intentionally minimal — it does not build a vector index. It prepares
data for later RAG/indexing steps.
"""
import os
import glob
import pandas as pd
import json
from utils import write_json, ensure_hash_salt, hash_pii, normalize_date_series, split_r_score, load_dotenv


DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
OUTPUT_PATH = os.path.join(DATA_DIR, "campaign_data.json")


def clean_model1(df: pd.DataFrame):
    # normalize dates
    for c in ("start_date", "end_date"):
        if c in df.columns:
            df[c] = normalize_date_series(df[c])
    return df


def clean_model2(df: pd.DataFrame):
    # cast numeric fields and normalize Date
    for c in ("Revenue", "Cost"):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    if "Date" in df.columns:
        df["Date"] = normalize_date_series(df["Date"]) 
    return df


def clean_model3(df: pd.DataFrame):
    # split R_Score into numeric and label
    if "R_Score" in df.columns:
        nums = []
        labels = []
        for v in df["R_Score"]:
            n, lab = split_r_score(v)
            nums.append(n)
            labels.append(lab)
        df["R_Score_num"] = nums
        df["R_Score_label"] = labels
    # numeric casts
    for c in ("M_Score", "AOV", "LTV_Score"):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def clean_model4(df: pd.DataFrame):
    # numeric casts for transactional amounts
    for c in ("Unit_Purchased", "Total_Amount", "Discount_Amount", "Net_Amount", "Shipping_Fee", "Tax_Amount"):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def clean_model5(df: pd.DataFrame):
    # text cleaning optional: ensure Associated_Text_Snippet exists
    if "Associated_Text_Snippet" in df.columns:
        df["Associated_Text_Snippet"] = df["Associated_Text_Snippet"].fillna("")
    return df


def hash_pii_in_df(df: pd.DataFrame, cols=("Customer_ID", "Order_ID")):
    salt = ensure_hash_salt()
    for c in cols:
        if c in df.columns:
            df[c] = df[c].apply(lambda v: hash_pii(v, salt))
    return df


def ingest_csvs(data_dir=DATA_DIR, out_path=OUTPUT_PATH):
    os.makedirs(data_dir, exist_ok=True)
    csv_files = glob.glob(os.path.join(data_dir, "*.csv"))
    result = {}
    for f in csv_files:
        name = os.path.splitext(os.path.basename(f))[0]
        try:
            df = pd.read_csv(f, dtype=str)
        except Exception:
            # try with utf-8-sig
            df = pd.read_csv(f, encoding="utf-8-sig", dtype=str)

        # Apply model-specific cleaning
        if name.startswith("model1"):
            df = clean_model1(df)
        elif name.startswith("model2"):
            df = clean_model2(df)
        elif name.startswith("model3"):
            df = clean_model3(df)
        elif name.startswith("model4"):
            df = clean_model4(df)
        elif name.startswith("model5") or name == "unstructured_data":
            df = clean_model5(df)

        # Hash PII columns
        df = hash_pii_in_df(df, cols=("Customer_ID", "Order_ID"))

        # Convert DataFrame to list of records (JSON-serializable)
        result[name] = df.fillna("").to_dict(orient="records")
    write_json(result, out_path)
    print(f"Wrote consolidated data to {out_path}")
    return result


if __name__ == "__main__":
    ingest_csvs()
