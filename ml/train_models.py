
import json
import time

import joblib
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from ml.schema import (
    TARGET_COLUMN,
    CATEGORICAL_FEATURES,
    NUMERICAL_FEATURES,
    MODEL_FEATURES
)


BASE_DIR = "ml/data/processed"
MODEL_DIR = "ml/trained_models"
REPORT_DIR = "ml/reports"


def load_data():
    print("Loading training and testing data...")

    train_df = pd.read_csv(f"{BASE_DIR}/disease_train.csv")
    test_df = pd.read_csv(f"{BASE_DIR}/disease_test.csv")

    X_train = train_df[MODEL_FEATURES]
    y_train = train_df[TARGET_COLUMN]

    X_test = test_df[MODEL_FEATURES]
    y_test = test_df[TARGET_COLUMN]

    print(f"Training records: {len(X_train)}")
    print(f"Testing records: {len(X_test)}")

    return X_train, X_test, y_train, y_test


def create_preprocessor():

    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore"))
    ])

    numerical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median"))
    ])

    preprocessor = ColumnTransformer([
        ("categorical", categorical_pipeline, CATEGORICAL_FEATURES),
        ("numerical", numerical_pipeline, NUMERICAL_FEATURES)
    ])

    return preprocessor


def train_and_evaluate(name, classifier, X_train, X_test, y_train, y_test):

    print("\n" + "=" * 55)
    print(f"TRAINING: {name}")
    print("=" * 55)

    pipeline = Pipeline([
        ("preprocessor", create_preprocessor()),
        ("classifier", classifier)
    ])

    start_time = time.time()

    pipeline.fit(X_train, y_train)

    training_time = round(time.time() - start_time, 2)

    print("Training completed.")
    print("Making predictions...")

    predictions = pipeline.predict(X_test)

    accuracy = accuracy_score(y_test, predictions)
    macro_f1 = f1_score(y_test, predictions, average="macro")
    weighted_f1 = f1_score(y_test, predictions, average="weighted")

    print("\n--- RESULTS ---")
    print(f"Accuracy:    {accuracy:.4f}")
    print(f"Macro F1:    {macro_f1:.4f}")
    print(f"Weighted F1: {weighted_f1:.4f}")
    print(f"Training time: {training_time} seconds")

    report = classification_report(
        y_test,
        predictions,
        output_dict=True,
        zero_division=0
    )

    print("\nClassification report saved.")

    joblib.dump(
        pipeline,
        f"{MODEL_DIR}/{name.lower()}_model.joblib"
    )

    pd.DataFrame(report).transpose().to_csv(
        f"{REPORT_DIR}/{name.lower()}_classification_report.csv"
    )

    labels = sorted(y_test.unique())

    matrix = confusion_matrix(
        y_test,
        predictions,
        labels=labels
    )

    pd.DataFrame(
        matrix,
        index=labels,
        columns=labels
    ).to_csv(f"{REPORT_DIR}/{name.lower()}_confusion_matrix.csv")

    return {
        "model": name,
        "accuracy": round(accuracy, 4),
        "macro_f1": round(macro_f1, 4),
        "weighted_f1": round(weighted_f1, 4),
        "training_time_seconds": training_time
    }


def main():

    print("\nLIVESTOCKGUARD AI - MODEL TRAINING")

    X_train, X_test, y_train, y_test = load_data()

    models = [
        (
            "RandomForest",
            RandomForestClassifier(
                n_estimators=200,
                class_weight="balanced_subsample",
                random_state=42,
                n_jobs=-1
            )
        ),
        (
            "ExtraTrees",
            ExtraTreesClassifier(
                n_estimators=200,
                class_weight="balanced",
                random_state=42,
                n_jobs=-1
            )
        )
    ]

    results = []

    for name, classifier in models:

        result = train_and_evaluate(
            name,
            classifier,
            X_train,
            X_test,
            y_train,
            y_test
        )

        results.append(result)

    results_df = pd.DataFrame(results)

    results_df.to_csv(
        f"{REPORT_DIR}/model_comparison.csv",
        index=False
    )

    print("\n" + "=" * 55)
    print("MODEL COMPARISON")
    print("=" * 55)

    print(results_df.to_string(index=False))

    print("\nModels saved in:", MODEL_DIR)
    print("Reports saved in:", REPORT_DIR)


if __name__ == "__main__":
    main()
