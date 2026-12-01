
from datetime import datetime

from extensions import db


class Reminder(db.Model):
    __tablename__ = "reminders"

    id = db.Column(db.Integer, primary_key=True)

    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    animal_id = db.Column(
        db.Integer,
        db.ForeignKey("animals.id"),
        nullable=True
    )

    created_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    title = db.Column(
        db.String(150),
        nullable=False
    )

    description = db.Column(db.Text)

    reminder_type = db.Column(
        db.String(50)
    )

    due_date = db.Column(
        db.DateTime,
        nullable=False
    )

    is_completed = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    owner = db.relationship(
        "User",
        foreign_keys=[owner_id],
        backref="reminders"
    )

    created_by = db.relationship(
        "User",
        foreign_keys=[created_by_id]
    )

    animal = db.relationship(
        "Animal",
        backref="reminders"
    )
