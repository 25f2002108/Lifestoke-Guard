
import pandas as pd

from sklearn.feature_selection import mutual_info_classif
from sklearn.metrics import mutual_info_score
from sklearn.preprocessing import LabelEncoder

from ml.schema import (
    TARGET_COLUMN,
    CATEGORICAL_FEATURES,
    NUMERICAL_FEATURES
)

DATA_PATH = "ml/data/processed/disease_train.csv"


def main():

    print("\nLIVESTOCKGUARD AI - FEATURE SIGNAL AUDIT")

    df = pd.read_csv(DATA_PATH)

    # Use a sample to make the analysis faster.
    sample = df.sample(
        n=min(30000, len(df)),
        random_state=42
    ).reset_index(drop=True)

    y = LabelEncoder().fit_transform(sample[TARGET_COLUMN])

    results = []

    print("\nChecking categorical feature relationships...")

    for column in CATEGORICAL_FEATURES:

        values = sample[column].fillna("Unknown").astype(str)

        encoded = pd.factorize(values)[0]

        score = mutual_info_score(y, encoded)

        results.append({
            "feature": column,
            "type": "Categorical",
            "mutual_information": score
        })

    print("Checking numerical feature relationships...")

    for column in NUMERICAL_FEATURES:

        values = pd.to_numeric(
            sample[column],
            errors="coerce"
        )

        values = values.fillna(values.median())

        score = mutual_info_classif(
            values.to_frame(),
            y,
            discrete_features=False,
            random_state=42
        )[0]

        results.append({
            "feature": column,
            "type": "Numerical",
            "mutual_information": score
        })

    results_df = pd.DataFrame(results)

    results_df = results_df.sort_values(
        "mutual_information",
        ascending=False
    )

    print("\n--- FEATURE IMPORTANCE SIGNAL ---")

    print(results_df.to_string(index=False))

    results_df.to_csv(
        "ml/reports/feature_signal_audit.csv",
        index=False
    )

    print("\n--- DISEASE CLASS COUNTS ---")

    print(
        sample[TARGET_COLUMN]
        .value_counts()
        .to_string()
    )

    print("\n--- HEALTHY VS DISEASE FEATURE COMPARISON ---")

    healthy = sample[sample[TARGET_COLUMN] == "Healthy"]
    diseased = sample[sample[TARGET_COLUMN] != "Healthy"]

    for column in NUMERICAL_FEATURES:

        healthy_mean = healthy[column].mean()
        diseased_mean = diseased[column].mean()

        print(
            f"{column:30} "
            f"Healthy: {healthy_mean:.3f} | "
            f"Diseased: {diseased_mean:.3f}"
        )

    print("\nAudit saved to ml/reports/feature_signal_audit.csv")


if __name__ == "__main__":
    main()
