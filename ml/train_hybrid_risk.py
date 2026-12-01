
import os

import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer


DATA_DIR = "ml/data/processed"
MODEL_DIR = "ml/trained_models"
REPORT_DIR = "ml/reports"

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(REPORT_DIR, exist_ok=True)

FEATURES = [
    "temperature_c",
    "appetite_score",
    "activity_score",
    "water_score",
    "rumination_score",
    "days_since_onset",
    "symptom_count",
    "red_flag_count"
]

RISK_LEVELS = ["Healthy", "Low", "Medium", "High"]


def generate_synthetic_data(records=20000):

    print("Generating synthetic health-risk records...")

    rng = np.random.default_rng(42)

    temperature = rng.normal(38.5, 0.7, records)
    temperature = np.clip(temperature, 36.0, 42.0)

    appetite = rng.choice(
        [0, 1, 2],
        records,
        p=[0.65, 0.25, 0.10]
    )

    activity = rng.choice(
        [0, 1, 2],
        records,
        p=[0.60, 0.28, 0.12]
    )

    water = rng.choice(
        [0, 1, 2],
        records,
        p=[0.70, 0.20, 0.10]
    )

    rumination = rng.choice(
        [0, 1, 2],
        records,
        p=[0.65, 0.25, 0.10]
    )

    days = rng.integers(0, 15, records)

    symptom_count = rng.poisson(1.0, records)
    symptom_count = np.clip(symptom_count, 0, 9)

    red_flag_count = rng.binomial(
        3,
        0.12,
        records
    )

    data = pd.DataFrame({
        "temperature_c": temperature,
        "appetite_score": appetite,
        "activity_score": activity,
        "water_score": water,
        "rumination_score": rumination,
        "days_since_onset": days,
        "symptom_count": symptom_count,
        "red_flag_count": red_flag_count
    })

    # Generate demonstration labels from explicit rules.
    score = np.zeros(records)

    score += np.where(temperature >= 39.5, 2, 0)
    score += np.where(temperature >= 40.5, 2, 0)

    score += appetite
    score += activity
    score += water
    score += rumination

    score += np.where(days >= 3, 1, 0)
    score += np.where(days >= 7, 1, 0)

    score += symptom_count * 1.2
    score += red_flag_count * 2.5

    data["risk_level"] = np.select(
        [
            score <= 1,
            score <= 4,
            score <= 8
        ],
        [
            "Healthy",
            "Low",
            "Medium"
        ],
        default="High"
    )

    # Save generated dataset for transparency and reuse.
    data.to_csv(
        f"{DATA_DIR}/hybrid_risk_training_data.csv",
        index=False
    )

    print("\nGenerated records:", len(data))

    print("\nRisk distribution:")
    print(data["risk_level"].value_counts())

    return data


def train_model(data):

    print("\nPreparing training and testing data...")

    X = data[FEATURES]
    y = data["risk_level"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )

    model = Pipeline([
        (
            "imputer",
            SimpleImputer(strategy="median")
        ),
        (
            "classifier",
            RandomForestClassifier(
                n_estimators=150,
                max_depth=12,
                min_samples_leaf=3,
                class_weight="balanced",
                random_state=42,
                n_jobs=-1
            )
        )
    ])

    print("\nTraining Random Forest risk model...")

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    accuracy = accuracy_score(y_test, predictions)

    print("\n" + "=" * 50)
    print("HYBRID HEALTH-RISK MODEL RESULTS")
    print("=" * 50)

    print(f"\nAccuracy: {accuracy:.4f}")

    print("\nClassification Report:")

    report = classification_report(
        y_test,
        predictions,
        labels=RISK_LEVELS,
        zero_division=0
    )

    print(report)

    print("\nConfusion Matrix:")

    matrix = confusion_matrix(
        y_test,
        predictions,
        labels=RISK_LEVELS
    )

    print(pd.DataFrame(
        matrix,
        index=RISK_LEVELS,
        columns=RISK_LEVELS
    ))

    joblib.dump(
        model,
        f"{MODEL_DIR}/hybrid_health_risk_model.joblib"
    )

    with open(
        f"{REPORT_DIR}/hybrid_risk_classification_report.txt",
        "w",
        encoding="utf-8"
    ) as file:
        file.write(report)

    print("\nModel saved:")
    print(f"{MODEL_DIR}/hybrid_health_risk_model.joblib")


def main():

    print("\nLIVESTOCKGUARD AI")
    print("HYBRID HEALTH-RISK MODEL TRAINING")

    data = generate_synthetic_data()

    train_model(data)

    print("\nTRAINING COMPLETED")


if __name__ == "__main__":
    main()
