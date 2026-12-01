
import json
from datetime import datetime
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from services.symptom_engine import get_condition_suggestions


BASE_DIR = Path(__file__).resolve().parents[1]

MODEL_PATH = (
    BASE_DIR
    / "ml"
    / "trained_models"
    / "hybrid_health_risk_model.joblib"
)


# Load the trained model once and reuse it.
@lru_cache(maxsize=1)
def load_risk_model():

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Health-risk model not found: {MODEL_PATH}"
        )

    return joblib.load(MODEL_PATH)


def convert_report_to_features(report):
    """
    Convert HealthReport database fields into
    the numerical features expected by the ML model.
    """

    appetite_mapping = {
        "normal": 0,
        "reduced": 1,
        "poor": 2,
        "unknown": 1
    }

    activity_mapping = {
        "normal": 0,
        "low": 1,
        "very_low": 2,
        "unknown": 1
    }

    water_mapping = {
        "normal": 0,
        "reduced": 1,
        "increased": 1,
        "unknown": 1
    }

    rumination_mapping = {
        "normal": 0,
        "reduced": 1,
        "absent": 2,
        "unknown": 1
    }

    symptoms = [
        "coughing",
        "nasal_discharge",
        "diarrhea",
        "breathing_difficulty",
        "skin_lesions",
        "swelling",
        "udder_abnormality",
        "oral_foot_lesions",
        "lameness"
    ]

    symptom_count = sum(
        getattr(report, field, None) == "yes"
        for field in symptoms
    )

    # These are selected as urgent warning signs
    # for the demonstration risk model.
    red_flag_fields = [
        "breathing_difficulty",
        "oral_foot_lesions",
        "udder_abnormality"
    ]

    red_flag_count = sum(
        getattr(report, field, None) == "yes"
        for field in red_flag_fields
    )

    features = {
        "temperature_c": report.temperature_c,

        "appetite_score": appetite_mapping.get(
            report.appetite, 1
        ),

        "activity_score": activity_mapping.get(
            report.activity_level, 1
        ),

        "water_score": water_mapping.get(
            report.water_intake, 1
        ),

        "rumination_score": rumination_mapping.get(
            report.rumination_status, 1
        ),

        "days_since_onset": (
            report.days_since_symptom_onset
            if report.days_since_symptom_onset is not None
            else 0
        ),

        "symptom_count": symptom_count,

        "red_flag_count": red_flag_count
    }

    return pd.DataFrame([features])


def predict_health_assessment(report):

    model = load_risk_model()

    features = convert_report_to_features(report)

    risk_level = model.predict(features)[0]

    probabilities = model.predict_proba(features)[0]

    class_probabilities = dict(
        zip(model.classes_, probabilities)
    )

    confidence = float(
        class_probabilities[risk_level]
    )

    suggestions = get_condition_suggestions(report)

    return {
        "risk_level": str(risk_level),

        # This is model probability, not clinical certainty.
        "risk_confidence": round(confidence, 4),

        "suggestions": suggestions,

        "suggestions_json": json.dumps(suggestions),

        "generated_at": datetime.utcnow()
    }
