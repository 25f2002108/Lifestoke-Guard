
def get_condition_suggestions(report):
    """
    Suggest possible conditions from reported symptoms.

    These are screening suggestions, not veterinary diagnoses.
    """

    suggestions = []

    def yes(field):
        return getattr(report, field, None) == "yes"

    def add(condition, reason, urgency="moderate"):
        suggestions.append({
            "condition": condition,
            "reason": reason,
            "urgency": urgency
        })

    # Respiratory symptoms
    if yes("coughing") and yes("nasal_discharge"):
        add(
            "Respiratory infection pattern",
            "Coughing and nasal discharge were reported.",
            "high"
        )

    elif yes("coughing") or yes("nasal_discharge"):
        add(
            "Possible respiratory problem",
            "A respiratory symptom was reported.",
            "moderate"
        )

    if yes("breathing_difficulty"):
        add(
            "Breathing-related emergency concern",
            "Difficulty breathing was reported. Arrange urgent veterinary assessment.",
            "urgent"
        )

    # Digestive symptoms
    if yes("diarrhea"):
        add(
            "Digestive or intestinal problem",
            "Diarrhea was reported.",
            "moderate"
        )

    # Skin-related symptoms
    if yes("skin_lesions"):
        add(
            "Skin disease pattern",
            "Skin lesions were reported.",
            "moderate"
        )

    # Swelling
    if yes("swelling"):
        add(
            "Inflammatory or swelling-related problem",
            "Abnormal swelling was reported.",
            "moderate"
        )

    # Udder-related symptoms
    if yes("udder_abnormality"):
        add(
            "Possible udder or mastitis-related problem",
            "An udder abnormality was reported.",
            "high"
        )

    # Mouth and foot symptoms
    if yes("oral_foot_lesions"):
        add(
            "Mouth or foot lesion concern",
            "Lesions around the mouth or feet were reported.",
            "high"
        )

    # Lameness
    if yes("lameness"):
        add(
            "Mobility or lameness problem",
            "Difficulty walking or lameness was reported.",
            "moderate"
        )

    # No symptoms reported
    if not suggestions:
        suggestions.append({
            "condition": "No specific symptom pattern detected",
            "reason": "No listed symptoms were reported. Continue routine monitoring.",
            "urgency": "low"
        })

    # Duration-based attention
    duration = getattr(report, "days_since_symptom_onset", None)

    if duration is not None and duration >= 3:
        suggestions.append({
            "condition": "Persistent symptoms",
            "reason": f"Symptoms have reportedly continued for {duration} days. Veterinary assessment is recommended.",
            "urgency": "high"
        })

    return suggestions
