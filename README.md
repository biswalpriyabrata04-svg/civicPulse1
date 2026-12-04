# CivicPulse — report it, track it, fix it

A full-stack civic issue reporting platform built with **Python / Flask / SQLite**.
Citizens report potholes, dark streetlights, garbage, water leaks and more with a photo and an
exact locality; neighbours back the report; the city desk moves it through a public status
timeline until it is fixed.

> **Built by Biswal Priyabrata**
> Full-stack developer · Village Nahiadia
> Son of Mrutunjay Biswal & Mansi Biswal

![CivicPulse home page](docs/home.png)

## Why this project

Most civic complaint systems are black holes. CivicPulse makes the whole loop visible:
**report → support → triage → fix**, with every status change written to a public audit trail.
It is one portable codebase — no external services, no paid APIs — that runs locally in
seconds and deploys to any Python host.

## Screenshots

| Community reports | Live insights |
| --- | --- |
| ![Reports](docs/reports.png) | ![Insights](docs/insights.png) |

| Report detail | Mobile |
| --- | --- |
| ![Detail](docs/detail.png) | ![Home](docs/home.png) |

## Demo accounts

The database seeds itself on first run (13 realistic reports, 8 citizens, votes, comments and
status history).

| Role | Email | Password |
| --- | --- | --- |
| Citizen | `demo@civicpulse.app` | `Demo@1234` |
| City desk (admin) | `admin@civicpulse.app` | `Admin@1234` |

## Features

**For citizens**
- Register / sign in with hashed passwords and server-side sessions
- Publish a report with title, description, category, locality, priority and a photo
- **Edit your own report after publishing** — fix details, swap the photo, or remove it
- Support (upvote) any report; one vote per person, toggleable
- Comment on reports; see a public timeline of every status change
- Personal profile with your reports, supports received and comments

**For the city desk (admin)**
- Update report status: open → in progress → resolved / rejected
- Attach a public note to every status change (appears in the timeline)
- Admin visibility to correct any report

**Discovery & insights**
- Search, filter by category/status, sort by newest, oldest, most supported or most discussed
- Paginated community feed
- Live dashboard: totals, resolution rate, average days to resolve, category bars,
  status donut, top areas, top contributors and a recent-activity feed

**Engineering**
- CSRF protection on every state-changing request (double-submit token)
- Image upload validation by extension **and** magic bytes; 8 MB request cap
- SQL with parameter binding everywhere; WAL mode and foreign keys enabled
- Security headers (`nosniff`, `DENY` framing, referrer policy), HttpOnly session cookie
- Custom 400/403/404/413/500 pages
- Responsive dark UI, hand-built SVG artwork, zero frontend frameworks

## Tech stack

| Layer | Choice |
| --- | --- |
| Language | Python 3.12 |
| Web framework | Flask 3.1 (app factory + blueprints) |
| Database | SQLite (stdlib `sqlite3`, WAL, foreign keys) |
| Templating | Jinja2 |
| Frontend | Hand-written CSS design system + vanilla JS (no build step) |
| Auth | Werkzeug password hashing + signed session cookies |
| Production server | Gunicorn (WSGI) |
| Deployment | Render / Railway / Docker / any VPS |

## Run locally

```bash
git clone <your-repo-url> civicpulse
cd civicpulse

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
python run.py
```

Open **http://127.0.0.1:5000** — the database and demo content are created automatically.

> Gunicorn is Unix-only. On Windows, use `python run.py` for local development; production hosts
> (Render, Railway, Docker) run Linux and use the gunicorn start command.

Optional environment variables (see `.env.example`):

| Variable | Default | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | dev fallback | Session signing key — **set a random value in production** |
| `DATABASE_PATH` | `data/civicpulse.db` | SQLite file location |
| `UPLOAD_FOLDER` | `static/uploads` | Uploaded photo directory |
| `PORT` | `5000` | Local dev server port |
| `FLASK_DEBUG` | off | `1` enables the reloader locally |
| `SESSION_COOKIE_SECURE` | off | `1` marks cookies Secure (use on HTTPS) |

## Project structure

