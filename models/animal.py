from datetime import datetime

from extensions import db


class Village(db.Model):
    __tablename__ = "villages"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    district = db.Column(db.String(120))
    state = db.Column(db.String(120), default="Punjab")

    animals = db.relationship("Animal", back_populates="village")
    users = db.relationship("User", backref="village")

    def __repr__(self):
        return f"<Village {self.name}>"


class Animal(db.Model):
    __tablename__ = "animals"

    id = db.Column(db.Integer, primary_key=True)

    tag_code = db.Column(
        db.String(30),
        unique=True,
        nullable=False,
        index=True
    )

    name = db.Column(db.String(100))
    species = db.Column(db.String(30), nullable=False)
    breed = db.Column(db.String(100))

    sex = db.Column(db.String(20))
    date_of_birth = db.Column(db.Date)

    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    village_id = db.Column(
        db.Integer,
        db.ForeignKey("villages.id")
    )

    is_lactating = db.Column(db.Boolean, default=False)
    notes = db.Column(db.Text)

    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    owner = db.relationship(
        "User",
        back_populates="animals",
        foreign_keys=[owner_id]
    )

    village = db.relationship("Village", back_populates="animals")

    health_reports = db.relationship(
        "HealthReport",
        back_populates="animal",
        cascade="all, delete-orphan"
    )

    alerts = db.relationship(
        "Alert",
        back_populates="animal"
    )

    def __repr__(self):
        return f"<Animal {self.tag_code}>"