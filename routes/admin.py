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
from sqlalchemy import select, func

from extensions import db
from models import (
    User, Animal, Village, HealthReport,
    NotificationCampaign, Alert, Reminder
)
from services.outbreak_service import get_village_outbreak_summary
from services.admin_service import log_admin_activity


admin = Blueprint("admin", __name__, url_prefix="/admin")


# --------------------------------------------------
# ADMIN ACCESS PROTECTION
# --------------------------------------------------

@admin.before_request
@login_required
def protect_admin_routes():
    if current_user.role != "admin":
        abort(403)


# --------------------------------------------------
# ADMIN DASHBOARD
# --------------------------------------------------

@admin.route("/dashboard")
def dashboard():

    stats = {
        "total_owners": db.session.scalar(
            select(func.count(User.id)).where(User.role == "owner")
        ) or 0,

        "total_animals": db.session.scalar(
            select(func.count(Animal.id))
        ) or 0,

        "total_villages": db.session.scalar(
            select(func.count(Village.id))
        ) or 0,

        "total_reports": db.session.scalar(
            select(func.count(HealthReport.id))
        ) or 0,

        "illness_reports": db.session.scalar(
            select(func.count(HealthReport.id)).where(
                HealthReport.report_type == "illness"
            )
        ) or 0
    }

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        user=current_user
    )


# --------------------------------------------------
# OWNER MANAGEMENT
# --------------------------------------------------

@admin.route("/owners")
def owners():

    search = request.args.get("search", "").strip()

    query = select(User).where(User.role == "owner")

    if search:
        query = query.where(
            (User.name.ilike(f"%{search}%")) |
            (User.email.ilike(f"%{search}%")) |
            (User.phone.ilike(f"%{search}%"))
        )

    owners = db.session.scalars(
        query.order_by(User.created_at.desc())
    ).all()

    return render_template(
        "admin/owners.html",
        owners=owners,
        search=search
    )


@admin.route("/owners/<int:owner_id>")
def owner_detail(owner_id):

    owner = db.session.get(User, owner_id)

    if owner is None or owner.role != "owner":
        abort(404)

    animals = db.session.scalars(
        select(Animal)
        .where(Animal.owner_id == owner.id)
        .order_by(Animal.created_at.desc())
    ).all()

    return render_template(
        "admin/owner_detail.html",
        owner=owner,
        animals=animals
    )


@admin.route(
    "/owners/<int:owner_id>/toggle-status",
    methods=["POST"]
)
def toggle_owner_status(owner_id):

    owner = db.session.get(User, owner_id)

    if owner is None or owner.role != "owner":
        abort(404)

    owner.is_active = not owner.is_active

    status = "activated" if owner.is_active else "deactivated"

    log_admin_activity(
        actor_id=current_user.id,
        action=f"Owner {status}",
        target_type="owner",
        target_id=owner.id,
        details=f"Owner account {owner.email} was {status}."
    )

    db.session.commit()

    flash(
        f"Owner account successfully {status}.",
        "success"
    )

    return redirect(url_for("admin.owner_detail", owner_id=owner.id))


@admin.route(
    "/animals/<int:animal_id>/toggle-status",
    methods=["POST"]
)
def toggle_animal_status(animal_id):

    animal = db.session.get(Animal, animal_id)

    if animal is None:
        abort(404)

    animal.is_active = not animal.is_active

    status = "activated" if animal.is_active else "deactivated"

    log_admin_activity(
        actor_id=current_user.id,
        action=f"Animal {status}",
        target_type="animal",
        target_id=animal.id,
        details=f"Animal tag {animal.tag_code} was {status}."
    )

    db.session.commit()

    flash(
        f"Animal {animal.tag_code} successfully {status}.",
        "success"
    )

    return redirect(url_for("animals.list_animals"))


# --------------------------------------------------
# VILLAGE MANAGEMENT
# --------------------------------------------------

@admin.route("/villages")
def villages():

    all_villages = db.session.scalars(
        select(Village).order_by(Village.name)
    ).all()

    village_data = []

    for village in all_villages:

        owner_count = db.session.scalar(
            select(func.count(User.id)).where(
                User.village_id == village.id,
                User.role == "owner"
            )
        ) or 0

        animal_count = db.session.scalar(
            select(func.count(Animal.id)).where(
                Animal.village_id == village.id
            )
        ) or 0

        village_data.append({
            "village": village,
            "owner_count": owner_count,
            "animal_count": animal_count
        })

    return render_template(
        "admin/villages.html",
        village_data=village_data
    )