```
civicpulse/
├─ app/
│  ├─ __init__.py      # app factory, config, filters, error handlers
│  ├─ constants.py     # categories, statuses, priorities, author info
│  ├─ db.py            # connection helpers, schema init, seed trigger
│  ├─ schema.sql       # tables, constraints, indexes
│  ├─ seed.py          # realistic demo data + generated SVG artwork
│  ├─ security.py      # CSRF, session user loading, role guards
│  ├─ helpers.py       # upload validation, date/initial filters
│  ├─ main.py          # home, insights dashboard, health check
│  ├─ auth.py          # register, login, logout, profile
│  └─ issues.py        # list, create, detail, edit, support, comment, status
├─ templates/          # Jinja2 templates (base, macros, pages)
├─ static/
│  ├─ css/style.css    # design system and responsive layout
│  ├─ js/main.js       # nav, flash messages, photo preview, reveal animations
│  ├─ img/             # logo, favicon, generated category artwork
│  └─ uploads/         # user photos (created at runtime)
├─ data/               # SQLite database (created at runtime)
├─ docs/               # screenshots used in this README
├─ run.py              # local dev entry point
├─ wsgi.py             # production WSGI entry point
├─ Procfile            # gunicorn start command
├─ render.yaml         # Render blueprint (one-click deploy)
├─ Dockerfile          # slim Python image, non-root user
└─ requirements.txt
```

## Data model

- `users` — name, unique email, password hash, role (`citizen` / `admin`)
- `issues` — author, title, description, category, area, priority, status, photo, timestamps
- `votes` — one row per user per issue (`UNIQUE(issue_id, user_id)`)
- `comments` — discussion under a report
- `status_logs` — who changed the status, from/to, public note

Indexes cover status, category, created time, and per-issue votes/comments/logs.

## Editing after publishing

The report author (or an admin) opens the report and clicks **Edit report**. The same form
returns prefilled with all fields and the current photo. Saving updates the report, refreshes
`updated_at`, and the change is immediately visible on the public page. Photos can be replaced
or removed; the old file is cleaned up from disk.

## Deployment

### Render (recommended, free tier)

1. Push this folder to a GitHub repository.
2. In Render: **New → Blueprint**, pick the repo. `render.yaml` configures everything
   (Python 3.12, build command, gunicorn start command, generated `SECRET_KEY`, `/healthz` check).
3. Click **Apply** — Render builds and gives you a URL like
   `https://civicpulse-xxxx.onrender.com`.

Free instances sleep after inactivity (first request may take ~30 s to wake). The SQLite file
lives on ephemeral disk, so it re-seeds fresh demo data after a redeploy. For durable data,
mount a Render disk at `/opt/render/project/src/data` and set `DATABASE_PATH` to a file inside it.

Manual setup without the blueprint: build `pip install -r requirements.txt`, start
`gunicorn wsgi:app --bind 0.0.0.0:$PORT --workers 1 --threads 8 --timeout 60`, and set
`SECRET_KEY` (`python -c "import secrets; print(secrets.token_hex(32))"`) plus
`SESSION_COOKIE_SECURE=1`.

### Railway

```bash
railway init
railway up
```

Railway reads the `Procfile`. Add `SECRET_KEY` and `SESSION_COOKIE_SECURE=1` in the dashboard,
then generate a public domain from the service settings.

### Docker

```bash
docker build -t civicpulse .
docker run -p 8000:8000 -e SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')" civicpulse
```

Open http://localhost:8000.

### PythonAnywhere / VPS

- PythonAnywhere: create a Flask web app, point the WSGI file at `wsgi.py`, create a virtualenv
  with `requirements.txt`, and set environment variables in the WSGI file. SQLite works on the
  free tier.
- VPS: run gunicorn behind nginx and proxy to `127.0.0.1:8000`; systemd service recommended.

**SQLite + gunicorn note:** the start commands use **one worker with threads** because SQLite
handles concurrent writes best that way. Scale vertically, or move to Postgres for multi-node
deployments.

## Health check

`GET /healthz` returns JSON with status and counts — wired to Render's health check.

## What this project demonstrates (resume highlights)

- Full-stack ownership: schema design, backend routes, server-rendered UI, responsive CSS
- Application security: CSRF, password hashing, upload sniffing, role-based access control
- SQL fluency: joins, correlated subqueries, aggregates, pagination, indexes, transactions
- Product thinking: report lifecycle, public audit trail, live analytics, empty states
- Deployment literacy: WSGI/Gunicorn, environment configuration, containerization, blueprints

## Credits

Designed and built by **Biswal Priyabrata** — full-stack developer, Village Nahiadia,
son of Mrutunjay Biswal & Mansi Biswal.

Demo reports and profiles are fictional seed data. No external services, trackers or paid APIs.
