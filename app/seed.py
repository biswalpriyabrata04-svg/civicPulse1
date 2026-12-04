import html
import os
from datetime import datetime, timedelta, timezone

from flask import current_app
from werkzeug.security import generate_password_hash

from .constants import CATEGORY_MAP
from .db import get_db

FMT = "%Y-%m-%d %H:%M:%S"
DEMO_PASSWORD = "Demo@1234"
ADMIN_PASSWORD = "Admin@1234"

USERS = [
    {"key": "admin", "name": "City Administrator", "email": "admin@civicpulse.app", "password": ADMIN_PASSWORD, "role": "admin", "days": 120},
    {"key": "aarav", "name": "Aarav Sharma", "email": "demo@civicpulse.app", "password": DEMO_PASSWORD, "role": "citizen", "days": 118},
    {"key": "meera", "name": "Meera Das", "email": "meera@civicpulse.app", "password": DEMO_PASSWORD, "role": "citizen", "days": 110},
    {"key": "rohan", "name": "Rohan Patnaik", "email": "rohan@civicpulse.app", "password": DEMO_PASSWORD, "role": "citizen", "days": 97},
    {"key": "sneha", "name": "Sneha Mohanty", "email": "sneha@civicpulse.app", "password": DEMO_PASSWORD, "role": "citizen", "days": 85},
    {"key": "vikram", "name": "Vikram Rao", "email": "vikram@civicpulse.app", "password": DEMO_PASSWORD, "role": "citizen", "days": 74},
    {"key": "ananya", "name": "Ananya Behera", "email": "ananya@civicpulse.app", "password": DEMO_PASSWORD, "role": "citizen", "days": 60},
    {"key": "karan", "name": "Karan Gupta", "email": "karan@civicpulse.app", "password": DEMO_PASSWORD, "role": "citizen", "days": 45},
]

