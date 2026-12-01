
from datetime import datetime, timedelta

from sqlalchemy import select

from extensions import db
from models import Village, Animal, HealthReport


OUTBREAK_THRESHOLD = 3

SYMPTOM_PATTERNS = {
    "Respiratory": [
        "coughing",
        "nasal_discharge",
        "breathing_difficulty"
    ],
    "Digestive": ["diarrhea"],
    "Skin": ["skin_lesions"],
    "Mouth and Foot": ["oral_foot_lesions"],
    "Udder": ["udder_abnormality"],
    "Mobility": ["lameness"]
}


def get_report_patterns(report):
    detected = []

    for pattern, fields in SYMPTOM_PATTERNS.items():
        if any(
            str(getattr(report, field, "") or "").strip().lower() == "yes"
            for field in fields
        ):
            detected.append(pattern)

    return detected


def get_village_outbreak_summary(days=7):
    days = days if days in (7, 14, 30) else 7
    cutoff = datetime.utcnow() - timedelta(days=days)

    villages = db.session.scalars(
        select(Village).order_by(Village.name)
    ).all()

    summaries = []

    for village in villages:
        reports = db.session.scalars(
            select(HealthReport)
            .join(Animal, HealthReport.animal_id == Animal.id)
            .where(
                Animal.village_id == village.id,
                HealthReport.created_at >= cutoff,
                HealthReport.report_type == "illness"
            )
            .order_by(HealthReport.created_at.desc())
        ).all()

        pattern_data = {}
        latest_animal_status = {}

        for report in reports:
            patterns = get_report_patterns(report)

            if not patterns:
                continue

            animal_id = report.animal_id
            status = (
                (report.verification_status or "pending")
                .strip()
                .lower()
            )

            if animal_id not in latest_animal_status:
                latest_animal_status[animal_id] = status

            for pattern in patterns:
                data = pattern_data.setdefault(
                    pattern,
                    {
                        "animals": set(),
                        "latest_status": {},
                        "reports": 0
                    }
                )

                data["animals"].add(animal_id)
                data["reports"] += 1

                if animal_id not in data["latest_status"]:
                    data["latest_status"][animal_id] = status

        clusters = []

        for pattern, data in pattern_data.items():
            count = len(data["animals"])

            if count < OUTBREAK_THRESHOLD:
                continue

            statuses = list(data["latest_status"].values())

            verified = statuses.count("verified")
            field_reviewed = statuses.count("field_reviewed")
            rejected = statuses.count("rejected")
            pending = count - verified - field_reviewed - rejected

            clusters.append({
                "pattern": pattern,
                "affected_animals": count,
                "verified_animals": verified,
                "field_reviewed_animals": field_reviewed,
                "pending_animals": pending,
                "rejected_animals": rejected,
                "report_count": data["reports"],
                "status": "suspected_cluster"
            })

        statuses = list(latest_animal_status.values())

        verified_total = statuses.count("verified")
        field_reviewed_total = statuses.count("field_reviewed")
        rejected_total = statuses.count("rejected")
        pending_total = (
            len(statuses)
            - verified_total
            - field_reviewed_total
            - rejected_total
        )

        summaries.append({
            "village_id": village.id,
            "village_name": village.name,
            "district": village.district or "Not specified",
            "state": village.state or "Not specified",
            "total_illness_reports": len(reports),
            "affected_animals": len(latest_animal_status),
            "verified_animals": verified_total,
            "field_reviewed_animals": field_reviewed_total,
            "pending_animals": pending_total,
            "rejected_animals": rejected_total,
            "detected_clusters": clusters,
            "has_suspected_cluster": bool(clusters)
        })

    return {
        "period_days": days,
        "total_villages": len(villages),
        "villages_with_clusters": sum(
            item["has_suspected_cluster"] for item in summaries
        ),
        "total_affected_animals": sum(
            item["affected_animals"] for item in summaries
        ),
        "total_illness_reports": sum(
            item["total_illness_reports"] for item in summaries
        ),
        "villages": summaries
    }
