import sqlite3
from datetime import datetime

import click
from flask import current_app
from flask import g

from .attachments import allowed_file, save_attachment, MAX_SIZE


def get_db():
    """Connect to the application's configured database. The connection
    is unique for each request and will be reused if this is called
    again.
    """
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"], detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row

    return g.db


def close_db(e=None):
    """If this request connected to the database, close the
    connection.
    """
    db = g.pop("db", None)

    if db is not None:
        db.close()


def init_db():
    """Clear existing data and create new tables."""
    db = get_db()

    with current_app.open_resource("schema.sql") as f:
        db.executescript(f.read().decode("utf8"))


@click.command("init-db")
def init_db_command():
    """Clear existing data and create new tables."""
    init_db()
    click.echo("Initialized the database.")

def init_app(app):
    """Register database functions with the Flask app. This is called by
    the application factory.
    """
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)


def get_attachment(post_id):
    db = get_db()
    cur = db.execute(
        'SELECT * FROM attachment WHERE post_id = ?', (post_id,)
    )
    row = cur.fetchone()
    return row


def add_attachment(post_id, original_name, stored_name, size):
    db = get_db()
    db.execute(
        'INSERT INTO attachment (post_id, original_name, stored_name, size) '
        'VALUES (?, ?, ?, ?)',
        (post_id, original_name, stored_name, size)
    )

    
    db.commit()

def remove_attachment(post_id):
    db = get_db()
    db.execute('DELETE FROM attachment WHERE post_id = ?', (post_id,))
    db.commit()

sqlite3.register_converter("timestamp", lambda v: datetime.fromisoformat(v.decode()))



