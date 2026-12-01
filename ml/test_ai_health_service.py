
from types import SimpleNamespace

from services.ai_health_service import (
    convert_report_to_features,
    predict_health_assessment
)


def main():

    print("\nLIVESTOCKGUARD AI - INTEGRATION TEST")

    report = SimpleNamespace(
        temperature_c=40.0,

        appetite="poor",
        activity_level="very_low",
        water_intake="reduced",
        rumination_status="absent",

        days_since_symptom_onset=3,

        coughing="yes",
        nasal_discharge="yes",
        diarrhea="no",
        breathing_difficulty="no",
        skin_lesions="no",
        swelling="no",
        udder_abnormality="no",
        oral_foot_lesions="no",
        lameness="no"
    )

    print("\nConverting report into model features...")

    features = convert_report_to_features(report)

    print(features.to_string(index=False))

    print("\nGenerating AI assessment...")

    result = predict_health_assessment(report)

    print("\n--- AI HEALTH ASSESSMENT ---")

    print("Risk level:", result["risk_level"])

    print(
        "Model probability:",
        f'{result["risk_confidence"] * 100:.2f}%'
    )

    print("\nPossible conditions:")

    for suggestion in result["suggestions"]:
        print(
            suggestion["condition"],
            "-",
            suggestion["urgency"]
        )

    print("\nINTEGRATION TEST COMPLETED")


if __name__ == "__main__":
    main()
