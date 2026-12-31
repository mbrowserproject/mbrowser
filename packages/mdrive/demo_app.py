"""Standalone MDrive demo; production should supply MBrowser Core auth."""
import os
from flask import Flask, request
from flask_wtf.csrf import CSRFProtect
from views import mdrive_bp, init_storage_view

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or os.urandom(24)
csrf = CSRFProtect(app)
init_storage_view(os.environ.get("MDRIVE_STORAGE", "./mdrive_storage"), int(os.environ.get("MDRIVE_QUOTA_BYTES", 1073741824)))
app.register_blueprint(mdrive_bp)

@app.route("/")
def home():
    return "MDrive demo: visit /drive/"

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
