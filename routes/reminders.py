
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
from models import Reminder, Animal


reminders = Blueprint(
    "reminders",
    __name__,
    url_prefix="/reminders"
)


# --------------------------------------------------
# LIST REMINDERS
# --------------------------------------------------

@reminders.route("/")
@login_required
def list_reminders():

    query = select(Reminder).order_by(
        Reminder.due_date.asc()
    )

    # Admin can view all reminders.
    # Owners can view only their own reminders.
    if current_user.role != "admin":
        query = query.where(
            Reminder.owner_id == current_user.id
        )

    all_reminders = db.session.scalars(query).all()

    return render_template(
        "reminders/list.html",
        reminders=all_reminders,
        now=datetime.now()
    )


# --------------------------------------------------
# ADD REMINDER
# --------------------------------------------------

@reminders.route("/add", methods=["GET", "POST"])
@login_required
def add_reminder():

    # Only owners can create reminders.
    if current_user.role == "admin":
        abort(403)

    animals = db.session.scalars(
        select(Animal).where(
            Animal.owner_id == current_user.id,
            Animal.is_active.is_(True)
        )
    ).all()

    if request.method == "POST":

        title = request.form.get(
            "title", ""
        ).strip()

        description = request.form.get(
            "description", ""
        ).strip()

        reminder_type = request.form.get(
            "reminder_type", "general"
        ).strip()

        due_date_value = request.form.get(
            "due_date", ""
        ).strip()

        animal_id = request.form.get(
            "animal_id", ""
        ).strip()

        if not title or not due_date_value:
            flash(
                "Title and due date are required.",
                "danger"
            )
            return redirect(url_for("reminders.add_reminder"))

        try:
            due_date = datetime.strptime(
                due_date_value,
                "%Y-%m-%dT%H:%M"
            )

        except ValueError:
            flash(
                "Please enter a valid due date.",
                "danger"
            )
            return redirect(url_for("reminders.add_reminder"))

        animal = None

        if animal_id:

            try:
                animal_id = int(animal_id)
            except ValueError:
                flash("Invalid animal selected.", "danger")
                return redirect(url_for("reminders.add_reminder"))

            animal = db.session.scalar(
                select(Animal).where(
                    Animal.id == animal_id,
                    Animal.owner_id == current_user.id,
                    Animal.is_active.is_(True)
                )
            )

            if not animal:
                flash(
                    "Invalid animal selected.",
                    "danger"
                )
                return redirect(url_for("reminders.add_reminder"))

        reminder = Reminder(
            owner_id=current_user.id,
            animal_id=animal.id if animal else None,
            title=title,
            description=description or None,
            reminder_type=reminder_type or "general",
            due_date=due_date,
            is_completed=False
        )

        db.session.add(reminder)
        db.session.commit()

        flash(
            "Reminder created successfully.",
            "success"
        )

        return redirect(
            url_for("reminders.list_reminders")
        )

    return render_template(
        "reminders/add.html",
        animals=animals
    )


# --------------------------------------------------
# MARK REMINDER AS COMPLETED
# --------------------------------------------------

@reminders.route(
    "/<int:reminder_id>/complete",
    methods=["POST"]
)
@login_required
def complete_reminder(reminder_id):

    # Only owners can complete their reminders.
    if current_user.role == "admin":
        abort(403)

    reminder = db.session.scalar(
        select(Reminder).where(
            Reminder.id == reminder_id,
            Reminder.owner_id == current_user.id
        )
    )

    if not reminder:
        flash(
            "Reminder not found.",
            "danger"
        )
        return redirect(
            url_for("reminders.list_reminders")
        )

    if reminder.is_completed:
        flash(
            "This reminder is already completed.",
            "info"
        )
    else:
        reminder.is_completed = True
        db.session.commit()

        flash(
            "Reminder marked as completed.",
            "success"
        )

    return redirect(
        url_for("reminders.list_reminders")
    )
