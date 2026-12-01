from pathlib import Path

from flask import Flask, jsonify, render_template, redirect, url_for
from flask_login import current_user
from dotenv import load_dotenv

from config import Config
from extensions import db, login_manager, migrate, csrf


BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")


def create_app():

    app = Flask(
        __name__,
        instance_relative_config=True
    )

    app.config.from_object(Config)

    Path(app.instance_path).mkdir(
        parents=True,
        exist_ok=True
    )

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    # Import models
    from models import (
    User,
    Village,
    Animal,
    HealthReport,
    Alert,
    FieldVisit,
    Reminder
    )

    import click
    from sqlalchemy import select


    @app.cli.command("create-admin")
    def create_admin():

        email = click.prompt("Admin email").strip().lower()
        name = click.prompt("Admin name")
        password = click.prompt("Admin password", hide_input=True)

        existing = db.session.scalar(
            select(User).where(User.role == "admin")
        )

        if existing:
            click.echo("An admin account already exists.")
            return

        if db.session.scalar(
            select(User).where(User.email == email)
        ):
            click.echo("This email is already registered.")
            return

        if len(password) < 8:
            click.echo("Password must have at least 8 characters.")
            return

        admin = User(
            name=name,
            email=email,
            role="admin"
        )

        admin.set_password(password)

        db.session.add(admin)
        db.session.commit()

        click.echo("Admin account created successfully.")
    from routes import register_routes

    register_routes(app)

    # Home route
    @app.route("/")
    def home():
        if current_user.is_authenticated:
            if current_user.role == "admin":
                return redirect(url_for("admin.dashboard"))

            return redirect(url_for("auth.dashboard"))

        return render_template("index.html")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)