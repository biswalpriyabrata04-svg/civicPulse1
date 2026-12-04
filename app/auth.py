import re

from flask import (
    Blueprint,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from .db import execute, query
from .security import login_required, safe_next

bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("main.index"))

    form = {"name": "", "email": ""}
    errors = {}

    if request.method == "POST":
        form = {
            "name": request.form.get("name", "").strip(),
            "email": request.form.get("email", "").strip().lower(),
        }
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        if not 2 <= len(form["name"]) <= 60:
            errors["name"] = "Enter your full name (2–60 characters)."
        if not EMAIL_RE.match(form["email"]):
            errors["email"] = "Enter a valid email address."
        elif query("SELECT 1 FROM users WHERE email = ?", (form["email"],)):
            errors["email"] = "An account with this email already exists."
        if len(password) < 8:
            errors["password"] = "Use at least 8 characters."
        elif not (re.search(r"[A-Za-z]", password) and re.search(r"\d", password)):
            errors["password"] = "Include at least one letter and one number."
        if password != confirm:
            errors["confirm"] = "Passwords do not match."

        if not errors:
            user_id = execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                (form["name"], form["email"], generate_password_hash(password)),
            )
            session.clear()
            session["user_id"] = user_id
            flash(
                f"Welcome to CivicPulse, {form['name'].split()[0]}! Your account is ready.",
                "success",
            )
            return redirect(url_for("issues.index"))

    return render_template("auth/register.html", form=form, errors=errors)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("main.index"))

    next_target = request.values.get("next", "")
    form = {"email": ""}
    error = None

    if request.method == "POST":
        form["email"] = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = query("SELECT * FROM users WHERE email = ?", (form["email"],), one=True)

        if user is None or not check_password_hash(user["password_hash"], password):
            error = "That email and password combination doesn't match our records."
        else:
            session.clear()
            session["user_id"] = user["id"]
            flash(f"Signed in as {user['name']}.", "success")
            return redirect(
                safe_next(next_target, url_for("issues.index"))
            )

    return render_template(
        "auth/login.html", form=form, error=error, next_target=next_target
    )


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("main.index"))


@bp.route("/profile")
@login_required
def profile():
    user_id = g.user["id"]
    mine = query(
        """SELECT i.*, u.name AS author_name,
                  (SELECT COUNT(*) FROM votes v WHERE v.issue_id = i.id) AS vote_count,
                  (SELECT COUNT(*) FROM comments c WHERE c.issue_id = i.id) AS comment_count
           FROM issues i JOIN users u ON u.id = i.user_id
           WHERE i.user_id = ?
           ORDER BY i.created_at DESC""",
        (user_id,),
    )
    supported = query(
        """SELECT i.*, u.name AS author_name, v.created_at AS supported_at
           FROM votes v
           JOIN issues i ON i.id = v.issue_id
           JOIN users u ON u.id = i.user_id
           WHERE v.user_id = ?
           ORDER BY v.created_at DESC""",
        (user_id,),
    )
    supports_received = query(
        """SELECT COUNT(*) AS c FROM votes v
           JOIN issues i ON i.id = v.issue_id
           WHERE i.user_id = ?""",
        (user_id,),
        one=True,
    )["c"]
    comments_made = query(
        "SELECT COUNT(*) AS c FROM comments WHERE user_id = ?",
        (user_id,),
        one=True,
    )["c"]

    return render_template(
        "profile.html",
        mine=mine,
        supported=supported,
        stats={
            "reports": len(mine),
            "supports_received": supports_received,
            "comments": comments_made,
        },
    )
