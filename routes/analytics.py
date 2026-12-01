
from datetime import datetime, timedelta

from flask import Blueprint, render_template
from flask_login import login_required, current_user
from sqlalchemy import select, func

from extensions import db
from models import Animal, HealthReport, Village

analytics = Blueprint("analytics", __name__, url_prefix="/admin/analytics")


@analytics.before_request
@login_required
def protect():
    if current_user.role != "admin":
        from flask import abort
        abort(403)


@analytics.route("/")
def dashboard():

    total_animals = db.session.scalar(
        select(func.count(Animal.id)).where(Animal.is_active == True)
    ) or 0

    total_villages = db.session.scalar(
        select(func.count(Village.id))
    ) or 0

    total_reports = db.session.scalar(
        select(func.count(HealthReport.id))
    ) or 0

    pending_reports = db.session.scalar(
        select(func.count(HealthReport.id))
        .where(HealthReport.verification_status == "pending")
    ) or 0

    risk_counts = {}
    for level in ["healthy", "low", "medium", "high"]:
        risk_counts[level] = db.session.scalar(
            select(func.count(HealthReport.id))
            .where(func.lower(HealthReport.ai_risk_level) == level)
        ) or 0

    village_stats = db.session.execute(
        select(
            Village.name,
            func.count(HealthReport.id)
        )
        .join(Animal, Animal.village_id == Village.id)
        .join(HealthReport, HealthReport.animal_id == Animal.id)
        .where(HealthReport.report_type == "illness")
        .group_by(Village.id, Village.name)
        .order_by(func.count(HealthReport.id).desc())
    ).all()

    today = datetime.utcnow()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)

    weekly_reports = db.session.scalar(
        select(func.count(HealthReport.id))
        .where(HealthReport.created_at >= week_ago)
    ) or 0

    monthly_reports = db.session.scalar(
        select(func.count(HealthReport.id))
        .where(HealthReport.created_at >= month_ago)
    ) or 0

    return render_template(
        "admin/analytics.html",
        total_animals=total_animals,
        total_villages=total_villages,
        total_reports=total_reports,
        pending_reports=pending_reports,
        risk_counts=risk_counts,
        village_stats=village_stats,
        weekly_reports=weekly_reports,
        monthly_reports=monthly_reports
    )
