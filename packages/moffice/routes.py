from flask import Blueprint, request, jsonify, send_file
from services import sanitize_html, generate_word_doc, generate_excel_file, validate_excel_formula

main_bp = Blueprint('main', __name__)

def get_or_create_csrf_token():
    """Return the CSRF token for the current session, creating one if absent."""
    from flask import session
    import secrets
    if 'csrf_token' not in session:
        session['csrf_token'] = secrets.token_hex(32)
    return session['csrf_token']


@main_bp.route('/api/csrf-token', methods=['GET'])
def get_csrf():
    """
    v1.0.2 fix (issue #1):
    Returns the session's valid CSRF token as JSON so office.js can consume it
    without a 404. The payload includes both 'csrf_token' (the canonical key
    requested by office.js) and 'token' (legacy alias kept for backward
    compatibility with older clients).
    """
    return jsonify({'csrf_token': get_or_create_csrf_token(),
                    'token': get_or_create_csrf_token()})

@main_bp.route('/api/mword/generate', methods=['POST'])
def create_word():
    data = request.json
    if not data or 'html' not in data:
        return jsonify({"error": "Missing HTML content"}), 400
        
    clean_html = sanitize_html(data['html'])
    try:
        doc_stream = generate_word_doc(clean_html)
        return send_file(doc_stream, mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document', as_attachment=True, download_name='document.docx')
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@main_bp.route('/api/mexcel/generate', methods=['POST'])
def create_excel():
    data = request.json
    if not data or 'rows' not in data:
        return jsonify({"error": "Missing rows data"}), 400
        
    rows = data['rows']
    for row in rows:
        for cell in row:
            if isinstance(cell, str):
                is_valid, msg = validate_excel_formula(cell)
                if not is_valid:
                    return jsonify({"error": f"Invalid formula: {msg}"}), 400
                    
    try:
        excel_stream = generate_excel_file(rows)
        return send_file(excel_stream, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', as_attachment=True, download_name='spreadsheet.xlsx')
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@main_bp.route('/api/preview', methods=['POST'])
def preview_html():
    data = request.json
    if not data or 'html' not in data:
        return jsonify({"error": "Missing HTML content"}), 400
    return jsonify({"sanitized_html": sanitize_html(data['html'])})
