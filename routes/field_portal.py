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
from models import FieldVisit


field_portal = Blueprint(
    "field_portal",
    __name__,
    url_prefix="/field"
)


# --------------------------------------------------
# FIELD REPRESENTATIVE ACCESS
# --------------------------------------------------

@field_portal.before_request
@login_required
def protect_routes():

    if current_user.role != "field_rep":
        abort(403)


# --------------------------------------------------
# FIELD REPRESENTATIVE DASHBOARD
# --------------------------------------------------

@field_portal.route("/dashboard")
def dashboard():

    visits = db.session.scalars(
        select(FieldVisit)
        .where(FieldVisit.representative_id == current_user.id)
        .order_by(FieldVisit.visit_date.desc())
    ).all()

    total_visits = len(visits)

    completed_visits = sum(
        1 for visit in visits
        if visit.status == "completed"
    )

    pending_visits = sum(
        1 for visit in visits
        if visit.status in ("pending", "in_progress")
    )

    return render_template(
        "field_portal/dashboard.html",
        visits=visits,
        total_visits=total_visits,
        completed_visits=completed_visits,
        pending_visits=pending_visits
    )


# --------------------------------------------------
# OPEN AND SUBMIT VISIT REPORT
# --------------------------------------------------

@field_portal.route("/visit/<int:visit_id>", methods=["GET", "POST"])
def visit_detail(visit_id):

    visit = db.session.scalar(
        select(FieldVisit).where(
            FieldVisit.id == visit_id,
            FieldVisit.representative_id == current_user.id
        )
    )

    if not visit:
        abort(404)

    if request.method == "POST":

        if visit.status == "completed":
            flash("This visit has already been completed.", "warning")
            return redirect(url_for("field_portal.dashboard"))

        observations = request.form.get(
            "observations", ""
        ).strip()

        action_taken = request.form.get(
            "action_taken", ""
        ).strip()

        status = request.form.get("status", "").strip()

        if not observations:
            flash("Please enter your visit observations.", "danger")
            return redirect(
                url_for("field_portal.visit_detail", visit_id=visit.id)
            )

        if status not in ("in_progress", "completed"):
            flash("Please select a valid visit status.", "danger")
            return redirect(
                url_for("field_portal.visit_detail", visit_id=visit.id)
            )

        visit.observations = observations
        visit.action_taken = action_taken or None
        visit.status = status

        db.session.commit()

        if status == "completed":
            flash("Visit report submitted successfully.", "success")
        else:
            flash("Visit report saved successfully.", "success")

        return redirect(url_for("field_portal.dashboard"))

    return render_template(
        "field_portal/visit_detail.html",
        visit=visit
    )