ISSUES = [
    {
        "title": "Deep pothole near Patia railway crossing",
        "category": "roads",
        "area": "Patia",
        "priority": "high",
        "status": "in_progress",
        "created": {"days": 6},
        "author": "aarav",
        "image": True,
        "description": (
            "The pothole is roughly two feet wide and sits right in the middle of the lane "
            "leading to the railway crossing. Two-wheelers swerve into oncoming traffic to "
            "avoid it during peak hours, especially after rain.\n\n"
            "It has been growing for weeks and needs a proper patch, not just gravel."
        ),
        "votes": ["meera", "rohan", "sneha", "vikram", "karan"],
        "comments": [
            {"user": "meera", "ago": {"days": 5, "hours": 4}, "body": "Passed by this morning — it is even deeper after the rain. Please prioritise this one."},
            {"user": "rohan", "ago": {"days": 3, "hours": 2}, "body": "An auto tyre burst here yesterday. Someone will get hurt if it stays like this."},
        ],
        "logs": [
            {"old": "open", "new": "in_progress", "note": "Assigned to the zonal road maintenance contractor.", "ago": {"days": 2}},
        ],
    },
    {
        "title": "Streetlights out on Lane 4, Saheed Nagar",
        "category": "lighting",
        "area": "Saheed Nagar",
        "priority": "medium",
        "status": "open",
        "created": {"days": 1, "hours": 3},
        "author": "meera",
        "image": True,
        "description": (
            "The streetlights on Lane 4 have been out for four nights in a row. The stretch "
            "is pitch dark by 7 pm and unsafe for the elderly residents who walk to the "
            "nearby temple.\n\nWires appear exposed at the base of one pole."
        ),
        "votes": ["vikram", "karan", "ananya"],
        "comments": [
            {"user": "vikram", "ago": {"hours": 20}, "body": "Can confirm, completely dark. The pole near house 42 is the bad one."},
        ],
        "logs": [],
    },
    {
        "title": "Garbage piling up behind Jaydev Vihar market",
        "category": "garbage",
        "area": "Jaydev Vihar",
        "priority": "high",
        "status": "resolved",
        "created": {"days": 12},
        "author": "sneha",
        "image": True,
        "description": (
            "Household waste has been dumped behind the market for over a week and stray "
            "animals scatter it across the road. The smell reaches the shops and there is a "
            "risk of dengue as water collects in the plastic.\n\n"
            "Please arrange a pickup and clear the site properly."
        ),
        "votes": ["aarav", "meera", "rohan", "vikram", "karan", "ananya"],
        "comments": [
            {"user": "aarav", "ago": {"days": 9}, "body": "Thank you, the site was cleared this morning."},
            {"user": "sneha", "ago": {"days": 8, "hours": 6}, "body": "Big improvement — please keep a bin there so it does not come back."},
            {"user": "admin", "ago": {"days": 8}, "body": "Sanitation team cleared the spot, disinfected the area and installed a 200L bin."},
        ],
        "logs": [
            {"old": "open", "new": "in_progress", "note": "Sanitation supervisor inspected the site.", "ago": {"days": 10}},
            {"old": "in_progress", "new": "resolved", "note": "Waste cleared, site disinfected, and a new bin installed.", "ago": {"days": 8}},
        ],
    },
    {
        "title": "Water pipeline leak flooding the road at Nayapalli",
        "category": "water",
        "area": "Nayapalli",
        "priority": "high",
        "status": "in_progress",
        "created": {"days": 3},
        "author": "rohan",
        "image": True,
        "description": (
            "A pipeline joint near the Nayapalli water tank has been leaking continuously "
            "for three days. The leaking water has flooded half the road and is eroding the "
            "edge of the pavement.\n\nResidents are also facing low pressure at home."
        ),
        "votes": ["aarav", "meera", "ananya"],
        "comments": [
            {"user": "ananya", "ago": {"days": 1, "hours": 6}, "body": "The leak is wasting thousands of litres every day. Please fix the joint."},
        ],
        "logs": [
            {"old": "open", "new": "in_progress", "note": "Water works team dispatched to repair the joint.", "ago": {"days": 1}},
        ],
    },
    {
        "title": "Blocked drain causes knee-deep waterlogging",
        "category": "drainage",
        "area": "Old Town",
        "priority": "medium",
        "status": "open",
        "created": {"days": 2, "hours": 5},
        "author": "ananya",
        "image": True,
        "description": (
            "After every shower, water stands knee-deep near the Old Town temple lane "
            "because the storm drain is blocked with silt and plastic. Shops have started "
            "placing sandbags at their doors.\n\nThe drain needs desilting before the next rain."
        ),
        "votes": ["karan", "meera"],
        "comments": [
            {"user": "karan", "ago": {"days": 1, "hours": 2}, "body": "Same drain overflowed last monsoon. Desilting is long overdue."},
        ],
        "logs": [],
    },
    {
        "title": "Open manhole next to Saraswati school gate",
        "category": "safety",
        "area": "Unit 8",
        "priority": "high",
        "status": "resolved",
        "created": {"days": 15},
        "author": "aarav",
        "image": True,
        "description": (
            "The manhole cover next to the Saraswati school gate is missing and the opening "
            "is covered only with a loose wooden plank. Hundreds of children pass this spot "
            "twice a day.\n\nA barricade and a replacement cover are urgent."
        ),
        "votes": ["meera", "rohan", "sneha", "vikram", "karan"],
        "comments": [
            {"user": "sneha", "ago": {"days": 12, "hours": 3}, "body": "Huge relief. The new cover has been cemented in place."},
            {"user": "meera", "ago": {"days": 12}, "body": "Thank you for acting so fast — the barricade was up within hours."},
        ],
        "logs": [
            {"old": "open", "new": "in_progress", "note": "Barricade placed and replacement cover ordered.", "ago": {"days": 13}},
            {"old": "in_progress", "new": "resolved", "note": "New manhole cover installed and verified on site.", "ago": {"days": 12}},
        ],
    },
    {
        "title": "Broken swings and benches in Khandagiri park",
        "category": "parks",
        "area": "Khandagiri",
        "priority": "low",
        "status": "open",
        "created": {"days": 4, "hours": 2},
        "author": "sneha",
        "image": True,
        "description": (
            "Three swings in the children's corner of Khandagiri park are broken and two "
            "benches have shattered planks with sharp edges. Kids still play there, so the "
            "damaged equipment should be removed or repaired immediately."
        ),
        "votes": ["meera"],
        "comments": [],
        "logs": [],
    },
    {
        "title": "Pothole cluster on Chandrasekharpur main road",
        "category": "roads",
        "area": "Chandrasekharpur",
        "priority": "high",
        "status": "open",
        "created": {"hours": 7},
        "author": "vikram",
        "image": True,
        "description": (
            "A cluster of eight to ten potholes starts just after the Chandrasekharpur bus "
            "stop and continues for about 200 metres. Autos are refusing this route and cars "
            "crawl in first gear.\n\nIt needs resurfacing, not spot-filling."
        ),
        "votes": ["rohan", "ananya", "karan"],
        "comments": [
            {"user": "aarav", "ago": {"hours": 5}, "body": "The stretch near the taxi stand is the worst. Wheel alignment gets thrown off completely."},
        ],
        "logs": [],
    },
    {
        "title": "Flickering streetlight at Bomikhal square",
        "category": "lighting",
        "area": "Bomikhal",
        "priority": "low",
        "status": "resolved",
        "created": {"days": 9},
        "author": "karan",
        "image": True,
        "description": (
            "One streetlight at Bomikhal square flickers all night and the pole's junction "
            "box makes a buzzing sound. Sometimes the whole row goes dark for minutes. It "
            "feels like a short circuit waiting to happen."
        ),
        "votes": ["rohan", "vikram"],
        "comments": [
            {"user": "rohan", "ago": {"days": 6}, "body": "Reported this earlier too. The buzzing is louder at night."},
        ],
        "logs": [
            {"old": "open", "new": "in_progress", "note": "Electrician assigned to check the junction box.", "ago": {"days": 7}},
            {"old": "in_progress", "new": "resolved", "note": "Junction box replaced and the streetlight is working.", "ago": {"days": 5}},
        ],
    },
    {
        "title": "Overflowing bins at Rasulgarh bus stop",
        "category": "garbage",
        "area": "Rasulgarh",
        "priority": "medium",
        "status": "in_progress",
        "created": {"days": 5},
        "author": "meera",
        "image": True,
        "description": (
            "The two bins at the Rasulgarh bus stop have been overflowing since Sunday. "
            "Waste is spread across the footpath and passengers have to walk on the road. "
            "A second collection round in the afternoon would help."
        ),
        "votes": ["aarav", "sneha"],
        "comments": [
            {"user": "sneha", "ago": {"days": 2}, "body": "Bins are overflowing again this morning."},
        ],
        "logs": [
            {"old": "open", "new": "in_progress", "note": "Extra collection round scheduled for the bus stop.", "ago": {"days": 2}},
        ],
    },
    {
        "title": "Low water pressure in Sundarpada for three days",
        "category": "water",
        "area": "Sundarpada",
        "priority": "medium",
        "status": "open",
        "created": {"days": 1, "hours": 6},
        "author": "ananya",
        "image": True,
        "description": (
            "For the last three days, water in Sundarpada arrives for barely ten minutes in "
            "the morning and the pressure is too low to reach first-floor tanks. Many "
            "households are buying tankers.\n\nPlease check the booster pump."
        ),
        "votes": ["vikram"],
        "comments": [],
        "logs": [],
    },
    {
        "title": "Fallen tree blocking footpath near Master Canteen",
        "category": "parks",
        "area": "Master Canteen",
        "priority": "high",
        "status": "resolved",
        "created": {"days": 8},
        "author": "vikram",
        "image": True,
        "description": (
            "A large tree fell during last night's storm and is blocking the entire footpath "
            "near Master Canteen. Pedestrians, including schoolchildren, are stepping onto "
            "the busy road to get around it.\n\nThe branches need to be cleared and the trunk removed."
        ),
        "votes": ["rohan", "sneha", "karan", "meera"],
        "comments": [
            {"user": "vikram", "ago": {"days": 6}, "body": "Cleared within a day — impressive."},
            {"user": "karan", "ago": {"days": 6}, "body": "Thank you, the footpath is usable again."},
        ],
        "logs": [
            {"old": "open", "new": "in_progress", "note": "Storm response team dispatched.", "ago": {"days": 7}},
            {"old": "in_progress", "new": "resolved", "note": "Tree cleared and footpath swept.", "ago": {"days": 6}},
        ],
    },
    {
        "title": "Stray dog near apartment gate at night",
        "category": "other",
        "area": "Nayapalli",
        "priority": "low",
        "status": "rejected",
        "created": {"days": 7},
        "author": "aarav",
        "image": False,
        "description": (
            "There is a stray dog near our apartment gate that barks at night. Requesting "
            "the municipality to take it away."
        ),
        "votes": [],
        "comments": [
            {"user": "aarav", "ago": {"days": 5}, "body": "Understood, I will contact the veterinary helpline. Thanks for the pointer."},
        ],
        "logs": [
            {
                "old": "open",
                "new": "rejected",
                "note": "Redirected to the civic veterinary helpline (1912). Animal relocation is handled by the veterinary cell, not this portal.",
                "ago": {"days": 6},
            },
        ],
    },
]

