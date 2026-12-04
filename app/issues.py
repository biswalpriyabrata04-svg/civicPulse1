import math
import os

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

from .constants import CATEGORY_SLUGS, PRIORITY_ORDER, STATUS_META
from .db import execute, query
from .helpers import save_upload
from .security import admin_required, login_required, safe_next

bp = Blueprint("issues", __name__, url_prefix="/issues")

PER_PAGE = 9

SORTS = {
    "new": "i.created_at DESC",
    "old": "i.created_at ASC",
    "top": "vote_count DESC, i.created_at DESC",
    "discussed": "comment_count DESC, i.created_at DESC",
}


def _remove_upload(relative_path):
    if not relative_path or not relative_path.startswith("uploads/"):
        return
    path = os.path.join(
        current_app.config["UPLOAD_FOLDER"], os.path.basename(relative_path)
    )
    try:
        os.remove(path)
    except OSError:
        pass


@bp.route("/", strict_slashes=False)
def index():
    search = request.args.get("q", "").strip()[:120]
    category = request.args.get("category", "")
    status = request.args.get("status", "")
    sort = request.args.get("sort", "new")
    if category not in CATEGORY_SLUGS:
        category = ""
    if status not in STATUS_META:
        status = ""
    if sort not in SORTS:
        sort = "new"

    try:
        page = max(1, int(request.args.get("page", 1)))
    except (TypeError, ValueError):
        page = 1

    where = ["1 = 1"]
    params = []
    if search:
        where.append("(i.title LIKE ? OR i.description LIKE ? OR i.area LIKE ?)")
        params.extend([f"%{search}%"] * 3)
    if category:
        where.append("i.category = ?")
        params.append(category)
    if status:
        where.append("i.status = ?")
        params.append(status)
    clause = " AND ".join(where)

    total = query(
        f"SELECT COUNT(*) AS c FROM issues i WHERE {clause}", params, one=True
    )["c"]
    pages = max(1, math.ceil(total / PER_PAGE))
    page = min(page, pages)
    offset = (page - 1) * PER_PAGE

    rows = query(
        f"""SELECT i.*, u.name AS author_name,
                   (SELECT COUNT(*) FROM votes v WHERE v.issue_id = i.id) AS vote_count,
                   (SELECT COUNT(*) FROM comments c WHERE c.issue_id = i.id) AS comment_count
            FROM issues i JOIN users u ON u.id = i.user_id
            WHERE {clause}
            ORDER BY {SORTS[sort]}
            LIMIT ? OFFSET ?""",
        [*params, PER_PAGE, offset],
    )

    filters = {}
    if search:
        filters["q"] = search
    if category:
        filters["category"] = category
    if status:
        filters["status"] = status
    if sort != "new":
        filters["sort"] = sort

    pagination = {
        "page": page,
        "pages": pages,
        "total": total,
        "start": offset + 1 if total else 0,
        "end": min(offset + PER_PAGE, total),
        "window": list(range(max(1, page - 2), min(pages, page + 2) + 1)),
    }

    return render_template(
        "issues/index.html",
        issues=rows,
        pagination=pagination,
        filters=filters,
        search=search,
        active_category=category,
        active_status=status,
        sort=sort,
    )


