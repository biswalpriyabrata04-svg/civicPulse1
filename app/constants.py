CATEGORIES = [
    {
        "slug": "roads",
        "label": "Roads & Potholes",
        "blurb": "Cracked roads, potholes and broken footpaths",
    },
    {
        "slug": "lighting",
        "label": "Street Lighting",
        "blurb": "Dark streets, faulty or damaged streetlights",
    },
    {
        "slug": "garbage",
        "label": "Garbage & Sanitation",
        "blurb": "Uncollected waste, illegal dumping, dirty public spaces",
    },
    {
        "slug": "water",
        "label": "Water Supply",
        "blurb": "Leaks, low pressure and contaminated supply",
    },
    {
        "slug": "drainage",
        "label": "Drainage & Sewage",
        "blurb": "Blocked drains, waterlogging and sewage overflow",
    },
    {
        "slug": "safety",
        "label": "Public Safety",
        "blurb": "Dangerous structures, open manholes and unsafe zones",
    },
    {
        "slug": "parks",
        "label": "Parks & Trees",
        "blurb": "Damaged parks, fallen trees and green space upkeep",
    },
    {
        "slug": "other",
        "label": "Other",
        "blurb": "Anything else that needs the city's attention",
    },
]

CATEGORY_MAP = {item["slug"]: item for item in CATEGORIES}
CATEGORY_SLUGS = [item["slug"] for item in CATEGORIES]

CATEGORY_ICONS = {
    "roads": "road",
    "lighting": "bulb",
    "garbage": "trash",
    "water": "droplet",
    "drainage": "waves",
    "safety": "alert-triangle",
    "parks": "tree",
    "other": "plus-circle",
}

STATUS_META = {
    "open": {"label": "Open", "hint": "Waiting for action"},
    "in_progress": {"label": "In progress", "hint": "Team assigned"},
    "resolved": {"label": "Resolved", "hint": "Fixed and verified"},
    "rejected": {"label": "Rejected", "hint": "Not actionable"},
}

STATUS_ORDER = ["open", "in_progress", "resolved", "rejected"]

PRIORITY_META = {
    "low": {"label": "Low"},
    "medium": {"label": "Medium"},
    "high": {"label": "High"},
}

PRIORITY_ORDER = ["low", "medium", "high"]

SITE_NAME = "CivicPulse"
AUTHOR_NAME = "Biswal Priyabrata"
AUTHOR_ROLE = "Full-stack developer"
AUTHOR_VILLAGE = "Nahiadia"
AUTHOR_FATHER = "Mrutunjay Biswal"
AUTHOR_MOTHER = "Mansi Biswal"
