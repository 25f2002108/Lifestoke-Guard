
import json
from datetime import datetime

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    current_app,
    abort
)

from flask_login import login_required, current_user
from sqlalchemy import select

from extensions import db
from models import Animal, HealthReport, Alert
from services.ai_health_service import predict_health_assessment


health = Blueprint("health", __name__, url_prefix="/health")


CATEGORICAL_FIELDS = {
    "appetite": ["normal", "reduced", "poor", "unknown"],
    "activity_level": ["normal", "low", "very_low", "unknown"],
    "water_intake": ["normal", "reduced", "increased", "unknown"],
    "rumination_status": ["normal", "reduced", "absent", "unknown"],
}


SYMPTOM_FIELDS = [
    "coughing",
    "nasal_discharge",
    "diarrhea",
    "breathing_difficulty",
    "skin_lesions",
    "swelling",
    "udder_abnormality",
    "oral_foot_lesions",
    "lameness",
]


def create_health_alert(animal, report):
    """
    Create an automatic owner alert based on the AI risk assessment.
    """

    risk = (report.ai_risk_level or "").strip().lower()

    if risk == "high":
        title = "High Health Risk Detected"
        severity = "high"

        message = (
            f"The health assessment for {animal.name or 'your animal'} "
            f"(Tag: {animal.tag_code}) indicates a HIGH health risk. "
            "Review the health report and contact a qualified "
            "veterinarian promptly."
        )

    elif risk == "medium":
        title = "Moderate Health Risk Detected"
        severity = "medium"

        message = (
            f"The health assessment for {animal.name or 'your animal'} "
            f"(Tag: {animal.tag_code}) indicates a MODERATE health risk. "
            "Monitor the animal closely, review the health report, "
            "and seek veterinary advice if symptoms persist or worsen."
        )

    else:
        return False

    alert = Alert(
        animal_id=animal.id,
        owner_id=animal.owner_id,
        alert_type="health_risk",
        title=title,
        message=message,
        severity=severity
    )

    db.session.add(alert)

    return True


