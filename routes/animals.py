
import uuid
from datetime import date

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
from models import Animal
from services.qr_service import generate_qr_code


animals = Blueprint(
    "animals",
    __name__,
    url_prefix="/animals"
)


# ADMIN AND OWNER: View animal records
@animals.route("/")
@login_required
def list_animals():

    query = select(Animal)

    if current_user.role == "owner":
        query = query.where(
            Animal.owner_id == current_user.id,
            Animal.is_active.is_(True)
        )

    elif current_user.role != "admin":
        abort(403)

    animal_list = db.session.scalars(
        query.order_by(Animal.created_at.desc())
    ).all()

    return render_template(
        "animals/list.html",
        animals=animal_list,
        is_admin=(current_user.role == "admin")
    )

# OWNER ONLY: Register an animal
@animals.route("/add", methods=["GET", "POST"])
@login_required
def add_animal():

    if current_user.role != "owner":
        abort(403)

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        species = request.form.get("species", "").strip().lower()
        breed = request.form.get("breed", "").strip()
        sex = request.form.get("sex", "").strip().lower()
        dob_value = request.form.get("date_of_birth", "").strip()
        notes = request.form.get("notes", "").strip()

        if species not in ["cattle", "buffalo"]:
            flash("Please select a valid species.", "danger")
            return redirect(url_for("animals.add_animal"))

        if sex not in ["male", "female", "unknown"]:
            flash("Please select a valid sex.", "danger")
            return redirect(url_for("animals.add_animal"))

        dob = None

        if dob_value:
            try:
                dob = date.fromisoformat(dob_value)

                if dob > date.today():
                    flash("Date of birth cannot be in the future.", "danger")
                    return redirect(url_for("animals.add_animal"))

            except ValueError:
                flash("Invalid date of birth.", "danger")
                return redirect(url_for("animals.add_animal"))

        tag_code = None

        for _ in range(5):
            candidate = f"LG-{uuid.uuid4().hex[:10].upper()}"

            existing = db.session.scalar(
                select(Animal).where(
                    Animal.tag_code == candidate
                )
            )

            if not existing:
                tag_code = candidate
                break

        if not tag_code:
            flash("Could not generate a unique tag. Try again.", "danger")
            return redirect(url_for("animals.add_animal"))

        animal = Animal(
            tag_code=tag_code,
            name=name or None,
            species=species,
            breed=breed or None,
            sex=sex,
            date_of_birth=dob,
            owner_id=current_user.id,
            notes=notes or None
        )

        db.session.add(animal)
        db.session.commit()

        flash("Animal registered successfully!", "success")

        return redirect(
            url_for(
                "animals.animal_detail",
                animal_id=animal.id
            )
        )

    return render_template("animals/add.html")


# ADMIN AND OWNER: View animal details
@animals.route("/<int:animal_id>")
@login_required
def animal_detail(animal_id):

    query = select(Animal).where(
        Animal.id == animal_id
    )

    if current_user.role == "owner":
        query = query.where(
            Animal.owner_id == current_user.id
        )

    elif current_user.role != "admin":
        abort(403)

    animal = db.session.scalar(query)

    if not animal:
        flash("Animal not found.", "danger")
        return redirect(url_for("animals.list_animals"))

    qr_code = generate_qr_code(animal.tag_code)

    return render_template(
        "animals/detail.html",
        animal=animal,
        qr_code=qr_code
    )
