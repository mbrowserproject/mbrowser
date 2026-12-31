# Changelog

## v1.0.1-hardened (2026-12-20)

### Blocker Fixes (per Mr. Moshki, MBrowser PM)

1. **User-Isolated SQLite Database** (`db.py`)
   - Database path now resolved via `get_user_storage_path(user_id, subsystem='mvideo')`.
   - Each user gets their own `mvideo.db` inside `/storage/{user_id}/mvideo/`.
   - All DB functions accept `user_id` and scope queries accordingly.

2. **CSRF Protection** (`run_standalone.py`, templates)
   - Integrated `Flask-WTF` `CSRFProtect` at app level.
   - Added `{{ csrf_token() }}` to upload form in `upload.html`.
   - Added `{{ csrf_token() }}` to delete forms in `index.html` (video listing).
   - `Flask-WTF>=1.0.0` added to `requirements.txt`.

3. **Robust Upload Validation** (`routes.py`)
   - Allowed extensions: `.mp4`, `.webm`, `.ogg`, `.mov`.
   - Allowed MIME types: `video/mp4`, `video/webm`, `video/ogg`, `video/quicktime`.
   - `MAX_CONTENT_LENGTH` set to 500 MB.
   - `sanitize_unicode_filename()` strips path components and control characters.
   - UUID prefix prevents filename collisions and path traversal.

4. **Strict HTTP Range Parsing & Streaming** (`streamer.py`)
   - RFC 7233 compliant: parses `bytes=start-end`, `bytes=start-`, `bytes=-suffix`.
   - Returns 206 Partial Content with correct `Content-Range` for partial requests.
   - Returns 416 Range Not Satisfiable for invalid/out-of-bounds ranges.
   - File path validated against directory traversal via `_safe_path()`.
   - Streams in 64 KB chunks via generator (memory-safe).

5. **Safe Access Control** (`routes.py`)
   - Permission check uses `video.get('user_id') == str(current_user.id) or getattr(current_user, 'role', None) == 'admin'`.
   - No direct `current_user.role` access that could raise `AttributeError`.
