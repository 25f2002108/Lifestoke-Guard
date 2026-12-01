
from pathlib import Path
import json

import pandas as pd

from ml.schema import (
    DATASET_FILENAME,
    TARGET_COLUMN,
    REQUIRED_COLUMNS,
    NUMERICAL_FEATURES,
    CATEGORICAL_FEATURES
)


# --------------------------------------------------
# PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

RAW_PATH = BASE_DIR / "data" / "raw" / DATASET_FILENAME

PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# COLUMNS NOT USED FOR MODEL TRAINING
# --------------------------------------------------

EXCLUDED_FEATURES = [
    "Cattle_ID",
    "Farm_ID",
    "Date",
    "Region",
    "Country"
]


# --------------------------------------------------
# NUMERICAL VALIDATION RANGES
# Broad data-quality checks, not clinical thresholds.
# --------------------------------------------------

VALID_RANGES = {
    "Age_Months": (0, 360),
    "Weight_kg": (50, 1500),
    "Parity": (0, 20),
    "Days_in_Milk": (0, 500),
    "Feed_Quantity_kg": (0, 100),
    "Water_Intake_L": (0, 300),
    "Walking_Distance_km": (0, 50),
    "Grazing_Duration_hrs": (0, 24),
    "Rumination_Time_hrs": (0, 24),
    "Resting_Hours": (0, 24),
    "Body_Temperature_C": (30, 45),
    "Heart_Rate_bpm": (10, 200),
    "Respiratory_Rate": (1, 120),
    "Ambient_Temperature_C": (-30, 60),
    "Humidity_percent": (0, 100),
    "Housing_Score": (0, 1),
    "Milk_Yield_L": (0, 100),
    "Previous_Week_Avg_Yield": (0, 100),
    "Body_Condition_Score": (1, 5),
    "Milking_Interval_hrs": (0, 48)
}


VACCINE_COLUMNS = [
    "FMD_Vaccine",
    "Brucellosis_Vaccine",
    "HS_Vaccine",
    "BQ_Vaccine",
    "Anthrax_Vaccine",
    "IBR_Vaccine",
    "BVD_Vaccine",
    "Rabies_Vaccine"
]


# --------------------------------------------------
# CLEANING FUNCTION
# --------------------------------------------------

