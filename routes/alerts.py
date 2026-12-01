
from flask import Blueprint, render_template, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from sqlalchemy import select

from extensions import db
from models import Alert


alerts = Blueprint("alerts", __name__, url_prefix="/alerts")


@alerts.route("/")
@login_required
def list_alerts():

    query = select(Alert).order_by(Alert.created_at.desc())

    # Admin can monitor all platform alerts.
    # Owners can only see their own alerts.
    if current_user.role != "admin":
        query = query.where(Alert.owner_id == current_user.id)

    all_alerts = db.session.scalars(query).all()

    unread_count = sum(
        1 for alert in all_alerts if not alert.is_read
    )

    return render_template(
        "alerts/list.html",
        alerts=all_alerts,
        unread_count=unread_count
    )


@alerts.route("/<int:alert_id>/read", methods=["POST"])
@login_required
def mark_read(alert_id):

    # Only the alert's owner can change its read status.
    if current_user.role == "admin":
        abort(403)

    alert = db.session.scalar(
        select(Alert).where(
            Alert.id == alert_id,
            Alert.owner_id == current_user.id
        )
    )

    if not alert:
        flash("Alert not found.", "danger")
        return redirect(url_for("alerts.list_alerts"))

    alert.is_read = True
    db.session.commit()

    flash("Alert marked as read.", "success")

    return redirect(url_for("alerts.list_alerts"))
