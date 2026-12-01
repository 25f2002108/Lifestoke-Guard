
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from flask_login import (
    login_user,
    logout_user,
    login_required,
    current_user
)

from sqlalchemy import select

from extensions import db
from models import User, Village


auth = Blueprint("auth", __name__, url_prefix="/auth")


# --------------------------------------------------
# ROLE-BASED DASHBOARD REDIRECTION
# --------------------------------------------------

def get_dashboard_url(user):

    if user.role == "admin":
        return url_for("admin.dashboard")

    if user.role == "field_rep":
        return url_for("field_portal.dashboard")

    # Existing owners must select their village first.
    if user.role == "owner" and not user.village_id:
        return url_for("auth.complete_profile")

    return url_for("auth.dashboard")


# --------------------------------------------------
# REGISTER
# --------------------------------------------------

@auth.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(get_dashboard_url(current_user))

    villages = db.session.scalars(
        select(Village).order_by(Village.name.asc())
    ).all()

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        village_id = request.form.get("village_id", "").strip()

        if not name or not email or not password or not village_id:
            flash("Please fill in all required fields.", "danger")
            return redirect(url_for("auth.register"))

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("auth.register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
            return redirect(url_for("auth.register"))

        existing_user = db.session.scalar(
            select(User).where(User.email == email)
        )

        if existing_user:
            flash("An account with this email already exists.", "danger")
            return redirect(url_for("auth.register"))

        try:
            selected_village_id = int(village_id)
        except ValueError:
            flash("Please select a valid village.", "danger")
            return redirect(url_for("auth.register"))

        village = db.session.get(Village, selected_village_id)

        if not village:
            flash("Selected village was not found.", "danger")
            return redirect(url_for("auth.register"))

        user = User(
            name=name,
            email=email,
            phone=phone,
            role="owner",
            village_id=village.id
        )

        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        flash("Registration successful. Please log in.", "success")

        return redirect(url_for("auth.login"))

    return render_template(
        "auth/register.html",
        villages=villages
    )


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@auth.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(get_dashboard_url(current_user))

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = db.session.scalar(
            select(User).where(User.email == email)
        )

        if user and user.is_active and user.check_password(password):

            login_user(user)

            flash("Welcome back!", "success")

            return redirect(get_dashboard_url(user))

        flash("Invalid email or password.", "danger")

    return render_template("auth/login.html")


# --------------------------------------------------
# EXISTING OWNERS: COMPLETE PROFILE
# --------------------------------------------------

@auth.route("/complete-profile", methods=["GET", "POST"])
@login_required
def complete_profile():

    if current_user.role != "owner":
        return redirect(get_dashboard_url(current_user))

    if current_user.village_id:
        return redirect(url_for("auth.dashboard"))

    villages = db.session.scalars(
        select(Village).order_by(Village.name.asc())
    ).all()

    if request.method == "POST":

        village_id = request.form.get("village_id", "").strip()

        try:
            selected_village_id = int(village_id)
        except ValueError:
            flash("Please select a valid village.", "danger")
            return redirect(url_for("auth.complete_profile"))

        village = db.session.get(Village, selected_village_id)

        if not village:
            flash("Selected village was not found.", "danger")
            return redirect(url_for("auth.complete_profile"))

        current_user.village_id = village.id
        db.session.commit()

        flash(
            "Your village information has been saved successfully.",
            "success"
        )

        return redirect(url_for("auth.dashboard"))

    return render_template(
        "auth/complete_profile.html",
        villages=villages
    )


# --------------------------------------------------
# OWNER / GENERAL DASHBOARD
# --------------------------------------------------

@auth.route("/dashboard")
@login_required
def dashboard():

    if current_user.role == "admin":
        return redirect(url_for("admin.dashboard"))

    if current_user.role == "field_rep":
        return redirect(url_for("field_portal.dashboard"))

    if current_user.role == "owner" and not current_user.village_id:
        return redirect(url_for("auth.complete_profile"))

    return render_template(
        "auth/dashboard.html",
        user=current_user
    )


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@auth.route("/logout")
@login_required
def logout():

    logout_user()

    flash("You have been logged out.", "success")

    return redirect(url_for("auth.login"))