ICON_PATHS = {
    "roads": '<path d="M6 21 10 3"/><path d="M18 21 14 3"/><path d="M12 7v2"/><path d="M12 12v2"/><path d="M12 17v2"/>',
    "lighting": '<path d="M9.5 18h5"/><path d="M10.5 21h3"/><path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2V16h5v-1.1c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z"/>',
    "garbage": '<path d="M4 7h16"/><path d="M9 7V4h6v3"/><path d="M6 7l1 14h10l1-14"/><path d="M10 11v6"/><path d="M14 11v6"/>',
    "water": '<path d="M12 3s6 6.4 6 11a6 6 0 0 1-12 0c0-4.6 6-11 6-11z"/>',
    "drainage": '<path d="M2 7c1.5 1.2 3 1.2 4.5 0S9.5 5.8 11 7s3 1.2 4.5 0S18.5 5.8 20 7"/><path d="M2 12c1.5 1.2 3 1.2 4.5 0S9.5 10.8 11 12s3 1.2 4.5 0S18.5 10.8 20 12"/><path d="M2 17c1.5 1.2 3 1.2 4.5 0S9.5 15.8 11 17s3 1.2 4.5 0S18.5 15.8 20 17"/>',
    "safety": '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "parks": '<path d="M12 21v-6"/><path d="M12 3 6.5 12h11L12 3z"/><path d="M12 9l-4.5 7h9L12 9z"/>',
    "other": '<circle cx="12" cy="12" r="9"/><path d="M12 8v8"/><path d="M8 12h8"/>',
}

