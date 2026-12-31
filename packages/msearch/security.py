# Security module for MSearch
# Handles input validation and sanitization

import re
import html

def sanitize_input(user_input):
    """Sanitize user input to prevent XSS and injection attacks"""
    if not user_input:
        return ""
    # Remove potentially dangerous characters
    sanitized = html.escape(user_input.strip())
    return sanitized

def validate_query(query, max_length=1000):
    """Validate search query"""
    if len(query) > max_length:
        return False, "Query too long"
    if len(query.strip()) == 0:
        return False, "Empty query"
    return True, "Valid"
