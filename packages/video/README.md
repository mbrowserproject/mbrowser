# MBrowser Video Subsystem

Hardened video upload, storage, streaming, and management subsystem for the MBrowser platform.

## Features
- **User-isolated storage**: Each user's videos and SQLite DB are stored in their own directory.
- **CSRF protection**: All forms use `{{ csrf_token() }}` via Flask-WTF.
- **Upload validation**: Extension, MIME type, and size checks with UUID-prefixed filenames.
- **RFC 7233 streaming**: HTTP Range requests handled correctly (200/206/416).
- **Safe access control**: No `AttributeError` on `current_user.role`.

## Installation
```bash
pip install -r requirements.txt
```

## Configuration
| Setting | Default |
|---------|---------|
| MAX_CONTENT_LENGTH | 500 MB |
| SECRET_KEY | env `MBROWSER_SECRET_KEY` or dev fallback |

## Running Standalone
```bash
python run_standalone.py
```

## Integration
Register the blueprint in your main MBrowser app:
```python
from mbrowser_video.routes import video_bp
app.register_blueprint(video_bp, url_prefix='/mvideo')
```
Then initialize CSRFProtect on your app.
