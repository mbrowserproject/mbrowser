"""MTools HTTP routes: time, weather, safe calculator, and private notes."""
import ast, hashlib, json, math, operator, os, re, secrets, tempfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import requests
from flask import current_app, jsonify, render_template, request, session
from . import mtools_bp

CITIES = {
    "tehran": ("Tehran", 35.6892, 51.3890), "mashhad": ("Mashhad", 36.2605, 59.6168),
    "isfahan": ("Isfahan", 32.6546, 51.6680), "shiraz": ("Shiraz", 29.5918, 52.5837),
    "tabriz": ("Tabriz", 38.0962, 46.2738), "ahvaz": ("Ahvaz", 31.3183, 48.6706),
    "rasht": ("Rasht", 37.2808, 49.5832),
}
MAX_NOTE_TITLE, MAX_NOTE_BODY = 120, 5000

@mtools_bp.route("/", methods=["GET"])
def index():
    if not session.get("csrf_token"):
        session["csrf_token"] = secrets.token_urlsafe(32)
    return render_template("mtools/tools.html", csrf_token=session["csrf_token"])

@mtools_bp.route("/api/time", methods=["GET"])
def api_time():
    now = datetime.now(ZoneInfo("Asia/Tehran"))
    try:
        import jdatetime
        jalali = jdatetime.datetime.fromgregorian(datetime=now)
        jdate = {"year": jalali.year, "month": jalali.month, "day": jalali.day,
                 "formatted": jalali.strftime("%Y/%m/%d"), "weekday": jalali.strftime("%A")}
    except Exception:
        jdate = None
    return jsonify({"ok": True, "timezone": "Asia/Tehran", "iso": now.isoformat(),
                    "timestamp": int(now.timestamp()), "time": now.strftime("%H:%M:%S"), "jalali": jdate})

@mtools_bp.route("/api/weather", methods=["GET"])
def api_weather():
    key = request.args.get("city", "tehran").lower()
    if key not in CITIES:
        return jsonify({"ok": False, "error": "Unknown city", "cities": list(CITIES)}), 400
    name, lat, lon = CITIES[key]
    try:
        r = requests.get("https://api.open-meteo.com/v1/forecast", params={
            "latitude": lat, "longitude": lon, "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
            "timezone": "Asia/Tehran"}, timeout=5)
        r.raise_for_status(); payload = r.json(); cur = payload.get("current", {})
        if "temperature_2m" not in cur: raise ValueError("Weather response missing temperature")
        return jsonify({"ok": True, "city": key, "name": name, "temperature": cur["temperature_2m"],
            "feels_like": cur.get("apparent_temperature"), "humidity": cur.get("relative_humidity_2m"),
            "wind_speed": cur.get("wind_speed_10m"), "weather_code": cur.get("weather_code"),
            "time": cur.get("time"), "source": "open-meteo"})
    except Exception as exc:
        current_app.logger.warning("Weather unavailable for %s: %s", key, exc)
        return jsonify({"ok": False, "city": key, "name": name, "temperature": None,
            "error": "Weather service temporarily unavailable", "source": "fallback"}), 200

_BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow}
_UN = {ast.UAdd: operator.pos, ast.USub: operator.neg}
def _eval_node(node):
    if isinstance(node, ast.Expression): return _eval_node(node.body)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        if abs(node.value) > 1e100: raise ValueError("Number too large")
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN:
        a, b = _eval_node(node.left), _eval_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(b) > 100: raise ValueError("Exponent too large")
        value = _BIN[type(node.op)](a, b)
        if isinstance(value, complex) or not math.isfinite(value) or abs(value) > 1e100: raise ValueError("Result out of range")
        return value
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UN: return _UN[type(node.op)](_eval_node(node.operand))
    raise ValueError("Only arithmetic expressions are allowed")

