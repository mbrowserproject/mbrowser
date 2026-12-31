# MDrive v1.0.1 status

- Directory safety: user directories are created before listing or file access.
- Quota control: storage calculates used bytes and checks quota before writes; upload route displays a Persian quota warning.
- CSRF: Flask-WTF CSRFProtect is enabled and upload/delete forms include tokens; unsafe POST requests are validated globally.
- Secret key: reads `FLASK_SECRET_KEY`, falling back to `os.urandom(24)` for a demo run. Set an environment key for persistent sessions.
- Authentication: `current_user_id()` in `views.py` is the documented MBrowser Core auth integration hook. The standalone demo uses a session fallback; replace it with the Core principal adapter before deployment.
- Demo imports corrected (`request`, Flask and CSRFProtect).
