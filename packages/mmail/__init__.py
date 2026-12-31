"""
MMail v2.1.0 — Standalone Email Blueprint for MBrowser_Web.
Expects current_user and login_required from flask_login (or host app injection).
"""
import logging
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, abort
from werkzeug.utils import secure_filename
import os
import uuid

# --- Dependency Injection Layer ---
# Tries standard Flask ecosystem first, then host app core.auth / core.storage,
# then allows injection or falls back to mock (for isolated testing only).

_current_user = None
_login_required = None
_storage = None

try:
    from flask_login import current_user as _fcu, login_required as _flr
    _current_user = _fcu
    _login_required = _flr
    HAS_FLASK_LOGIN = True
except ImportError:
    HAS_FLASK_LOGIN = False
    try:
        from core.auth import current_user as _cu, login_required as _lr
        _current_user = _cu
        _login_required = _lr
        HAS_CORE_AUTH = True
    except ImportError:
        HAS_CORE_AUTH = False
        _current_user = None
        _login_required = None

try:
    from core.storage import StorageProvider as _SP
    _storage = _SP
except ImportError:
    try:
        from mmail.storage import MockStorageProvider as _SP
        _storage = _SP
    except ImportError:
        _storage = None

# CSRF helper
_csrf_protector = None
try:
    from flask_wtf.csrf import CSRFProtect
    _csrf_protector = CSRFProtect()
except ImportError:
    _csrf_protector = None

bp = Blueprint('mmail', __name__, template_folder='templates', url_prefix='/mmail')

def inject_dependencies(current_user_fn=None, login_required_fn=None, storage_cls=None):
    """Allows the host app to inject its own auth and storage dependencies."""
    global _current_user, _login_required, _storage
    if current_user_fn: _current_user = current_user_fn
    if login_required_fn: _login_required = login_required_fn
    if storage_cls: _storage = storage_cls

def get_current_username():
    if _current_user and hasattr(_current_user, 'username'):
        return _current_user.username
    return 'unknown'

def get_storage():
    if _storage is None:
        from mmail.storage import MockStorageProvider
        return MockStorageProvider()
    return _storage()

# --- Helpers ---
ALLOWED_EXTENSIONS = {'pdf','doc','docx','xls','xlsx','ppt','pptx','txt','png','jpg','jpeg','gif','zip','rar','7z'}
MAX_ATTACHMENT_SIZE = None  # Set at init

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def validate_file(file_obj):
    """Returns (ok, error_msg)"""
    if not file_obj or file_obj.filename == '':
        return False, 'No file selected.'
    if not allowed_file(file_obj.filename):
        ext = file_obj.filename.rsplit('.', 1)[-1].lower() if '.' in file_obj.filename else ''
        return False, f'File type .{ext} is not allowed. Allowed: {", ".join(sorted(ALLOWED_EXTENSIONS))}'
    file_obj.stream.seek(0, 2)  # end
    size = file_obj.stream.tell()
    file_obj.stream.seek(0)
    max_size = MAX_ATTACHMENT_SIZE or current_app.config.get('MMAIL_MAX_ATTACHMENT_SIZE', 15 * 1024 * 1024)
    if size > max_size:
        return False, f'File size ({size} bytes) exceeds limit ({max_size} bytes).'
    return True, ''

# --- Routes ---
@bp.route('/')
@bp.route('/inbox')
def inbox():
    if _login_required:
        return _login_required(lambda: render_inbox())()
    return render_inbox()

def render_inbox():
    username = get_current_username()
    storage = get_storage()
    emails = storage.list_emails(username, folder='inbox')
    return render_template('inbox.html', emails=emails, username=username)

@bp.route('/compose', methods=['GET', 'POST'])
def compose():
    if _login_required:
        return _login_required(lambda: _compose_inner())()
    return _compose_inner()

def _compose_inner():
    username = get_current_username()
    storage = get_storage()
    if request.method == 'POST':
        to_addr = request.form.get('to', '')
        subject = request.form.get('subject', '')
        body = request.form.get('body', '')
        attachment = request.files.get('attachment')
        
        attachment_path = None
        if attachment and attachment.filename:
            ok, err = validate_file(attachment)
            if not ok:
                flash(err, 'danger')
                return render_template('compose.html', error=err)
            fname = secure_filename(attachment.filename)
            unique_name = f"{uuid.uuid4().hex}_{fname}"
            attachment_path = os.path.join(current_app.config.get('MMAIL_UPLOAD_FOLDER', 'uploads'), unique_name)
            os.makedirs(os.path.dirname(attachment_path), exist_ok=True)
            attachment.save(attachment_path)
        
        storage.send_email(
            from_user=username,
            to_user=to_addr,
            subject=subject,
            body=body,
            attachment_path=attachment_path
        )
        flash('Email sent successfully.', 'success')
        return redirect(url_for('mmail.inbox'))
    
    return render_template('compose.html')

@bp.route('/trash', methods=['POST'])
def trash_email():
    if _login_required:
        return _login_required(lambda: _trash_inner())()
    return _trash_inner()

def _trash_inner():
    email_id = request.form.get('email_id')
    username = get_current_username()
    storage = get_storage()
    storage.move_to_trash(username, email_id)
    flash('Email moved to trash.', 'info')
    return redirect(url_for('mmail.inbox'))

@bp.route('/status/<email_id>', methods=['POST'])
def change_status(email_id):
    if _login_required:
        return _login_required(lambda: _status_inner(email_id))()
    return _status_inner(email_id)

def _status_inner(email_id):
    new_status = request.form.get('status', 'read')
    username = get_current_username()
    storage = get_storage()
    storage.update_status(username, email_id, new_status)
    flash(f'Status updated to {new_status}.', 'info')
    return redirect(url_for('mmail.inbox'))

def init_mmail(app):
    """Initialize MMail blueprint with Flask app."""
    global MAX_ATTACHMENT_SIZE
    app.config.setdefault('MMAIL_MAX_ATTACHMENT_SIZE', 15 * 1024 * 1024)
    app.config.setdefault('MMAIL_UPLOAD_FOLDER', 'uploads')
    MAX_ATTACHMENT_SIZE = app.config['MMAIL_MAX_ATTACHMENT_SIZE']
    app.register_blueprint(bp)
    if _csrf_protector:
        _csrf_protector.init_app(app)
    return bp
