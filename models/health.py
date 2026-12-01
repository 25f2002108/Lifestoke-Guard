
from datetime import datetime

from extensions import db


class HealthReport(db.Model):
    __tablename__ = "health_reports"

    id = db.Column(db.Integer, primary_key=True)

    animal_id = db.Column(
        db.Integer,
        db.ForeignKey("animals.id"),
        nullable=False
    )

    report_type = db.Column(
        db.String(30),
        nullable=False,
        default="routine"
    )

    temperature_c = db.Column(db.Float)

    appetite = db.Column(db.String(30))
    activity_level = db.Column(db.String(30))
    water_intake = db.Column(db.String(30))
    rumination_status = db.Column(db.String(30))

    coughing = db.Column(db.String(20))
    nasal_discharge = db.Column(db.String(20))
    diarrhea = db.Column(db.String(20))
    breathing_difficulty = db.Column(db.String(20))
    skin_lesions = db.Column(db.String(20))
    swelling = db.Column(db.String(20))
    udder_abnormality = db.Column(db.String(20))
    oral_foot_lesions = db.Column(db.String(20))
    lameness = db.Column(db.String(20))

    days_since_symptom_onset = db.Column(db.Integer)

    health_status = db.Column(db.String(30))
    severity = db.Column(db.String(30))

    # AI-generated health assessment
    ai_risk_level = db.Column(db.String(20))
    ai_risk_confidence = db.Column(db.Float)
    ai_suggestions = db.Column(db.Text)
    ai_generated_at = db.Column(db.DateTime)

    symptoms = db.Column(db.Text)
    notes = db.Column(db.Text)

    # Health issue resolution
    resolution_status = db.Column(
        db.String(20),
        nullable=False,
        default="active"
    )

    resolved_at = db.Column(db.DateTime)
    resolution_notes = db.Column(db.Text)

    verification_status = db.Column(
        db.String(30),
        default="pending"
    )

    verified_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id")
    )

    verified_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    animal = db.relationship(
        "Animal",
        back_populates="health_reports"
    )

    verifier = db.relationship(
        "User",
        back_populates="health_reports_verified",
        foreign_keys=[verified_by_id]
    )

    def __repr__(self):
        return f"<HealthReport {self.id}>"

