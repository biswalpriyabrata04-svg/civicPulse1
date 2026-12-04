import secrets
from functools import wraps

from flask import abort, flash, g, redirect, request, session, url_for

from .db import query


def csrf_token():
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def csrf_protect():
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        expected = session.get("_csrf_token")
        supplied = request.form.get("_csrf") or request.headers.get("X-CSRF-Token")
        if (
            not expected
            or not supplied
            or not secrets.compare_digest(expected, supplied)
        ):
            abort(
                400,
                description="Your form session expired. Refresh the page and try again.",
            )


def load_user():
    user_id = session.get("user_id")
    g.user = None
    if user_id:
        g.user = query(
            "SELECT id, name, email, role, created_at FROM users WHERE id = ?",
            (user_id,),
            one=True,
        )
        if g.user is None:
            session.pop("user_id", None)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Please sign in to continue.", "info")
            return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("auth.login", next=request.path))
        if g.user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def safe_next(target, fallback):
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return fallback
