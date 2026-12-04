from flask import Blueprint, jsonify, render_template

from .constants import CATEGORIES, CATEGORY_MAP, STATUS_META, STATUS_ORDER
from .db import query

bp = Blueprint("main", __name__)

DONUT_COLORS = {
    "open": "#FBBF24",
    "in_progress": "#38BDF8",
    "resolved": "#34D399",
    "rejected": "#FB7185",
}


def _category_breakdown():
    rows = query("SELECT category, COUNT(*) AS total FROM issues GROUP BY category")
    counts = {row["category"]: row["total"] for row in rows}
    items = []
    for category in CATEGORIES:
        items.append(
            {
                **category,
                "count": counts.get(category["slug"], 0),
            }
        )
    return items


def _headline_stats():
    totals = query(
        """SELECT COUNT(*) AS total,
                  COALESCE(SUM(status = 'resolved'), 0) AS resolved,
                  COALESCE(SUM(status IN ('open', 'in_progress')), 0) AS active
           FROM issues""",
        one=True,
    )
    citizens = query(
        "SELECT COUNT(*) AS c FROM users WHERE role = 'citizen'", one=True
    )["c"]
    areas = query("SELECT COUNT(DISTINCT area) AS c FROM issues", one=True)["c"]
    latency = query(
        """SELECT AVG(julianday(l.created_at) - julianday(i.created_at)) AS avg_days
           FROM status_logs l JOIN issues i ON i.id = l.issue_id
           WHERE l.new_status = 'resolved'""",
        one=True,
    )["avg_days"]

    total = totals["total"]
    resolved = totals["resolved"]
    return {
        "total": total,
        "resolved": resolved,
        "active": totals["active"],
        "citizens": citizens,
        "areas": areas,
        "resolution_rate": round(resolved / total * 100) if total else 0,
        "avg_days": round(latency, 1) if latency else 0,
    }


@bp.route("/")
def index():
    stats = _headline_stats()
    feed = query(
        """SELECT i.*,
                  (SELECT COUNT(*) FROM votes v WHERE v.issue_id = i.id) AS vote_count
           FROM issues i
           WHERE i.status IN ('open', 'in_progress')
           ORDER BY i.created_at DESC
           LIMIT 3"""
    )
    fixed = query(
        """SELECT i.*, u.name AS author_name,
                  (SELECT COUNT(*) FROM votes v WHERE v.issue_id = i.id) AS vote_count
           FROM issues i JOIN users u ON u.id = i.user_id
           WHERE i.status = 'resolved'
           ORDER BY i.updated_at DESC
           LIMIT 3"""
    )
    recent_users = query(
        "SELECT name FROM users WHERE role = 'citizen' ORDER BY created_at DESC LIMIT 4"
    )
    return render_template(
        "index.html",
        stats=stats,
        feed=feed,
        fixed=fixed,
        recent_users=recent_users,
        category_breakdown=_category_breakdown(),
    )


@bp.route("/insights")
def dashboard():
    stats = _headline_stats()
    support_total = query("SELECT COUNT(*) AS c FROM votes", one=True)["c"]
    contributors = query(
        "SELECT COUNT(DISTINCT user_id) AS c FROM issues", one=True
    )["c"]

    by_category = _category_breakdown()
    peak = max([item["count"] for item in by_category], default=0) or 1
    for item in by_category:
        item["pct"] = round(item["count"] / peak * 100)
    by_category.sort(key=lambda item: item["count"], reverse=True)

    status_rows = query(
        "SELECT status, COUNT(*) AS total FROM issues GROUP BY status"
    )
    status_counts = {row["status"]: row["total"] for row in status_rows}
    total = stats["total"] or 1
    legend = []
    segments = []
    start = 0.0
    for status in STATUS_ORDER:
        count = status_counts.get(status, 0)
        pct = count / total * 100
        legend.append(
            {
                "status": status,
                "label": STATUS_META[status]["label"],
                "count": count,
                "pct": round(pct),
                "color": DONUT_COLORS[status],
            }
        )
        if count:
            segments.append(
                f"{DONUT_COLORS[status]} {start:.2f}% {start + pct:.2f}%"
            )
            start += pct
    donut_css = ", ".join(segments) if segments else "var(--surface-3) 0% 100%"

    top_areas = query(
        """SELECT area, COUNT(*) AS total FROM issues
           GROUP BY area ORDER BY total DESC, area ASC LIMIT 5"""
    )
    area_peak = max([row["total"] for row in top_areas], default=0) or 1
    top_areas = [
        {**dict(row), "pct": round(row["total"] / area_peak * 100)}
        for row in top_areas
    ]

    top_contributors = query(
        """SELECT u.id, u.name, COUNT(i.id) AS reports,
                  (SELECT COUNT(*) FROM votes v
                     JOIN issues i2 ON i2.id = v.issue_id
                   WHERE i2.user_id = u.id) AS supports
           FROM users u JOIN issues i ON i.user_id = u.id
           WHERE u.role = 'citizen'
           GROUP BY u.id
           ORDER BY reports DESC, supports DESC
           LIMIT 5"""
    )

    activity = query(
        """SELECT l.new_status, l.note, l.created_at, i.id AS issue_id, i.title,
                  u.name AS actor
           FROM status_logs l
           JOIN issues i ON i.id = l.issue_id
           LEFT JOIN users u ON u.id = l.changed_by
           ORDER BY l.created_at DESC
           LIMIT 8"""
    )

    return render_template(
        "insights.html",
        stats=stats,
        support_total=support_total,
        contributors=contributors,
        by_category=by_category,
        legend=legend,
        donut_css=donut_css,
        top_areas=top_areas,
        top_contributors=top_contributors,
        activity=activity,
    )


@bp.route("/healthz")
def health():
    return jsonify({"status": "ok", "app": "CivicPulse"})
