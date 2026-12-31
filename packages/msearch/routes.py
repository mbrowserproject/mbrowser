# Routes module
# API endpoints for search functionality

from flask import Blueprint, request, jsonify
from .engine import SearchEngine
from .security import sanitize_input, validate_query

msearch_bp = Blueprint("msearch", __name__, url_prefix="/api/msearch")

@msearch_bp.route("/search", methods=["POST"])
def search_endpoint():
    """Search API endpoint"""
    data = request.get_json()
    query = data.get("query", "")
    
    is_valid, message = validate_query(query)
    if not is_valid:
        return jsonify({"error": message}), 400
    
    sanitized_query = sanitize_input(query)
    engine = SearchEngine()
    results = engine.search(sanitized_query)
    
    return jsonify({"results": results, "query": sanitized_query})