@admin.route("/villages/add", methods=["GET", "POST"])
def add_village():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        district = request.form.get("district", "").strip()
        state = request.form.get("state", "").strip()

        if not name:
            flash("Village name is required.", "danger")
            return redirect(url_for("admin.add_village"))

        existing = db.session.scalar(
            select(Village).where(
                func.lower(Village.name) == name.lower(),
                func.lower(Village.district) == district.lower()
            )
        )

        if existing:
            flash("This village already exists.", "warning")
            return redirect(url_for("admin.villages"))

        village = Village(
            name=name,
            district=district or None,
            state=state or "Punjab"
        )

        db.session.add(village)

        log_admin_activity(
            actor_id=current_user.id,
            action="Village created",
            target_type="village",
            details=f"Created village: {name}"
        )

        db.session.commit()

        flash("Village added successfully.", "success")
        return redirect(url_for("admin.villages"))

    return render_template(
        "admin/village_form.html",
        village=None
    )


@admin.route(
    "/villages/<int:village_id>/edit",
    methods=["GET", "POST"]
)
def edit_village(village_id):

    village = db.session.get(Village, village_id)

    if village is None:
        abort(404)

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        district = request.form.get("district", "").strip()
        state = request.form.get("state", "").strip()

        if not name:
            flash("Village name is required.", "danger")
            return redirect(
                url_for("admin.edit_village", village_id=village.id)
            )

        existing = db.session.scalar(
            select(Village).where(
                func.lower(Village.name) == name.lower(),
                func.lower(Village.district) == district.lower(),
                Village.id != village.id
            )
        )

        if existing:
            flash("Another village with these details already exists.", "warning")
            return redirect(
                url_for("admin.edit_village", village_id=village.id)
            )

        village.name = name
        village.district = district or None
        village.state = state or "Punjab"

        log_admin_activity(
            actor_id=current_user.id,
            action="Village updated",
            target_type="village",
            target_id=village.id,
            details=f"Updated village: {name}"
        )

        db.session.commit()

        flash("Village updated successfully.", "success")
        return redirect(url_for("admin.villages"))

    return render_template(
        "admin/village_form.html",
        village=village
    )


@admin.route(
    "/villages/<int:village_id>/delete",
    methods=["POST"]
)
def delete_village(village_id):

    village = db.session.get(Village, village_id)

    if village is None:
        abort(404)

    owner_count = db.session.scalar(
        select(func.count(User.id)).where(
            User.village_id == village.id
        )
    ) or 0

    animal_count = db.session.scalar(
        select(func.count(Animal.id)).where(
            Animal.village_id == village.id
        )
    ) or 0

    if owner_count > 0 or animal_count > 0:
        flash(
            "Cannot delete this village because owners or animals are linked to it.",
            "warning"
        )
        return redirect(url_for("admin.villages"))

    village_name = village.name

    log_admin_activity(
        actor_id=current_user.id,
        action="Village deleted",
        target_type="village",
        target_id=village.id,
        details=f"Deleted village: {village_name}"
    )

    db.session.delete(village)
    db.session.commit()

    flash("Village deleted successfully.", "success")
    return redirect(url_for("admin.villages"))


# --------------------------------------------------
# OUTBREAK SURVEILLANCE
# --------------------------------------------------

@admin.route("/outbreaks")
def outbreak_dashboard():

    days = request.args.get("days", 7, type=int)

    if days not in (7, 14, 30):
        days = 7

    summary = get_village_outbreak_summary(days=days)

    return render_template(
        "admin/outbreak_dashboard.html",
        summary=summary
    )


# --------------------------------------------------
# ADMIN NOTIFICATION CENTRE
# --------------------------------------------------

@admin.route("/notifications", methods=["GET", "POST"])
def notifications():

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        message = request.form.get("message", "").strip()
        target_type = request.form.get("target_type", "all")
        severity = request.form.get("severity", "info")
        village_id = request.form.get("village_id", type=int)

        if not title or not message:
            flash("Title and message are required.", "danger")
            return redirect(url_for("admin.notifications"))

        if target_type not in ("all", "village"):
            flash("Invalid notification target.", "danger")
            return redirect(url_for("admin.notifications"))

        if severity not in ("info", "warning", "critical"):
            flash("Invalid notification severity.", "danger")
            return redirect(url_for("admin.notifications"))

        village = None

        if target_type == "village":
            village = db.session.get(Village, village_id) if village_id else None

            if not village:
                flash("Please select a valid village.", "danger")
                return redirect(url_for("admin.notifications"))

        owner_query = select(User).where(
            User.role == "owner",
            User.is_active.is_(True)
        )

        if target_type == "village":
            owner_query = owner_query.where(
                User.village_id == village.id
            )

        recipients = db.session.scalars(owner_query).all()

        if not recipients:
            flash("No active owners found for this notification.", "warning")
            return redirect(url_for("admin.notifications"))

        campaign = NotificationCampaign(
            created_by_id=current_user.id,
            title=title,
            message=message,
            target_type=target_type,
            village_id=village.id if village else None,
            severity=severity,
            recipient_count=len(recipients)
        )

        db.session.add(campaign)
        db.session.flush()

        for owner in recipients:
            alert = Alert(
                owner_id=owner.id,
                campaign_id=campaign.id,
                alert_type="admin_notification",
                title=title,
                message=message,
                severity=severity
            )
            db.session.add(alert)

        log_admin_activity(
            actor_id=current_user.id,
            action="Notification campaign sent",
            target_type="notification_campaign",
            target_id=campaign.id,
            details=f"Sent to {len(recipients)} owners. Target: {target_type}."
        )

        db.session.commit()

        flash(
            f"Notification successfully sent to {len(recipients)} owners.",
            "success"
        )

        return redirect(url_for("admin.notifications"))

    campaigns = db.session.scalars(
        select(NotificationCampaign)
        .order_by(NotificationCampaign.created_at.desc())
    ).all()

    villages = db.session.scalars(
        select(Village).order_by(Village.name)
    ).all()

    return render_template(
        "admin/notifications.html",
        campaigns=campaigns,
        villages=villages
    )



