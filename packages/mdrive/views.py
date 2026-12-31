"""MDrive routes. Replace current_user_id with MBrowser Core auth adapter in production."""
from flask import Blueprint, flash, redirect, render_template, request, send_from_directory, url_for
from werkzeug.utils import secure_filename
from core.storage import StorageManager, QuotaExceededError, StorageError

mdrive_bp = Blueprint("mdrive", __name__, url_prefix="/drive")
storage = None

def init_storage_view(base_path, quota_bytes=1073741824):
    global storage
    storage = StorageManager(base_path, quota_bytes)

def current_user_id():
    """MBrowser Core integration hook: return authenticated principal ID here."""
    # Replace with: from mbrowser_core.auth import current_user; return current_user().id
    from flask import session
    return str(session.get("user_id", "demo_user"))

@mdrive_bp.route("/")
def index():
    user_dir = storage.get_user_dir(current_user_id())
    import os
    os.makedirs(user_dir, exist_ok=True)
    return render_template("drive.html", files=storage.list_user_files(current_user_id()), storage_info=storage.get_storage_info(current_user_id()))

@mdrive_bp.route("/upload", methods=["POST"])
def upload_file():
    user_id = current_user_id()
    upload = request.files.get("file")
    if not upload or not upload.filename:
        flash("لطفاً یک فایل انتخاب کنید.", "warning")
        return redirect(url_for("mdrive.index"))
    data = upload.read()
    try:
        storage.check_quota(user_id, len(data))
        storage.save_file(user_id, secure_filename(upload.filename), data)
    except QuotaExceededError as exc:
        flash(f"حجم فایل از سهمیهٔ باقی‌مانده بیشتر است. {exc}", "warning")
    except StorageError:
        flash("ذخیرهٔ فایل با خطا روبه‌رو شد.", "danger")
    else:
        flash("فایل با موفقیت بارگذاری شد.", "success")
    return redirect(url_for("mdrive.index"))

@mdrive_bp.route("/delete/<path:filename>", methods=["POST"])
def delete_file(filename):
    storage.delete_file(current_user_id(), filename)
    flash("درخواست حذف فایل انجام شد.", "success")
    return redirect(url_for("mdrive.index"))

@mdrive_bp.route("/files/<path:filename>")
def download_file(filename):
    user_dir = storage.get_user_dir(current_user_id())
    import os
    os.makedirs(user_dir, exist_ok=True)
    return send_from_directory(user_dir, secure_filename(filename), as_attachment=True)
