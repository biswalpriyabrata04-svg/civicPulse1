import os
from datetime import datetime, timedelta

from flask import Flask, render_template

from .constants import (
    AUTHOR_FATHER,
    AUTHOR_MOTHER,
    AUTHOR_NAME,
    AUTHOR_ROLE,
    AUTHOR_VILLAGE,
    CATEGORIES,
    CATEGORY_ICONS,
    CATEGORY_MAP,
    PRIORITY_META,
    PRIORITY_ORDER,
    SITE_NAME,
    STATUS_META,
    STATUS_ORDER,
)
from .db import init_app as init_database
from .helpers import initials, nicedate, timeago
from .security import csrf_protect, csrf_token, load_user

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def create_app(test_config=None):
    app = Flask(
        __name__,
        template_folder=os.path.join(ROOT, "templates"),
        static_folder=os.path.join(ROOT, "static"),
    )

    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret-change-me-before-deploy"),
        DATABASE=os.environ.get(
            "DATABASE_PATH", os.path.join(ROOT, "data", "civicpulse.db")
        ),
        UPLOAD_FOLDER=os.environ.get(
            "UPLOAD_FOLDER", os.path.join(ROOT, "static", "uploads")
        ),
        SCHEMA_PATH=os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql"),
        MAX_CONTENT_LENGTH=8 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "0") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(days=14),
        JSON_SORT_KEYS=False,
    )

    if test_config:
        app.config.update(test_config)

    os.makedirs(os.path.dirname(app.config["DATABASE"]) or ".", exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    init_database(app)

    from . import auth, issues, main

    app.register_blueprint(main.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(issues.bp)

    app.before_request(load_user)
    app.before_request(csrf_protect)

    app.jinja_env.filters["timeago"] = timeago
    app.jinja_env.filters["nicedate"] = nicedate
    app.jinja_env.globals.update(
        categories=CATEGORIES,
        cat_map=CATEGORY_MAP,
        cat_icons=CATEGORY_ICONS,
        status_meta=STATUS_META,
        status_order=STATUS_ORDER,
        priority_meta=PRIORITY_META,
        priority_order=PRIORITY_ORDER,
        csrf_token=csrf_token,
        initials=initials,
        site_name=SITE_NAME,
        author_name=AUTHOR_NAME,
        author_role=AUTHOR_ROLE,
        author_village=AUTHOR_VILLAGE,
        author_father=AUTHOR_FATHER,
        author_mother=AUTHOR_MOTHER,
        current_year=datetime.now().year,
    )

    @app.after_request
    def security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(413)
    @app.errorhandler(500)
    def handle_error(error):
        code = getattr(error, "code", 500)
        messages = {
            400: ("Bad request", "Something about that request wasn't right. Go back and try again."),
            403: ("Access denied", "You don't have permission to open this page."),
            404: ("Page not found", "That page has moved, or it never existed. Let's get you back on track."),
            413: ("File too large", "Photos must be 8 MB or smaller. Try a smaller image."),
            500: ("Something broke", "An unexpected error occurred on our side. Please try again."),
        }
        title, message = messages.get(code, messages[500])
        if code == 400:
            description = getattr(error, "description", None)
            if description and description != error.name:
                message = description
        return (
            render_template(
                "errors.html", code=code, title=title, message=message
            ),
            code,
        )

    return app
