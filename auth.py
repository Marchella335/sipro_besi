from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_user, logout_user, login_required

from models import User

bp = Blueprint("auth", __name__)


@bp.route("/")
def index():
    return redirect(url_for("main.dashboard"))


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            flash("Username dan password wajib diisi.", "warning")
            return render_template("login.html"), 400

        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            if not user.aktif:
                flash("Akun Anda nonaktif. Hubungi Admin.", "danger")
                return render_template("login.html"), 403
            login_user(user)
            session.permanent = True  # aktifkan batas waktu sesi 30 menit
            return redirect(url_for("main.dashboard"))

        flash("Username atau password salah", "danger")
        return render_template("login.html"), 401

    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("Anda telah keluar dari sistem.", "info")
    return redirect(url_for("auth.login"))