@health.route("/animal/<int:animal_id>/add", methods=["GET", "POST"])
@login_required
def add_report(animal_id):

    if current_user.role != "owner":
        abort(403)

    animal = db.session.scalar(
        select(Animal).where(
            Animal.id == animal_id,
            Animal.owner_id == current_user.id,
            Animal.is_active.is_(True)
        )
    )

    if not animal:
        flash("Animal not found.", "danger")
        return redirect(url_for("animals.list_animals"))

    if request.method == "POST":

        report_type = request.form.get(
            "report_type", "routine"
        ).strip()

        if report_type not in ["routine", "illness"]:
            flash("Invalid report type.", "danger")
            return redirect(
                url_for("health.add_report", animal_id=animal.id)
            )

        temperature_value = request.form.get(
            "temperature_c", ""
        ).strip()

        try:
            temperature = (
                float(temperature_value)
                if temperature_value else None
            )
        except ValueError:
            flash("Enter a valid temperature.", "danger")
            return redirect(
                url_for("health.add_report", animal_id=animal.id)
            )

        if temperature is not None and not (-20 <= temperature <= 70):
            flash(
                "Temperature value is outside the accepted data-entry range.",
                "danger"
            )
            return redirect(
                url_for("health.add_report", animal_id=animal.id)
            )

        values = {}

        for field, allowed_values in CATEGORICAL_FIELDS.items():

            value = request.form.get(
                field, "unknown"
            ).strip().lower()

            if value not in allowed_values:
                flash(
                    f"Invalid value for {field.replace('_', ' ')}.",
                    "danger"
                )
                return redirect(
                    url_for("health.add_report", animal_id=animal.id)
                )

            values[field] = value

        symptoms = {}

        for field in SYMPTOM_FIELDS:

            value = request.form.get(
                field, "unknown"
            ).strip().lower()

            if value not in ["yes", "no", "unknown"]:
                flash(
                    f"Invalid value for {field.replace('_', ' ')}.",
                    "danger"
                )
                return redirect(
                    url_for("health.add_report", animal_id=animal.id)
                )

            symptoms[field] = value

        days_value = request.form.get(
            "days_since_symptom_onset", ""
        ).strip()

        try:
            days = int(days_value) if days_value else None
        except ValueError:
            flash("Enter a valid number of days.", "danger")
            return redirect(
                url_for("health.add_report", animal_id=animal.id)
            )

        if days is not None and days < 0:
            flash(
                "Days since symptom onset cannot be negative.",
                "danger"
            )
            return redirect(
                url_for("health.add_report", animal_id=animal.id)
            )

        notes = request.form.get("notes", "").strip()

        report = HealthReport(
            animal_id=animal.id,
            report_type=report_type,
            temperature_c=temperature,
            appetite=values["appetite"],
            activity_level=values["activity_level"],
            water_intake=values["water_intake"],
            rumination_status=values["rumination_status"],
            days_since_symptom_onset=days,
            symptoms=", ".join(
                f"{key}: {value}"
                for key, value in symptoms.items()
            ),
            notes=notes or None,
            verification_status="pending"
        )

        for field, value in symptoms.items():
            setattr(report, field, value)

        ai_success = False
        alert_created = False

        try:
            ai_result = predict_health_assessment(report)

            report.ai_risk_level = ai_result["risk_level"]
            report.ai_risk_confidence = ai_result["risk_confidence"]
            report.ai_suggestions = ai_result["suggestions_json"]
            report.ai_generated_at = ai_result["generated_at"]

            ai_success = True

            # Create an owner alert for medium or high risk.
            alert_created = create_health_alert(animal, report)

        except Exception:
            current_app.logger.exception(
                "AI health assessment failed for animal %s",
                animal.id
            )

        # Save the health report and alert together.
        db.session.add(report)

        try:
            db.session.commit()

        except Exception:
            db.session.rollback()

            current_app.logger.exception(
                "Failed to save health report for animal %s",
                animal.id
            )

            flash(
                "Could not save the health report. Please try again.",
                "danger"
            )

            return redirect(
                url_for("health.add_report", animal_id=animal.id)
            )

        if ai_success and alert_created:
            flash(
                "Health report submitted. AI assessment generated "
                "and a health alert has been created.",
                "success"
            )

        elif ai_success:
            flash(
                "Health report submitted and AI assessment generated.",
                "success"
            )

        else:
            flash(
                "Health report saved, but AI assessment could not be generated.",
                "warning"
            )

        return redirect(
            url_for("health.animal_reports", animal_id=animal.id)
        )

    return render_template(
        "health/add_report.html",
        animal=animal
    )



@health.route("/animal/<int:animal_id>/reports")
@login_required
def animal_reports(animal_id):
    import json

    animal = db.session.get(Animal, animal_id)

    if not animal:
        abort(404)

    if current_user.role != "admin" and animal.owner_id != current_user.id:
        abort(403)

    reports = db.session.scalars(
        select(HealthReport)
        .where(HealthReport.animal_id == animal.id)
        .order_by(HealthReport.created_at.desc())
    ).all()

    # Convert saved JSON recommendations into Python lists
    for report in reports:
        try:
            suggestions = (
                json.loads(report.ai_suggestions)
                if isinstance(report.ai_suggestions, str)
                else report.ai_suggestions
            )
        except (json.JSONDecodeError, TypeError):
            suggestions = []

        report.ai_suggestions_display = (
            suggestions if isinstance(suggestions, list) else []
        )

    return render_template(
        "health/animal_reports.html",
        animal=animal,
        reports=reports
    )



@health.route("/reports")
@login_required
def reports():

    query = (
        select(HealthReport)
        .join(Animal)
        .order_by(HealthReport.created_at.desc())
    )

    if current_user.role != "admin":
        query = query.where(
            Animal.owner_id == current_user.id
        )

    all_reports = db.session.scalars(query).all()

    return render_template(
        "health/all_reports.html",
        reports=all_reports
    )


@health.route("/report/<int:report_id>")
@login_required
def report_detail(report_id):

    query = (
        select(HealthReport)
        .join(Animal)
        .where(HealthReport.id == report_id)
    )

    if current_user.role != "admin":
        query = query.where(
            Animal.owner_id == current_user.id
        )

    report = db.session.scalar(query)

    if not report:
        flash("Health report not found.", "danger")
        return redirect(
            url_for("animals.list_animals")
        )

    ai_suggestions = []

    if report.ai_suggestions:
        try:
            ai_suggestions = json.loads(
                report.ai_suggestions
            )
        except (json.JSONDecodeError, TypeError):
            ai_suggestions = []

    return render_template(
        "health/report_detail.html",
        report=report,
        ai_suggestions=ai_suggestions
    )


