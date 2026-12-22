from flask import Blueprint
from flask import flash
from flask import g
from flask import redirect
from flask import render_template
from flask import request
from flask import url_for
from .attachments import allowed_file, save_attachment, delete_attachment_file, send_attachment, MAX_SIZE
from .db import get_db, get_attachment, add_attachment, remove_attachment
from werkzeug.exceptions import abort

from .auth import login_required

from .attachments import (
    allowed_file, save_attachment, delete_attachment_file,
    send_attachment, MAX_SIZE
)
from .db import (
    get_db, get_attachment, add_attachment, remove_attachment
)

bp = Blueprint("blog", __name__)


@bp.route('/')
def index():
    db = get_db()
    posts = db.execute(
        'SELECT p.id, title, body, created, author_id, username'
        ' FROM post p JOIN user u ON p.author_id = u.id'
        ' ORDER BY created DESC'
    ).fetchall()
    attachments = {}
    for p in posts:
        attachments[p['id']] = get_attachment(p['id'])
    return render_template('blog/index.html', posts=posts, attachments=attachments)


def get_post(id, check_author=True):
    """Get a post and its author by id.

    Checks that the id exists and optionally that the current user is
    the author.

    :param id: id of post to get
    :param check_author: require the current user to be the author
    :return: the post with author information
    :raise 404: if a post with the given id doesn't exist
    :raise 403: if the current user isn't the author
    """
    post = get_db().execute(
        'SELECT p.id, title, body, created, author_id, username'
        ' FROM post p JOIN user u ON p.author_id = u.id'
        ' WHERE p.id = ?',
        (id,)
    ).fetchone()

    if post is None:
        abort(404, f"Post id {id} doesn't exist.")

    if check_author and post['author_id'] != g.user['id']:
        abort(403)

    return post

@bp.route("/create", methods=("GET", "POST"))
@login_required
def create():
    """Create a new post for the current user."""
    if request.method == 'POST':
            title = request.form['title']
            body = request.form['body']
            error = None

            if not title:
                error = 'Title is required.'

            if error is not None:
                flash(error)
            else:
                db = get_db()
                cur = db.execute(
                    'INSERT INTO post (title, body, author_id) VALUES (?, ?, ?)',
                    (title, body, g.user['id'])
                )
                post_id = cur.lastrowid
                db.commit()

                file = request.files.get('attachment')
                if file and file.filename:
                    if not allowed_file(file.filename):
                        error = 'Разрешены только .txt файлы'
                    else:
                        original_name, stored_name, size = save_attachment(file, post_id)
                        if size > MAX_SIZE:
                            error = 'Файл слишком большой. Лимит - 1 MB'
                        else:
                            add_attachment(post_id, original_name, stored_name, size)

                if error is not None:
                    flash(error)
                else:
                    return redirect(url_for('blog.index'))

    return render_template('blog/create.html')


@bp.route('/<int:id>/update', methods=('GET', 'POST'))
@login_required
def update(id):
    post = get_post(id)

    if post is None:
        abort(404)

    if post['author_id'] != g.user['id']:
        abort(403)

    if request.method == 'POST':
        title = request.form['title']
        body = request.form['body']
        error = None

        if not title:
            error = 'Название не введено'

        if error is not None:
            flash(error)
        else:
            db = get_db()
            db.execute(
                'UPDATE post SET title = ?, body = ? WHERE id = ?',
                (title, body, id)
            )

            file = request.files.get('attachment')
            if file and file.filename:
                if not allowed_file(file.filename):
                    error = 'Разрешены только .txt файлы'
                else:
                    original_name, stored_name, size = save_attachment(file, id)
                    old = get_attachment(id)
                    if old is not None:
                        delete_attachment_file(old['stored_name'])
                        remove_attachment(id)

                    if size > MAX_SIZE:
                        error = 'Файл слишком большой. Лимит - 1 MB'
                    else:
                        add_attachment(id, original_name, stored_name, size)

            db.commit()

            if error is not None:
                flash(error)
            else:
                return redirect(url_for('blog.index'))

    return render_template('blog/update.html', post=post)


@bp.route("/<int:id>/delete", methods=("POST",))
@login_required
def delete(id):
    """Delete a post.

    Ensures that the post exists and that the logged in user is the
    author of the post.
    """
    get_post(id)
    db = get_db()
    db.execute("DELETE FROM post WHERE id = ?", (id,))
    db.commit()
    return redirect(url_for("blog.index"))

@bp.route('/attachment/<int:attachment_id>/download')
def download_attachment(attachment_id):
    db = get_db()
    row = db.execute(
        'SELECT original_name, stored_name FROM attachment WHERE id = ?',
        (attachment_id,)
    ).fetchone()
    if row is None:
        abort(404)
    return send_attachment(row['stored_name'], row['original_name'])

@bp.route('/<int:id>/attachment/delete', methods=('POST',))
@login_required
def delete_attachment(id):
    post = get_post(id)
    if post is None:
        abort(404)

    old = get_attachment(id)
    if old is not None:
        delete_attachment_file(old['stored_name'])
        remove_attachment(id)

    return redirect(url_for('blog.index'))

@bp.route('/<int:id>')
def show(id):
    post = get_post(id)
    if post is None:
        abort(404)
    attachment = get_attachment(id)
    return render_template('blog/post.html', post=post, attachment=attachment)


    
    

