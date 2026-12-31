import os
import secrets
from flask import Flask, request, session, jsonify
from config import Config

def create_app(config_class=Config):
    app = Flask(__name__, static_folder='static')
    app.config.from_object(config_class)
    
    if not app.config.get('SECRET_KEY'):
        app.config['SECRET_KEY'] = secrets.token_hex(32)
        
    # Register Blueprints
    from routes import main_bp
    app.register_blueprint(main_bp)
    
    @app.before_request
    def validate_csrf():
        # Enforce CSRF on all POST/PUT/DELETE requests
        if request.method in ['POST', 'PUT', 'DELETE']:
            token = request.headers.get('X-CSRFToken')
            if not token or not secrets.compare_digest(session.get('csrf_token', ''), token):
                return jsonify({"error": "CSRF token missing or invalid"}), 403
        return None

    @app.after_request
    def set_csrf_cookie(response):
        if 'csrf_token' not in session:
            session['csrf_token'] = secrets.token_hex(32)
            response.headers.set('X-CSRFToken', session['csrf_token'])
        return response

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000)
