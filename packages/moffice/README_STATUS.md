# MOffice v1.0.1 Release Notes

This version addresses the security and functionality requirements specified for the MOffice integration.

## 1. MWord Dynamic Generation
- **Fix**: Implemented dynamic HTML-to-Word conversion using `python-docx` and `BeautifulSoup`.
- **Details**: Parses basic HTML structures (paragraphs, headings, lists, inline formatting) and constructs a real `.docx` file on the fly.

## 2. HTML Sanitization (XSS Prevention)
- **Fix**: Applied `bleach.clean` in `services.py`.
- **Details**: All incoming HTML is sanitized against a strict whitelist before processing or rendering.

## 3. CSRF Protection
- **Fix**: Implemented CSRF token validation using Flask sessions.
- **Details**:
  - Tokens are generated in the session and returned via `X-CSRFToken` header.
  - `before_request` hook enforces token validation for POST/PUT/DELETE requests.
  - Frontend (`office.js`) automatically fetches and attaches the token to requests.

## 4. MExcel Formula Validation
- **Fix**: Implemented `validate_excel_formula` in `services.py`.
- **Details**:
  - Uses a whitelist of allowed Excel functions (`SUM`, `AVERAGE`, etc.).
  - Blocks dangerous patterns and potential CSV injection (starting with `+`, `-`, `@`).
  - Validates cell references.
