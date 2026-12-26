from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from urllib.parse import urljoin, urlparse

from app.auth import auth_bp
from app.auth.forms import LoginForm, RegistrationForm
from app.extensions import db
from app.models import User


def is_safe_next_url(target):
    if not target or "\\" in target or any(character in target for character in "\r\n\t"):
        return False
    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))
    return (
        test_url.scheme in ("http", "https")
        and ref_url.netloc == test_url.netloc
        and test_url.username is None
        and test_url.password is None
    )


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))
    form = LoginForm()
    if form.validate_on_submit():
        identifier = form.identifier.data.strip().lower()
        user = User.query.filter(
            (func.lower(User.username) == identifier)
            | (func.lower(User.email) == identifier)
        ).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            next_page = request.args.get("next")
            if is_safe_next_url(next_page):
                return redirect(next_page)
            return redirect(url_for("main.home"))
        flash("The username or password is incorrect.", "error")
    return render_template("auth/login.html", form=form)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))
    form = RegistrationForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        username = form.username.data.strip().lower()
        if User.query.filter(func.lower(User.username) == username).first():
            form.username.errors.append("That username is already in use.")
            return render_template("auth/register.html", form=form)
        if User.query.filter(func.lower(User.email) == email).first():
            form.email.errors.append("That email is already in use.")
            return render_template("auth/register.html", form=form)
        user = User(username=username, email=email, display_name=form.display_name.data.strip())
        user.set_password(form.password.data)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("That username or email is already in use.", "error")
            return render_template("auth/register.html", form=form)
        login_user(user)
        flash("Welcome to Instagram.", "success")
        return redirect(url_for("main.home"))
    return render_template("auth/register.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