def clean_dataset():

    print("\nLoading original dataset...")

    if not RAW_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {RAW_PATH}"
        )

    df = pd.read_csv(RAW_PATH)

    original_rows = len(df)

    print(f"Original records: {original_rows:,}")


    # --------------------------------------------------
    # 1. CHECK REQUIRED COLUMNS
    # --------------------------------------------------

    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Required columns missing: {missing_columns}"
        )


    # --------------------------------------------------
    # 2. REMOVE EXACT DUPLICATE ROWS
    # --------------------------------------------------

    duplicate_count = int(df.duplicated().sum())

    df = df.drop_duplicates().copy()


    # --------------------------------------------------
    # 3. CLEAN TEXT VALUES
    # --------------------------------------------------

    text_columns = df.select_dtypes(
        include=["object", "string"]
    ).columns

    for column in text_columns:

        df[column] = (
            df[column]
            .astype("string")
            .str.strip()
        )

        # Convert empty strings to missing values
        df[column] = df[column].replace(
            "", pd.NA
        )


    # --------------------------------------------------
    # 4. CONVERT NUMERICAL COLUMNS
    # --------------------------------------------------

    numeric_columns = [
        col for col in NUMERICAL_FEATURES
        if col in df.columns
    ] + [
        col for col in VACCINE_COLUMNS
        if col in df.columns
    ]

    for column in numeric_columns:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )


    # --------------------------------------------------
    # 5. VALIDATE NUMERICAL RANGES
    # Do not automatically delete unusual observations.
    # --------------------------------------------------

    range_issues = {}

    for column, (minimum, maximum) in VALID_RANGES.items():

        if column not in df.columns:
            continue

        invalid_mask = (
            (df[column] < minimum)
            | (df[column] > maximum)
        )

        invalid_count = int(invalid_mask.sum())

        if invalid_count > 0:

            range_issues[column] = {
                "invalid_count": invalid_count,
                "minimum_allowed": minimum,
                "maximum_allowed": maximum
            }


    # --------------------------------------------------
    # 6. VALIDATE VACCINE VALUES
    # --------------------------------------------------

    vaccine_issues = {}

    for column in VACCINE_COLUMNS:

        if column not in df.columns:
            continue

        invalid_mask = ~df[column].isin([0, 1])

        invalid_count = int(invalid_mask.sum())

        if invalid_count > 0:

            vaccine_issues[column] = invalid_count


    # --------------------------------------------------
    # 7. VALIDATE TARGET
    # --------------------------------------------------

    missing_target = int(
        df[TARGET_COLUMN].isna().sum()
    )

    df = df.dropna(
        subset=[TARGET_COLUMN]
    ).copy()


    # --------------------------------------------------
    # 8. CHECK REMAINING MISSING VALUES
    # --------------------------------------------------

    missing_report = (
        df.isnull()
        .sum()
        .sort_values(ascending=False)
    )

    missing_report = missing_report[
        missing_report > 0
    ]

    missing_report.to_csv(
        REPORT_DIR / "cleaned_missing_values.csv"
    )


    # --------------------------------------------------
    # 9. SAVE CLEANED DATASET
    # Keep original metadata for reference.
    # --------------------------------------------------

    cleaned_path = (
        PROCESSED_DIR / "cattle_cleaned.csv"
    )

    df.to_csv(
        cleaned_path,
        index=False
    )


    # --------------------------------------------------
    # 10. CREATE MODEL-READY DATASET
    # Remove identifiers and unreliable geography.
    # --------------------------------------------------

    model_df = df.drop(
        columns=EXCLUDED_FEATURES,
        errors="ignore"
    ).copy()

    model_path = (
        PROCESSED_DIR / "disease_model_data.csv"
    )

    model_df.to_csv(
        model_path,
        index=False
    )


    # --------------------------------------------------
    # 11. SAVE CLEANING REPORT
    # --------------------------------------------------

    report = {
        "original_records": int(original_rows),
        "records_after_cleaning": int(len(df)),
        "duplicate_rows_removed": duplicate_count,
        "missing_target_rows_removed": missing_target,
        "remaining_missing_values": int(
            df.isnull().sum().sum()
        ),
        "number_of_disease_classes": int(
            df[TARGET_COLUMN].nunique()
        ),
        "excluded_model_features": EXCLUDED_FEATURES,
        "numerical_range_issues": range_issues,
        "vaccine_value_issues": vaccine_issues,
        "dataset_is_synthetic": True,
        "clinical_validation": False
    }

    report_path = (
        REPORT_DIR / "cleaning_summary.json"
    )

    with open(
        report_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4
        )


    # --------------------------------------------------
    # 12. PRINT RESULTS
    # --------------------------------------------------

    print("\n" + "=" * 55)
    print("DATA CLEANING COMPLETED")
    print("=" * 55)

    print(f"Original records: {original_rows:,}")
    print(f"Cleaned records: {len(df):,}")
    print(f"Duplicates removed: {duplicate_count}")
    print(f"Missing target rows removed: {missing_target}")

    print(
        "Remaining missing values:",
        int(df.isnull().sum().sum())
    )

    print(
        "Disease classes:",
        df[TARGET_COLUMN].nunique()
    )

    print("\nNumerical range issues:")
    print(
        json.dumps(
            range_issues,
            indent=4
        )
    )

    print("\nVaccine value issues:")
    print(
        json.dumps(
            vaccine_issues,
            indent=4
        )
    )

    print("\nSaved files:")
    print(cleaned_path)
    print(model_path)
    print(report_path)

    print("\nOriginal raw dataset remains unchanged.")


if __name__ == "__main__":
    clean_dataset()
