"""Secured routes for the MBrowser network monitoring module."""
from __future__ import annotations

import logging
import os
from pathlib import Path

from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required
from flask_wtf.csrf import CSRFError, validate_csrf

from core.storage import get_user_storage_path, sanitize_unicode_filename

from .services import generate_network_report, ping_test

LOGGER = logging.getLogger("mbrowser.network")
network_bp = Blueprint("network", __name__, template_folder="templates", static_folder="static")


def _csrf_check():
    """Validate the token supplied by a POST request when Flask-WTF is enabled."""
    # Flask-WTF's CSRFProtect registers itself in this extension when enabled.
    from flask import current_app
    if "csrf" not in current_app.extensions:
        return None
    token = request.headers.get("X-CSRFToken") or request.headers.get("X-CSRF-Token")
    token = token or request.form.get("csrf_token")
    if not token:
        return jsonify({"success": False, "error": "توکن CSRF ارسال نشده است."}), 400
    try:
        validate_csrf(token)
    except CSRFError:
        return jsonify({"success": False, "error": "اعتبارسنجی CSRF ناموفق بود."}), 400
    except Exception:
        LOGGER.exception("Unexpected CSRF validation failure")
        return jsonify({"success": False, "error": "اعتبارسنجی CSRF ناموفق بود."}), 400
    return None


def _safe_report_path(user_id, filename):
    storage = Path(get_user_storage_path(user_id, subsystem="network")).resolve()
    safe_name = sanitize_unicode_filename(filename)
    candidate = (storage / safe_name).resolve()
    if candidate.parent != storage or candidate == storage:
        raise ValueError("invalid report path")
    return storage, candidate, safe_name


@network_bp.get("/")
@login_required
def network_dashboard():
    return render_template("network.html", username=getattr(current_user, "username", ""))


@network_bp.post("/api/ping")
@login_required
def api_ping():
    csrf_error = _csrf_check()
    if csrf_error:
        return csrf_error
    try:
        return jsonify({"success": True, "data": ping_test()})
    except Exception:
        LOGGER.exception("Ping test failed")
        return jsonify({"success": False, "error": "خطا در انجام تست پینگ."}), 500


@network_bp.post("/api/export_report")
@login_required
def api_export_report():
    csrf_error = _csrf_check()
    if csrf_error:
        return csrf_error
    try:
        report = generate_network_report(
            user_id=current_user.id,
            username=getattr(current_user, "username", ""),
            role=getattr(current_user, "role", "user"),
        )
        storage, path, safe_name = _safe_report_path(current_user.id, "network_report.json")
        storage.mkdir(parents=True, exist_ok=True)
        path.write_text(report, encoding="utf-8")
        return jsonify({"success": True, "path": safe_name})
    except ValueError:
        LOGGER.exception("Unsafe report path rejected")
        return jsonify({"success": False, "error": "مسیر ذخیره‌سازی گزارش نامعتبر است."}), 403
    except Exception:
        LOGGER.exception("Report export failed")
        return jsonify({"success": False, "error": "خطا در تولید یا ذخیره گزارش."}), 500


@network_bp.errorhandler(403)
def forbidden(_error):
    return jsonify({"success": False, "error": "دسترسی غیرمجاز."}), 403


@network_bp.errorhandler(500)
def internal_error(_error):
    LOGGER.exception("Unhandled network module error")
    return jsonify({"success": False, "error": "خطای داخلی سرور."}), 500
