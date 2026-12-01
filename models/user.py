from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

from extensions import db, login_manager


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=True)

    password_hash = db.Column(db.String(255), nullable=False)

    role = db.Column(db.String(30), nullable=False, default="owner")
    village_id = db.Column(db.Integer, db.ForeignKey("villages.id"))

    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    animals = db.relationship(
        "Animal",
        back_populates="owner",
        foreign_keys="Animal.owner_id"
    )

    health_reports_verified = db.relationship(
        "HealthReport",
        back_populates="verifier",
        foreign_keys="HealthReport.verified_by_id"
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.email}>"



@login_manager.user_loader
def load_user(user_id):
    user = db.session.get(User, int(user_id))

    if user is None or not user.is_active:
        return None

    return user
