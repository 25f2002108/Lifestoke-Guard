
from datetime import datetime

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort
)
from flask_login import login_required, current_user
from sqlalchemy import select

from extensions import db
from models import User, Animal, FieldVisit


field_reps = Blueprint(
    "field_reps",
    __name__,
    url_prefix="/field-reps"
)


# --------------------------------------------------
# ADMIN ACCESS PROTECTION
# --------------------------------------------------

@field_reps.before_request
@login_required
def protect_routes():

    if current_user.role != "admin":
        abort(403)


# --------------------------------------------------
# LIST REPRESENTATIVES
# --------------------------------------------------

@field_reps.route("/")
def list_representatives():

    representatives = db.session.scalars(
        select(User)
        .where(User.role == "field_rep")
        .order_by(User.created_at.desc())
    ).all()

    return render_template(
        "field_reps/list.html",
        representatives=representatives
    )


# --------------------------------------------------
# ADD REPRESENTATIVE
# --------------------------------------------------

@field_reps.route("/add", methods=["GET", "POST"])
def add_representative():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Name, email and password are required.", "danger")
            return redirect(url_for("field_reps.add_representative"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
            return redirect(url_for("field_reps.add_representative"))

        existing_user = db.session.scalar(
            select(User).where(User.email == email)
        )

        if existing_user:
            flash("An account with this email already exists.", "danger")
            return redirect(url_for("field_reps.add_representative"))

        representative = User(
            name=name,
            email=email,
            phone=phone or None,
            role="field_rep",
            is_active=True
        )

        representative.set_password(password)

        db.session.add(representative)
        db.session.commit()

        flash("Field representative added successfully.", "success")

        return redirect(url_for("field_reps.list_representatives"))

    return render_template("field_reps/add.html")


# --------------------------------------------------
# ACTIVATE / DEACTIVATE REPRESENTATIVE
# --------------------------------------------------

@field_reps.route("/<int:user_id>/toggle-status", methods=["POST"])
def toggle_status(user_id):

    representative = db.session.scalar(
        select(User).where(
            User.id == user_id,
            User.role == "field_rep"
        )
    )

    if not representative:
        flash("Field representative not found.", "danger")
        return redirect(url_for("field_reps.list_representatives"))

    representative.is_active = not representative.is_active

    db.session.commit()

    status = "activated" if representative.is_active else "deactivated"

    flash(
        f"Field representative {status} successfully.",
        "success"
    )

    return redirect(url_for("field_reps.list_representatives"))


# --------------------------------------------------
# ASSIGN FIELD VISIT
# --------------------------------------------------

@field_reps.route("/assign-visit", methods=["GET", "POST"])
def assign_visit():

    representatives = db.session.scalars(
        select(User)
        .where(
            User.role == "field_rep",
            User.is_active.is_(True)
        )
        .order_by(User.name)
    ).all()

    animals = db.session.scalars(
        select(Animal)
        .where(Animal.is_active.is_(True))
        .order_by(Animal.tag_code)
    ).all()

    if request.method == "POST":

        representative_id = request.form.get("representative_id", "")
        animal_id = request.form.get("animal_id", "")
        purpose = request.form.get("purpose", "").strip()
        visit_date_value = request.form.get("visit_date", "").strip()

        if not representative_id or not animal_id or not purpose:
            flash("Please complete all required fields.", "danger")
            return redirect(url_for("field_reps.assign_visit"))

        try:
            representative_id = int(representative_id)
            animal_id = int(animal_id)
        except ValueError:
            flash("Invalid representative or animal selected.", "danger")
            return redirect(url_for("field_reps.assign_visit"))

        representative = db.session.scalar(
            select(User).where(
                User.id == representative_id,
                User.role == "field_rep",
                User.is_active.is_(True)
            )
        )

        animal = db.session.scalar(
            select(Animal).where(
                Animal.id == animal_id,
                Animal.is_active.is_(True)
            )
        )

        if not representative or not animal:
            flash("Invalid representative or animal.", "danger")
            return redirect(url_for("field_reps.assign_visit"))

        if visit_date_value:
            try:
                visit_date = datetime.strptime(
                    visit_date_value,
                    "%Y-%m-%dT%H:%M"
                )
            except ValueError:
                flash("Invalid visit date.", "danger")
                return redirect(url_for("field_reps.assign_visit"))
        else:
            visit_date = datetime.utcnow()

        visit = FieldVisit(
            representative_id=representative.id,
            animal_id=animal.id,
            owner_id=animal.owner_id,
            visit_date=visit_date,
            purpose=purpose,
            status="pending"
        )

        db.session.add(visit)
        db.session.commit()

        flash("Field visit assigned successfully.", "success")

        return redirect(url_for("field_reps.list_representatives"))

    return render_template(
        "field_reps/assign_visit.html",
        representatives=representatives,
        animals=animals
    )
