
from pathlib import Path
import json

import pandas as pd
from sklearn.model_selection import train_test_split

from ml.schema import (
    TARGET_COLUMN,
    MODEL_FEATURES,
    CATEGORICAL_FEATURES,
    NUMERICAL_FEATURES
)


# --------------------------------------------------
# PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

INPUT_PATH = (
    BASE_DIR / "data" / "processed" / "disease_model_data.csv"
)

OUTPUT_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

TEST_SIZE = 0.20
RANDOM_STATE = 42


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    print("\n" + "=" * 55)
    print("LIVESTOCKGUARD AI - DATA PREPARATION")
    print("=" * 55)

    print("\nLoading cleaned dataset...")

    if not INPUT_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {INPUT_PATH}"
        )

    df = pd.read_csv(INPUT_PATH)

    print("Dataset shape:", df.shape)


    # --------------------------------------------------
    # 1. VALIDATE COLUMNS
    # --------------------------------------------------

    required_columns = MODEL_FEATURES + [TARGET_COLUMN]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    if df[TARGET_COLUMN].isnull().any():
        raise ValueError("Target contains missing values.")

    if df[MODEL_FEATURES].isnull().any().any():
        raise ValueError("Features contain missing values.")


    # --------------------------------------------------
    # 2. SELECT MODEL FEATURES
    # --------------------------------------------------

    X = df[MODEL_FEATURES].copy()
    y = df[TARGET_COLUMN].copy()

    categorical_features = [
        col for col in CATEGORICAL_FEATURES
        if col in MODEL_FEATURES
    ]

    numerical_features = [
        col for col in NUMERICAL_FEATURES
        if col in MODEL_FEATURES
    ]

    print("\n--- FEATURE INFORMATION ---")

    print("Total model features:", len(MODEL_FEATURES))
    print("Categorical features:", len(categorical_features))
    print("Numerical features:", len(numerical_features))

    print("\nExcluded columns:")
    print("Country")
    print("Region")
    print("Cattle_ID")
    print("Farm_ID")
    print("Date")


    # --------------------------------------------------
    # 3. CHECK FEATURE TYPES
    # --------------------------------------------------

    for column in categorical_features:

        if not (
            pd.api.types.is_object_dtype(X[column])
            or pd.api.types.is_string_dtype(X[column])
        ):
            raise ValueError(
                f"Expected categorical feature: {column}"
            )

    for column in numerical_features:

        if not pd.api.types.is_numeric_dtype(X[column]):
            raise ValueError(
                f"Expected numerical feature: {column}"
            )


    # --------------------------------------------------
    # 4. CHECK TARGET DISTRIBUTION
    # --------------------------------------------------

    print("\n--- DISEASE DISTRIBUTION ---")

    class_counts = y.value_counts()

    print(class_counts.to_string())

    class_counts.to_csv(
        REPORT_DIR / "class_distribution_before_split.csv"
    )


    # --------------------------------------------------
    # 5. STRATIFIED TRAIN-TEST SPLIT
    # --------------------------------------------------

    print("\nCreating stratified train-test split...")

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=y
    )


    # --------------------------------------------------
    # 6. VERIFY CLASS REPRESENTATION
    # --------------------------------------------------

    train_classes = set(y_train.unique())
    test_classes = set(y_test.unique())

    if train_classes != test_classes:

        missing_test_classes = sorted(
            train_classes - test_classes
        )

        raise ValueError(
            "Classes missing from test data: "
            f"{missing_test_classes}"
        )


    # --------------------------------------------------
    # 7. SAVE TRAINING DATA
    # --------------------------------------------------

    train_df = X_train.copy()
    train_df[TARGET_COLUMN] = y_train

    test_df = X_test.copy()
    test_df[TARGET_COLUMN] = y_test

    train_path = OUTPUT_DIR / "disease_train.csv"
    test_path = OUTPUT_DIR / "disease_test.csv"

    train_df.to_csv(train_path, index=False)
    test_df.to_csv(test_path, index=False)


    # --------------------------------------------------
    # 8. SAVE SPLIT INFORMATION
    # --------------------------------------------------

    summary = {

        "dataset": "Global synthetic cattle dataset",

        "total_records": int(len(df)),

        "training_records": int(len(X_train)),

        "testing_records": int(len(X_test)),

        "test_size": TEST_SIZE,

        "random_state": RANDOM_STATE,

        "number_of_features": len(MODEL_FEATURES),

        "categorical_features": categorical_features,

        "numerical_features": numerical_features,

        "excluded_features": [
            "Cattle_ID",
            "Farm_ID",
            "Date",
            "Region",
            "Country"
        ],

        "number_of_classes": int(y.nunique()),

        "training_classes": int(y_train.nunique()),

        "testing_classes": int(y_test.nunique()),

        "split_method": "Stratified train-test split",

        "dataset_is_synthetic": True,

        "clinical_validation": False
    }

    with open(
        REPORT_DIR / "split_summary.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(summary, file, indent=4)


    # --------------------------------------------------
    # 9. FINISH
    # --------------------------------------------------

    print("\n" + "=" * 55)
    print("DATA PREPARATION COMPLETED")
    print("=" * 55)

    print(f"Total records: {len(df):,}")
    print(f"Training records: {len(X_train):,}")
    print(f"Testing records: {len(X_test):,}")

    print("Training classes:", y_train.nunique())
    print("Testing classes:", y_test.nunique())

    print("\nModel features:", len(MODEL_FEATURES))

    print("\nSaved files:")
    print(train_path)
    print(test_path)

    print("\nOriginal dataset remains unchanged.")


if __name__ == "__main__":
    main()
