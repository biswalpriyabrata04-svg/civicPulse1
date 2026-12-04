import sqlite3

from flask import current_app, g


def get_db():
    if "db" not in g:
        connection = sqlite3.connect(
            current_app.config["DATABASE"], timeout=15
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        g.db = connection
    return g.db


def close_db(_exception=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def query(sql, params=(), one=False):
    cursor = get_db().execute(sql, params)
    rows = cursor.fetchall()
    cursor.close()
    if one:
        return rows[0] if rows else None
    return rows


def execute(sql, params=()):
    connection = get_db()
    cursor = connection.execute(sql, params)
    connection.commit()
    last_id = cursor.lastrowid
    cursor.close()
    return last_id


def init_db():
    connection = get_db()
    with open(current_app.config["SCHEMA_PATH"], encoding="utf-8") as schema:
        connection.executescript(schema.read())
    connection.commit()


def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()
        from .seed import seed_if_empty

        seed_if_empty()
