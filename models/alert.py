
from datetime import datetime

from extensions import db


class Alert(db.Model):
    __tablename__ = "alerts"

    id = db.Column(db.Integer, primary_key=True)

    animal_id = db.Column(
        db.Integer,
        db.ForeignKey("animals.id"),
        nullable=True
    )

    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    campaign_id = db.Column(
        db.Integer,
        db.ForeignKey("notification_campaigns.id"),
        nullable=True
    )

    alert_type = db.Column(
        db.String(50),
        nullable=False
    )

    title = db.Column(
        db.String(150),
        nullable=False
    )

    message = db.Column(
        db.Text,
        nullable=False
    )

    severity = db.Column(
        db.String(30),
        default="medium"
    )

    is_read = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    animal = db.relationship(
        "Animal",
        back_populates="alerts"
    )

    owner = db.relationship(
        "User",
        backref="alerts"
    )

    campaign = db.relationship(
        "NotificationCampaign",
        back_populates="alerts"
    )
