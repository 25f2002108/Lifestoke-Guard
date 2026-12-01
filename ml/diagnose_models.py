
import joblib
import pandas as pd

from sklearn.metrics import classification_report

from ml.schema import TARGET_COLUMN, MODEL_FEATURES


DATA_PATH = "ml/data/processed/disease_test.csv"


def diagnose(model_name):

    print("\n" + "=" * 60)
    print(f"DIAGNOSING: {model_name}")
    print("=" * 60)

    test_df = pd.read_csv(DATA_PATH)

    X_test = test_df[MODEL_FEATURES]
    y_test = test_df[TARGET_COLUMN]

    model = joblib.load(
        f"ml/trained_models/{model_name}_model.joblib"
    )

    predictions = model.predict(X_test)

    print("\n--- ACTUAL CLASS DISTRIBUTION ---")

    print(
        y_test.value_counts()
        .head(10)
        .to_string()
    )

    print("\n--- PREDICTED CLASS DISTRIBUTION ---")

    print(
        pd.Series(predictions)
        .value_counts()
        .head(15)
        .to_string()
    )

    report = classification_report(
        y_test,
        predictions,
        output_dict=True,
        zero_division=0
    )

    report_df = pd.DataFrame(report).transpose()

    class_report = report_df[
        ~report_df.index.isin(
            ["accuracy", "macro avg", "weighted avg"]
        )
    ]

    print("\n--- BEST PERFORMING CLASSES ---")

    print(
        class_report[
            ["precision", "recall", "f1-score", "support"]
        ]
        .sort_values("f1-score", ascending=False)
        .head(15)
        .to_string()
    )

    print("\n--- WORST PERFORMING CLASSES ---")

    print(
        class_report[
            ["precision", "recall", "f1-score", "support"]
        ]
        .sort_values("f1-score")
        .head(15)
        .to_string()
    )

    print("\n--- CLASS RECALL SUMMARY ---")

    print(
        "Classes with zero recall:",
        (class_report["recall"] == 0).sum()
    )

    print(
        "Classes with recall above 50%:",
        (class_report["recall"] > 0.5).sum()
    )


if __name__ == "__main__":

    diagnose("randomforest")
    diagnose("extratrees")
