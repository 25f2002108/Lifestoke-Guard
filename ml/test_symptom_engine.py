
from types import SimpleNamespace

from services.symptom_engine import get_condition_suggestions


def main():

    print("\nLIVESTOCKGUARD AI - SYMPTOM ENGINE TEST")

    report = SimpleNamespace(
        coughing="yes",
        nasal_discharge="yes",
        diarrhea="no",
        breathing_difficulty="no",
        skin_lesions="no",
        swelling="no",
        udder_abnormality="no",
        oral_foot_lesions="no",
        lameness="no",
        days_since_symptom_onset=2
    )

    results = get_condition_suggestions(report)

    print("\nPossible condition suggestions:")

    for item in results:
        print("\nCondition:", item["condition"])
        print("Reason:", item["reason"])
        print("Urgency:", item["urgency"])

    print("\nTEST COMPLETED")


if __name__ == "__main__":
    main()

