import os
import uuid
from flask import current_app, abort, send_from_directory
from werkzeug.utils import secure_filename

ALLOWED_EXT = '.txt'
MAX_SIZE = 1 * 1024 * 1024


def allowed_file(filename):
    if '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext == 'txt'


def save_attachment(file_storage, post_id):
    original_name = secure_filename(file_storage.filename)
    if original_name == '':
        original_name = 'file.txt'
    stored_name = str(uuid.uuid4()) + '.txt'
    upload_folder = current_app.config['UPLOAD_FOLDER']
    path = os.path.join(upload_folder, stored_name)
    file_storage.save(path)
    size = os.path.getsize(path)
    if size > MAX_SIZE:
        os.remove(path)
        abort(413)
    return original_name, stored_name, size


def delete_attachment_file(stored_name):
    upload_folder = current_app.config['UPLOAD_FOLDER']
    path = os.path.join(upload_folder, stored_name)
    if os.path.exists(path):
        os.remove(path)


def send_attachment(stored_name, original_name):
    upload_folder = current_app.config['UPLOAD_FOLDER']
    return send_from_directory(
        upload_folder,
        stored_name,
        as_attachment=True,
        download_name=original_name,
        mimetype='text/plain'
    )