@bp.route("/new", methods=["GET", "POST"])
@login_required
def new():
    form = {
        "title": "",
        "description": "",
        "category": "",
        "area": "",
        "priority": "medium",
    }
    errors = {}

    if request.method == "POST":
        form = {
            "title": request.form.get("title", "").strip(),
            "description": request.form.get("description", "").strip(),
            "category": request.form.get("category", "").strip(),
            "area": request.form.get("area", "").strip(),
            "priority": request.form.get("priority", "medium").strip(),
        }

        if not 6 <= len(form["title"]) <= 120:
            errors["title"] = "Give the report a clear title (6–120 characters)."
        if not 20 <= len(form["description"]) <= 2000:
            errors["description"] = "Describe the problem in 20–2000 characters."
        if form["category"] not in CATEGORY_SLUGS:
            errors["category"] = "Pick a category for this report."
        if not 2 <= len(form["area"]) <= 80:
            errors["area"] = "Add the locality or landmark (2–80 characters)."
        if form["priority"] not in PRIORITY_ORDER:
            errors["priority"] = "Choose a priority level."

        image_path = None
        if not errors:
            image_path, image_error = save_upload(request.files.get("photo"))
            if image_error:
                errors["photo"] = image_error

        if not errors:
            issue_id = execute(
                """INSERT INTO issues
                   (user_id, title, description, category, area, priority, image)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    g.user["id"],
                    form["title"],
                    form["description"],
                    form["category"],
                    form["area"],
                    form["priority"],
                    image_path,
                ),
            )
            flash(
                "Report published. Neighbours can now support and follow it.",
                "success",
            )
            return redirect(url_for("issues.detail", issue_id=issue_id))

    return render_template("issues/form.html", form=form, errors=errors)


@bp.route("/<int:issue_id>/edit", methods=["GET", "POST"])
@login_required
def edit(issue_id):
    issue = query("SELECT * FROM issues WHERE id = ?", (issue_id,), one=True)
    if issue is None:
        abort(404)
    if issue["user_id"] != g.user["id"] and g.user["role"] != "admin":
        abort(403)

    form = {
        "title": issue["title"],
        "description": issue["description"],
        "category": issue["category"],
        "area": issue["area"],
        "priority": issue["priority"],
    }
    errors = {}

    if request.method == "POST":
        form = {
            "title": request.form.get("title", "").strip(),
            "description": request.form.get("description", "").strip(),
            "category": request.form.get("category", "").strip(),
            "area": request.form.get("area", "").strip(),
            "priority": request.form.get("priority", "medium").strip(),
        }

        if not 6 <= len(form["title"]) <= 120:
            errors["title"] = "Give the report a clear title (6–120 characters)."
        if not 20 <= len(form["description"]) <= 2000:
            errors["description"] = "Describe the problem in 20–2000 characters."
        if form["category"] not in CATEGORY_SLUGS:
            errors["category"] = "Pick a category for this report."
        if not 2 <= len(form["area"]) <= 80:
            errors["area"] = "Add the locality or landmark (2–80 characters)."
        if form["priority"] not in PRIORITY_ORDER:
            errors["priority"] = "Choose a priority level."

        if not errors:
            image_path = issue["image"]
            uploaded, image_error = save_upload(request.files.get("photo"))
            if image_error:
                errors["photo"] = image_error
            elif uploaded:
                _remove_upload(issue["image"])
                image_path = uploaded
            elif request.form.get("remove_photo") == "1":
                _remove_upload(issue["image"])
                image_path = None

        if not errors:
            execute(
                """UPDATE issues
                   SET title = ?, description = ?, category = ?, area = ?,
                       priority = ?, image = ?,
                       updated_at = strftime('%Y-%m-%d %H:%M:%S', 'now')
                   WHERE id = ?""",
                (
                    form["title"],
                    form["description"],
                    form["category"],
                    form["area"],
                    form["priority"],
                    image_path,
                    issue_id,
                ),
            )
            flash("Report updated. The public page now shows your changes.", "success")
            return redirect(url_for("issues.detail", issue_id=issue_id))

    return render_template(
        "issues/form.html", form=form, errors=errors, issue=issue
    )


@bp.route("/<int:issue_id>")
def detail(issue_id):
    issue = query(
        """SELECT i.*, u.name AS author_name, u.created_at AS author_since,
                  (SELECT COUNT(*) FROM votes v WHERE v.issue_id = i.id) AS vote_count,
                  (SELECT COUNT(*) FROM comments c WHERE c.issue_id = i.id) AS comment_count
           FROM issues i JOIN users u ON u.id = i.user_id
           WHERE i.id = ?""",
        (issue_id,),
        one=True,
    )
    if issue is None:
        abort(404)

    supported = False
    if g.user:
        supported = bool(
            query(
                "SELECT 1 FROM votes WHERE issue_id = ? AND user_id = ?",
                (issue_id, g.user["id"]),
            )
        )

    comments = query(
        """SELECT c.*, u.name AS author_name
           FROM comments c JOIN users u ON u.id = c.user_id
           WHERE c.issue_id = ?
           ORDER BY c.created_at ASC""",
        (issue_id,),
    )

    logs = query(
        """SELECT l.*, u.name AS actor_name
           FROM status_logs l LEFT JOIN users u ON u.id = l.changed_by
           WHERE l.issue_id = ?
           ORDER BY l.created_at ASC""",
        (issue_id,),
    )
    timeline = [
        {
            "new_status": "open",
            "note": f"Report submitted by {issue['author_name']}.",
            "created_at": issue["created_at"],
            "actor_name": issue["author_name"],
        }
    ] + [dict(log) for log in logs]

    related = query(
        """SELECT i.*, u.name AS author_name,
                  (SELECT COUNT(*) FROM votes v WHERE v.issue_id = i.id) AS vote_count,
                  (SELECT COUNT(*) FROM comments c WHERE c.issue_id = i.id) AS comment_count
           FROM issues i JOIN users u ON u.id = i.user_id
           WHERE i.category = ? AND i.id != ?
           ORDER BY i.created_at DESC
           LIMIT 3""",
        (issue["category"], issue_id),
    )

    return render_template(
        "issues/detail.html",
        issue=issue,
        supported=supported,
        comments=comments,
        timeline=timeline,
        related=related,
    )


@bp.route("/<int:issue_id>/support", methods=["POST"])
@login_required
def support(issue_id):
    if query("SELECT 1 FROM issues WHERE id = ?", (issue_id,), one=True) is None:
        abort(404)

    existing = query(
        "SELECT id FROM votes WHERE issue_id = ? AND user_id = ?",
        (issue_id, g.user["id"]),
        one=True,
    )
    if existing:
        execute("DELETE FROM votes WHERE id = ?", (existing["id"],))
        flash("Support withdrawn — you can add it back anytime.", "info")
    else:
        execute(
            "INSERT OR IGNORE INTO votes (issue_id, user_id) VALUES (?, ?)",
            (issue_id, g.user["id"]),
        )
        flash("Support added. Reports with more support get prioritised.", "success")

    return redirect(
        safe_next(
            request.form.get("next"), url_for("issues.detail", issue_id=issue_id)
        )
    )


@bp.route("/<int:issue_id>/comment", methods=["POST"])
@login_required
def comment(issue_id):
    if query("SELECT 1 FROM issues WHERE id = ?", (issue_id,), one=True) is None:
        abort(404)

    body = request.form.get("body", "").strip()
    if not 2 <= len(body) <= 1000:
        flash("Comments need between 2 and 1000 characters.", "error")
    else:
        execute(
            "INSERT INTO comments (issue_id, user_id, body) VALUES (?, ?, ?)",
            (issue_id, g.user["id"], body),
        )
        flash("Comment posted.", "success")

    return redirect(url_for("issues.detail", issue_id=issue_id) + "#discussion")


@bp.route("/<int:issue_id>/status", methods=["POST"])
@admin_required
def update_status(issue_id):
    issue = query("SELECT id, status FROM issues WHERE id = ?", (issue_id,), one=True)
    if issue is None:
        abort(404)

    new_status = request.form.get("status", "")
    note = request.form.get("note", "").strip()[:240]

    if new_status not in STATUS_META:
        flash("Choose a valid status.", "error")
    elif new_status == issue["status"]:
        flash("This report is already in that state.", "info")
    else:
        execute(
            """UPDATE issues
               SET status = ?, updated_at = strftime('%Y-%m-%d %H:%M:%S', 'now')
               WHERE id = ?""",
            (new_status, issue_id),
        )
        execute(
            """INSERT INTO status_logs
               (issue_id, changed_by, old_status, new_status, note)
               VALUES (?, ?, ?, ?, ?)""",
            (
                issue_id,
                g.user["id"],
                issue["status"],
                new_status,
                note or None,
            ),
        )
        flash(
            f"Report moved to “{STATUS_META[new_status]['label']}”. The timeline has been updated.",
            "success",
        )

    return redirect(url_for("issues.detail", issue_id=issue_id))