# --------------------------------------------------
# ADMIN REMINDER MANAGEMENT
# --------------------------------------------------

@admin.route("/reminders", methods=["GET", "POST"])
def manage_reminders():

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        reminder_type = request.form.get("reminder_type", "general")
        target_type = request.form.get("target_type", "all")
        village_id = request.form.get("village_id", type=int)
        owner_id = request.form.get("owner_id", type=int)
        due_date_text = request.form.get("due_date", "").strip()

        if not title or not due_date_text:
            flash("Title and due date are required.", "danger")
            return redirect(url_for("admin.manage_reminders"))

        try:
            due_date = datetime.strptime(
                due_date_text, "%Y-%m-%dT%H:%M"
            )
        except ValueError:
            flash("Please enter a valid due date.", "danger")
            return redirect(url_for("admin.manage_reminders"))

        if due_date <= datetime.now():
            flash("Due date must be in the future.", "danger")
            return redirect(url_for("admin.manage_reminders"))

        recipients = []

        if target_type == "all":
            recipients = db.session.scalars(
                select(User).where(
                    User.role == "owner",
                    User.is_active.is_(True)
                )
            ).all()

        elif target_type == "village":
            village = db.session.get(Village, village_id) if village_id else None

            if not village:
                flash("Please select a valid village.", "danger")
                return redirect(url_for("admin.manage_reminders"))

            recipients = db.session.scalars(
                select(User).where(
                    User.role == "owner",
                    User.is_active.is_(True),
                    User.village_id == village.id
                )
            ).all()

        elif target_type == "owner":
            owner = db.session.get(User, owner_id) if owner_id else None

            if not owner or owner.role != "owner" or not owner.is_active:
                flash("Please select a valid active owner.", "danger")
                return redirect(url_for("admin.manage_reminders"))

            recipients = [owner]

        else:
            flash("Invalid reminder target.", "danger")
            return redirect(url_for("admin.manage_reminders"))

        if not recipients:
            flash("No active owners found for this target.", "warning")
            return redirect(url_for("admin.manage_reminders"))

        for owner in recipients:
            reminder = Reminder(
                owner_id=owner.id,
                created_by_id=current_user.id,
                title=title,
                description=description,
                reminder_type=reminder_type,
                due_date=due_date,
                is_completed=False
            )
            db.session.add(reminder)

        log_admin_activity(
            actor_id=current_user.id,
            action="Admin created reminders",
            target_type="reminder",
            details=f"{title} - sent to {len(recipients)} owners"
        )

        db.session.commit()

        flash(
            f"Reminder successfully assigned to {len(recipients)} owners.",
            "success"
        )

        return redirect(url_for("admin.manage_reminders"))

    reminders = db.session.scalars(
        select(Reminder).order_by(Reminder.due_date.desc())
    ).all()

    owners = db.session.scalars(
        select(User).where(
            User.role == "owner",
            User.is_active.is_(True)
        ).order_by(User.name)
    ).all()

    villages = db.session.scalars(
        select(Village).order_by(Village.name)
    ).all()

    total = len(reminders)
    completed = sum(1 for r in reminders if r.is_completed)
    pending = total - completed
    overdue = sum(
        1 for r in reminders
        if not r.is_completed and r.due_date < datetime.now()
    )

    stats = {
        "total": total,
        "completed": completed,
        "pending": pending,
        "overdue": overdue
    }

    return render_template(
    "admin/reminders.html",
    reminders=reminders,
    owners=owners,
    villages=villages,
    stats=stats,
    now=datetime.now()
)
