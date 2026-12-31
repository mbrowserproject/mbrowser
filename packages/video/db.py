import os
import sqlite3
from flask import current_app


def get_user_storage_path(user_id, subsystem='mvideo'):
    """Return isolated storage directory for a user and subsystem."""
    base_dir = current_app.config.get('STORAGE_DIR', os.path.join(current_app.instance_path, 'storage'))
    user_dir = os.path.join(str(base_dir), str(user_id), subsystem)
    os.makedirs(user_dir, exist_ok=True)
    return user_dir


def _get_db_path(user_id):
    """Return full path to user-isolated mvideo.db."""
    storage = get_user_storage_path(user_id)
    return os.path.join(storage, 'mvideo.db')


def _connect(user_id):
    """Open (and auto-create) the per-user database."""
    db_path = _get_db_path(user_id)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute(
        "CREATE TABLE IF NOT EXISTS videos ("
        "  id TEXT PRIMARY KEY,"
        "  filename TEXT NOT NULL,"
        "  original_filename TEXT,"
        "  mimetype TEXT,"
        "  size INTEGER,"
        "  user_id TEXT"
        ")"
    )
    conn.commit()
    return conn


def add_video(user_id, video_id, filename, original_filename, mimetype, size):
    conn = _connect(user_id)
    conn.execute(
        "INSERT INTO videos (id, filename, original_filename, mimetype, size, user_id) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (video_id, filename, original_filename, mimetype, size, str(user_id)),
    )
    conn.commit()
    conn.close()


def list_videos(user_id):
    conn = _connect(user_id)
    rows = conn.execute(
        "SELECT * FROM videos WHERE user_id = ?", (str(user_id),)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_video(user_id, video_id):
    conn = _connect(user_id)
    row = conn.execute(
        "SELECT * FROM videos WHERE id = ? AND user_id = ?",
        (video_id, str(user_id)),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_video_record(user_id, video_id):
    conn = _connect(user_id)
    conn.execute(
        "DELETE FROM videos WHERE id = ? AND user_id = ?",
        (video_id, str(user_id)),
    )
    conn.commit()
    conn.close()