@mtools_bp.route("/api/calculator", methods=["POST"])
def api_calculator():
    data = request.get_json(silent=True) or {}; expr = data.get("expression", data.get("expression_value", ""))
    if not isinstance(expr, str) or not expr.strip() or len(expr) > 200:
        return jsonify({"ok": False, "error": "Expression must be 1–200 characters"}), 400
    try:
        tree = ast.parse(expr, mode="eval")
        if sum(1 for _ in ast.walk(tree)) > 100: raise ValueError("Expression is too complex")
        result = _eval_node(tree)
        if isinstance(result, float) and result.is_integer(): result = int(result)
        return jsonify({"ok": True, "expression": expr, "result": result})
    except (SyntaxError, ValueError, TypeError, ZeroDivisionError, OverflowError) as exc:
        return jsonify({"ok": False, "error": str(exc) or "Invalid expression"}), 400

def _user_dir():
    uid = session.get("user_id") or session.get("user") or "anonymous"
    digest = hashlib.sha256(str(uid).encode("utf-8", "replace")).hexdigest()
    root = Path(current_app.config.get("MTOOLS_NOTES_DIR", Path(current_app.instance_path) / "mtools_notes"))
    folder = root / digest
    folder.mkdir(parents=True, exist_ok=True)
    return folder

def _notes_file(): return _user_dir() / "notes.json"
def _read_notes():
    try:
        data = json.loads(_notes_file().read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, ValueError): return []
def _write_notes(notes):
    path = _notes_file(); fd, temp = tempfile.mkstemp(prefix="notes-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(notes, f, ensure_ascii=False, indent=2); f.flush(); os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp): os.unlink(temp)
def _clean_text(value, limit):
    if not isinstance(value, str): raise ValueError("Text fields must be strings")
    value = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", value).strip()
    if len(value) > limit: raise ValueError(f"Text exceeds {limit} characters")
    return value

def _csrf_ok():
    expected = session.get("csrf_token")
    supplied = request.headers.get("X-CSRF-Token", "")
    return bool(expected and secrets.compare_digest(expected, supplied))

@mtools_bp.route("/api/notes", methods=["GET", "POST"])
def api_notes():
    if request.method == "GET":
        if not session.get("csrf_token"): session["csrf_token"] = secrets.token_urlsafe(32)
        return jsonify({"ok": True, "notes": _read_notes(), "csrf_token": session["csrf_token"]})
    if not _csrf_ok(): return jsonify({"ok": False, "error": "Invalid or missing CSRF token"}), 403
    data = request.get_json(silent=True)
    if not isinstance(data, dict): return jsonify({"ok": False, "error": "Expected JSON object"}), 400
    notes = _read_notes(); action = data.get("action", "create")
    try:
        if action == "delete":
            note_id = data.get("id"); before = len(notes)
            notes = [n for n in notes if n.get("id") != note_id]
            if len(notes) == before: return jsonify({"ok": False, "error": "Note not found"}), 404
            _write_notes(notes); return jsonify({"ok": True, "notes": notes})
        title = _clean_text(data.get("title", ""), MAX_NOTE_TITLE)
        body = _clean_text(data.get("body", data.get("content", "")), MAX_NOTE_BODY)
        if not title and not body: raise ValueError("A title or note body is required")
        now = datetime.now(ZoneInfo("Asia/Tehran")).isoformat()
        if action == "update":
            note = next((n for n in notes if n.get("id") == data.get("id")), None)
            if note is None: return jsonify({"ok": False, "error": "Note not found"}), 404
            note.update(title=title, body=body, updated_at=now)
        elif action == "create":
            note = {"id": secrets.token_urlsafe(12), "title": title, "body": body, "created_at": now, "updated_at": now}
            notes.insert(0, note)
            if len(notes) > 500: raise ValueError("Maximum of 500 notes reached")
        else: return jsonify({"ok": False, "error": "Action must be create, update, or delete"}), 400
        _write_notes(notes); return jsonify({"ok": True, "note": note, "notes": notes})
    except ValueError as exc: return jsonify({"ok": False, "error": str(exc)}), 400