PALETTE = {
    "roads": ("#123047", "#0B1C2E", "#22D3EE"),
    "lighting": ("#2A1C0B", "#120B06", "#FBBF24"),
    "garbage": ("#0E2A1F", "#07160F", "#34D399"),
    "water": ("#0A2233", "#061018", "#38BDF8"),
    "drainage": ("#1A1330", "#0C0818", "#A78BFA"),
    "safety": ("#2A0F16", "#12070A", "#FB7185"),
    "parks": ("#12301C", "#08150D", "#4ADE80"),
    "other": ("#1B1F2C", "#0B0E15", "#94A3B8"),
}

SVG_TEMPLATE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 675" width="1200" height="675" role="img" aria-label="{label}">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{c1}"/>
      <stop offset="1" stop-color="{c2}"/>
    </linearGradient>
    <radialGradient id="glow" cx="0.8" cy="0.15" r="0.65">
      <stop offset="0" stop-color="{accent}" stop-opacity="0.34"/>
      <stop offset="1" stop-color="{accent}" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="1200" height="675" fill="url(#bg)"/>
  <rect width="1200" height="675" fill="url(#glow)"/>
  <g fill="none" stroke="{accent}" opacity="0.18" stroke-width="2">
    <circle cx="1010" cy="150" r="70"/>
    <circle cx="1010" cy="150" r="130"/>
    <circle cx="1010" cy="150" r="190"/>
    <circle cx="1010" cy="150" r="250"/>
  </g>
  <g transform="translate(96 210) scale(11)" fill="none" stroke="{accent}" stroke-width="1.4"
     stroke-linecap="round" stroke-linejoin="round" opacity="0.95">{icon}</g>
  <text x="96" y="552" font-family="Segoe UI, Arial, sans-serif" font-size="20"
        letter-spacing="7" fill="#9FB3CE" opacity="0.85">CIVICPULSE · COMMUNITY REPORT</text>
  <text x="96" y="608" font-family="Segoe UI, Arial, sans-serif" font-size="40"
        font-weight="600" letter-spacing="1" fill="#EAF2FF">{label}</text>
