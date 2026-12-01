
from datetime import datetime

from extensions import db


class NotificationCampaign(db.Model):
    __tablename__ = "notification_campaigns"

    id = db.Column(db.Integer, primary_key=True)
    created_by_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=False
    )
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    target_type = db.Column(
        db.String(30), nullable=False, default="all"
    )
    village_id = db.Column(
        db.Integer, db.ForeignKey("villages.id"), nullable=True
    )
    severity = db.Column(
        db.String(30), nullable=False, default="info"
    )
    recipient_count = db.Column(
        db.Integer, nullable=False, default=0
    )
    created_at = db.Column(
        db.DateTime, default=datetime.utcnow, nullable=False
    )

    creator = db.relationship("User", foreign_keys=[created_by_id])
    village = db.relationship("Village")
    alerts = db.relationship("Alert", back_populates="campaign")


class AdminActivity(db.Model):
    __tablename__ = "admin_activities"

    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=True
    )
    action = db.Column(db.String(100), nullable=False)
    target_type = db.Column(db.String(50), nullable=True)
    target_id = db.Column(db.Integer, nullable=True)
    details = db.Column(db.Text)
    created_at = db.Column(
        db.DateTime, default=datetime.utcnow, nullable=False
    )

    actor = db.relationship("User", foreign_keys=[actor_id])
