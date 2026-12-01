from pathlib import Path
import json

import pandas as pd

from ml.schema import (
    DATASET_FILENAME,
    TARGET_COLUMN,
    REQUIRED_COLUMNS,
    NUMERICAL_FEATURES
)


# --------------------------------------------------
# PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

DATA_PATH = BASE_DIR / "data" / "raw" / DATASET_FILENAME

REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# LOAD DATASET
# --------------------------------------------------

def main():

    print("\n" + "=" * 55)
    print("LIVESTOCKGUARD AI - DATASET AUDIT")
    print("=" * 55)

    if not DATA_PATH.exists():
        print("\nERROR: Dataset file not found!")
        print(f"Expected location: {DATA_PATH}")
        return

    print("\nLoading dataset...")

    df = pd.read_csv(DATA_PATH)

    print("\nDataset loaded successfully.")
    print(f"Rows: {df.shape[0]:,}")
    print(f"Columns: {df.shape[1]}")


    # --------------------------------------------------
    # COLUMN CHECK
    # --------------------------------------------------

    print("\n--- COLUMN CHECK ---")

    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    extra_columns = [
        col for col in df.columns
        if col not in REQUIRED_COLUMNS
    ]

    print("Required columns missing:", missing_columns)
    print("Additional columns:", extra_columns)


    # --------------------------------------------------
    # MISSING VALUES
    # --------------------------------------------------

    print("\n--- MISSING VALUES ---")

    missing_values = df.isnull().sum()

    missing_report = missing_values[
        missing_values > 0
    ].sort_values(ascending=False)

    if missing_report.empty:
        print("No missing values found.")
    else:
        print(missing_report.to_string())

    missing_report.to_csv(
        REPORT_DIR / "missing_values.csv"
    )


    # --------------------------------------------------
    # DUPLICATE CHECK
    # --------------------------------------------------

    print("\n--- DUPLICATE CHECK ---")

    duplicate_rows = int(df.duplicated().sum())

    print("Duplicate rows:", duplicate_rows)

    if "Cattle_ID" in df.columns:
        duplicate_ids = int(
            df["Cattle_ID"].duplicated().sum()
        )

        print("Duplicate cattle IDs:", duplicate_ids)


    # --------------------------------------------------
    # TARGET DISTRIBUTION
    # --------------------------------------------------

    print("\n--- DISEASE DISTRIBUTION ---")

    if TARGET_COLUMN in df.columns:

        target_counts = (
            df[TARGET_COLUMN]
            .value_counts(dropna=False)
        )

        print(target_counts.to_string())

        target_counts.to_csv(
            REPORT_DIR / "disease_distribution.csv"
        )

        print("\nNumber of classes:", df[TARGET_COLUMN].nunique())

    else:
        target_counts = pd.Series(dtype="int64")
        print("Target column not found.")


    # --------------------------------------------------
    # NUMERICAL FEATURE CHECK
    # --------------------------------------------------

    print("\n--- NUMERICAL FEATURE SUMMARY ---")

    available_numeric = [
        col for col in NUMERICAL_FEATURES
        if col in df.columns
    ]

    numeric_summary = df[
        available_numeric
    ].describe().T

    print(numeric_summary.to_string())

    numeric_summary.to_csv(
        REPORT_DIR / "numeric_summary.csv"
    )


    # --------------------------------------------------
    # REGION AND COUNTRY CHECK
    # --------------------------------------------------

    print("\n--- REGION / COUNTRY CHECK ---")

    if {"Region", "Country"}.issubset(df.columns):

        region_country = (
            df.groupby(["Region", "Country"])
            .size()
            .reset_index(name="record_count")
            .sort_values(
                "record_count",
                ascending=False
            )
        )

        print(region_country.head(30).to_string(index=False))

        region_country.to_csv(
            REPORT_DIR / "region_country_pairs.csv",
            index=False
        )


    # --------------------------------------------------
    # CATTLE ID CHECK
    # --------------------------------------------------

    print("\n--- CATTLE ID CHECK ---")

    if "Cattle_ID" in df.columns:

        print(
            "Unique cattle IDs:",
            df["Cattle_ID"].nunique()
        )

        print(
            "Total records:",
            len(df)
        )


    # --------------------------------------------------
    # DATA TYPES
    # --------------------------------------------------

    print("\n--- DATA TYPES ---")

    print(df.dtypes.to_string())

    dtype_report = df.dtypes.astype(str)

    dtype_report.to_csv(
        REPORT_DIR / "data_types.csv"
    )


    # --------------------------------------------------
    # SAVE AUDIT SUMMARY
    # --------------------------------------------------

    summary = {
        "dataset_name": DATASET_FILENAME,
        "total_records": int(len(df)),
        "total_columns": int(len(df.columns)),
        "missing_values_total": int(df.isnull().sum().sum()),
        "duplicate_rows": duplicate_rows,
        "target_column": TARGET_COLUMN,
        "number_of_classes": (
            int(df[TARGET_COLUMN].nunique())
            if TARGET_COLUMN in df.columns
            else None
        ),
        "missing_required_columns": missing_columns,
        "additional_columns": extra_columns,
        "dataset_tag": "synthetic",
        "clinical_validation": False
    }

    with open(
        REPORT_DIR / "audit_summary.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            indent=4
        )


    # --------------------------------------------------
    # FINISH
    # --------------------------------------------------

    print("\n" + "=" * 55)
    print("DATASET AUDIT COMPLETED")
    print("=" * 55)

    print("\nReports saved inside:")
    print(REPORT_DIR)

    print("\nImportant:")
    print("This dataset is synthetic.")
    print("Audit results do not establish clinical validity.")


if __name__ == "__main__":
    main()