</svg>
"""


def _stamp(offset):
    moment = datetime.now(timezone.utc) - timedelta(**offset)
    return moment.strftime(FMT)


def _write_placeholders(static_folder):
    img_dir = os.path.join(static_folder, "img")
    os.makedirs(img_dir, exist_ok=True)
    for slug, meta in CATEGORY_MAP.items():
        destination = os.path.join(img_dir, f"cat-{slug}.svg")
        if os.path.exists(destination):
            continue
        c1, c2, accent = PALETTE[slug]
        svg = SVG_TEMPLATE.format(
            label=html.escape(meta["label"].upper()),
            c1=c1,
            c2=c2,
            accent=accent,
            icon=ICON_PATHS[slug],
        )
        with open(destination, "w", encoding="utf-8") as handle:
            handle.write(svg)


def seed_if_empty():
    _write_placeholders(current_app.static_folder)

    connection = get_db()
    connection.execute("BEGIN IMMEDIATE")
    try:
        if connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
            connection.rollback()
            return

        user_ids = {}
        for entry in USERS:
            cursor = connection.execute(
                "INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
                (
                    entry["name"],
                    entry["email"],
                    generate_password_hash(entry["password"]),
                    entry["role"],
                    _stamp({"days": entry["days"]}),
                ),
            )
            user_ids[entry["key"]] = cursor.lastrowid

        admin_id = user_ids["admin"]

        for item in ISSUES:
            created_at = _stamp(item["created"])
            updated_at = created_at
            image = f"img/cat-{item['category']}.svg" if item.get("image") else None

            cursor = connection.execute(
                """INSERT INTO issues
                   (user_id, title, description, category, area, priority, status, image, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_ids[item["author"]],
                    item["title"],
                    item["description"],
                    item["category"],
                    item["area"],
                    item["priority"],
                    item["status"],
                    image,
                    created_at,
                    updated_at,
                ),
            )
            issue_id = cursor.lastrowid

            for vote_key in item.get("votes", []):
                connection.execute(
                    "INSERT OR IGNORE INTO votes (issue_id, user_id, created_at) VALUES (?, ?, ?)",
                    (issue_id, user_ids[vote_key], created_at),
                )

            for comment in item.get("comments", []):
                connection.execute(
                    "INSERT INTO comments (issue_id, user_id, body, created_at) VALUES (?, ?, ?, ?)",
                    (
                        issue_id,
                        user_ids[comment["user"]],
                        comment["body"],
                        _stamp(comment["ago"]),
                    ),
                )

            for log in item.get("logs", []):
                logged_at = _stamp(log["ago"])
                updated_at = max(updated_at, logged_at)
                connection.execute(
                    """INSERT INTO status_logs
                       (issue_id, changed_by, old_status, new_status, note, created_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        issue_id,
                        admin_id,
                        log["old"],
                        log["new"],
                        log.get("note"),
                        logged_at,
                    ),
                )

            connection.execute(
                "UPDATE issues SET updated_at = ? WHERE id = ?", (updated_at, issue_id)
            )

        connection.commit()
    except Exception:
        connection.rollback()
        raise