# FIELD REPRESENTATIVE: mark a report as reviewed

@health.route(
    "/report/<int:report_id>/field-review",
    methods=["POST"]
)
@login_required
def field_review(report_id):

    if current_user.role != "field_rep":
        abort(403)

    from models import FieldVisit

    report = db.session.get(
        HealthReport,
        report_id
    )

    if not report:
        abort(404)

    visit = db.session.scalar(
        select(FieldVisit).where(
            FieldVisit.representative_id == current_user.id,
            FieldVisit.animal_id == report.animal_id,
            FieldVisit.status.in_(
                ["in_progress", "completed"]
            )
        )
    )

    if not visit:
        flash(
            "You are not assigned to review this animal.",
            "danger"
        )
        return redirect(
            url_for("field_portal.dashboard")
        )

    if report.verification_status in ["verified", "rejected"]:
        flash(
            "This report has already received an admin decision.",
            "warning"
        )
        return redirect(
            url_for("field_portal.dashboard")
        )

    report.verification_status = "field_reviewed"

    db.session.commit()

    flash(
        "Report marked as field reviewed. "
        "Admin verification is still pending.",
        "success"
    )

    return redirect(
        url_for("field_portal.dashboard")
    )


# ADMIN: final report verification

@health.route(
    "/report/<int:report_id>/admin-review",
    methods=["POST"]
)
@login_required
def admin_review(report_id):

    if current_user.role != "admin":
        abort(403)

    report = db.session.get(
        HealthReport,
        report_id
    )

    if not report:
        abort(404)

    decision = request.form.get(
        "decision", ""
    ).strip().lower()

    if decision not in ["verified", "rejected"]:
        flash(
            "Invalid verification decision.",
            "danger"
        )
        return redirect(
            url_for("health.report_detail", report_id=report.id)
        )

    if report.verification_status in ["verified", "rejected"]:
        flash(
            "This report already has a final admin decision.",
            "warning"
        )
        return redirect(
            url_for("health.report_detail", report_id=report.id)
        )

    report.verification_status = decision
    report.verified_by_id = current_user.id
    report.verified_at = datetime.utcnow()

    # Notify the owner about the admin's decision.
    animal = report.animal

    if decision == "verified":
        title = "Health Report Verified"
        message = (
            f"The health report for {animal.name or 'your animal'} "
            f"(Tag: {animal.tag_code}) has been verified by the admin."
        )
    else:
        title = "Health Report Rejected"
        message = (
            f"The health report for {animal.name or 'your animal'} "
            f"(Tag: {animal.tag_code}) has been rejected by the admin. "
            "Please review the report and contact the administration "
            "if clarification is needed."
        )

    verification_alert = Alert(
        animal_id=animal.id,
        owner_id=animal.owner_id,
        alert_type="report_verification",
        title=title,
        message=message,
        severity="medium"
    )

    db.session.add(verification_alert)
    db.session.commit()

    flash(
        f"Report {decision} successfully. Owner has been notified.",
        "success"
    )

    return redirect(
        url_for("health.report_detail", report_id=report.id)
    )


@health.route("/report/<int:report_id>/resolve", methods=["POST"])
@login_required
def resolve_report(report_id):

    report = db.session.get(HealthReport, report_id)

    if not report:
        abort(404)

    # Only the animal's owner can report recovery
    if current_user.role != "owner" or report.animal.owner_id != current_user.id:
        abort(403)

    # Only illness reports can be resolved
    if report.report_type != "illness":
        abort(400)

    if report.resolution_status == "resolved":
        flash("This health issue is already marked as resolved.", "info")
        return redirect(
            url_for("health.animal_reports", animal_id=report.animal_id)
        )

    report.resolution_status = "resolved"
    report.resolved_at = datetime.utcnow()

    db.session.commit()

    flash("Health issue marked as resolved successfully.", "success")

    return redirect(
        url_for("health.animal_reports", animal_id=report.animal_id)
    )

