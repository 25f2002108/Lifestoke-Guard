from datetime import datetime

from extensions import db


class FieldVisit(db.Model):
    __tablename__ = "field_visits"

    id = db.Column(db.Integer, primary_key=True)

    representative_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    animal_id = db.Column(
        db.Integer,
        db.ForeignKey("animals.id")
    )

    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id")
    )

    visit_date = db.Column(db.DateTime, default=datetime.utcnow)

    purpose = db.Column(db.String(150))
    observations = db.Column(db.Text)
    action_taken = db.Column(db.Text)

    status = db.Column(db.String(30), default="completed")

    representative = db.relationship(
        "User",
        foreign_keys=[representative_id],
        backref="field_visits"
    )

    animal = db.relationship("Animal", backref="field_visits")

    owner = db.relationship(
        "User",
        foreign_keys=[owner_id],
        backref="received_field_visits"
    )