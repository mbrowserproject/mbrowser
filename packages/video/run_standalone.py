import os
from flask import Flask
from flask_wtf import CSRFProtect

# Import the blueprint after app creation to avoid circular imports
def create_app():
    """Application factory for MBrowser Video standalone mode."""
    app = Flask(__name__, instance_path=os.path.join(os.path.dirname(__file__), 'instance'))

    # Secret key and CSRF configuration
    app.config['SECRET_KEY'] = os.environ.get('MBROWSER_SECRET_KEY', 'dev-secret-key-change-in-production')
    app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500 MB
    app.config['STORAGE_DIR'] = os.path.join(app.instance_path, 'storage')

    # Ensure storage directory exists
    os.makedirs(app.config['STORAGE_DIR'], exist_ok=True)

    # CSRF protection via Flask-WTF
    CSRFProtect(app)

    # Register the video blueprint
    from .routes import video_bp
    app.register_blueprint(video_bp, url_prefix='/mvideo')

    return app


if __name__ == '__main__':
    import tempfile
    # Minimal wrapper so standalone works from command line
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('MBROWSER_SECRET_KEY', 'dev-secret-key-change-in-production')
    app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500 MB
    app.config['STORAGE_DIR'] = os.path.join(os.path.dirname(__file__), 'storage_standalone')
    os.makedirs(app.config['STORAGE_DIR'], exist_ok=True)

    CSRFProtect(app)

    # For standalone we register routes on the app directly
    from routes import video_bp  # type: ignore
    app.register_blueprint(video_bp, url_prefix='/mvideo')

    app.run(host='0.0.0.0', port=5000, debug=True)
