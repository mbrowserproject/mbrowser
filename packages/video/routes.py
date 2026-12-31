import os
import uuid
from flask import (
    Blueprint, render_template, request, redirect, url_for,
    flash, current_app, send_from_directory, abort,
)
from flask_login import current_user, login_required
from . import db
from .streamer import stream_video, _safe_path

video_bp = Blueprint('mvideo', __name__, template_folder='templates')

ALLOWED_EXTENSIONS = {'mp4', 'webm', 'ogg', 'mov'}
ALLOWED_MIME_TYPES = {'video/mp4', 'video/webm', 'video/ogg', 'video/quicktime'}


def sanitize_unicode_filename(filename):
    """Remove path components, keep only basename, strip control chars."""
    if not filename:
        return ""
    # Keep only the basename (blocks ../ traversal)
    filename = os.path.basename(filename)
    # Remove any remaining characters that could be dangerous
    dangerous = set('/\\:*?"<>|\x00')
    filename = ''.join(c for c in filename if c not in dangerous)
    return filename.strip()


def _check_access(video):
    """Safe access control: owner or admin, no AttributeError."""
    if video.get('user_id') == str(current_user.id):
        return True
    return getattr(current_user, 'role', None) == 'admin'


@video_bp.route('/')
@login_required
def index():
    videos = db.list_videos(current_user.id)
    return render_template('index.html', videos=videos)


@video_bp.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    if request.method == 'POST':
        file = request.files.get('file')
        if not file or file.filename == '':
            flash('No file selected.', 'error')
            return redirect(request.url)

        original = sanitize_unicode_filename(file.filename)
        if not original:
            flash('Invalid filename.', 'error')
            return redirect(request.url)

        ext = original.rsplit('.', 1)[-1].lower() if '.' in original else ''
        if ext not in ALLOWED_EXTENSIONS:
            flash(f'Extension .{ext} not allowed.', 'error')
            return redirect(request.url)

        mime = file.content_type or ''
        if mime not in ALLOWED_MIME_TYPES:
            flash(f'MIME type {mime} not allowed.', 'error')
            return redirect(request.url)

        # Enforce MAX_CONTENT_LENGTH via request.content_length check
        max_bytes = current_app.config.get('MAX_CONTENT_LENGTH', 500 * 1024 * 1024)
        file.seek(0, 2)  # seek to end
        size = file.tell()
        file.seek(0)     # rewind
        if size > max_bytes:
            flash(f'File too large (max {max_bytes // (1024*1024)} MB).', 'error')
            return redirect(request.url)

        storage_dir = db.get_user_storage_path(current_user.id)
        unique_name = f"{uuid.uuid4().hex}_{original}"
        dest = os.path.join(storage_dir, unique_name)

        # Prevent path traversal even if somehow slipped through
        real_storage = os.path.realpath(storage_dir)
        if not os.path.realpath(dest).startswith(real_storage):
            flash('Path traversal detected.', 'error')
            return redirect(request.url)

        file.save(dest)
        video_id = uuid.uuid4().hex

        db.add_video(
            user_id=current_user.id,
            video_id=video_id,
            filename=unique_name,
            original_filename=original,
            mimetype=mime,
            size=size,
        )
        flash('Video uploaded successfully.', 'success')
        return redirect(url_for('mvideo.index'))

    return render_template('upload.html')


@video_bp.route('/stream/<video_id>')
@login_required
def stream(video_id):
    video = db.get_video(current_user.id, video_id)
    if not video:
        abort(404)

    if not _check_access(video):
        abort(403)

    filepath = _safe_path(db.get_user_storage_path(current_user.id), video['filename'])
    return stream_video(filepath)


@video_bp.route('/delete/<video_id>', methods=['POST'])
@login_required
def delete(video_id):
    video = db.get_video(current_user.id, video_id)
    if not video:
        abort(404)

    if not _check_access(video):
        abort(403)

    filepath = os.path.join(
        db.get_user_storage_path(current_user.id), video['filename']
    )
    if os.path.exists(filepath):
        os.remove(filepath)

    db.delete_video_record(current_user.id, video_id)
    flash('Video deleted.', 'success')
    return redirect(url_for('mvideo.index'))
