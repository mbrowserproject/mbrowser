import os
import re
from flask import Response, current_app, abort

CHUNK_SIZE = 64 * 1024  # 64 KB


def _safe_path(base_dir, filename):
    """Resolve *filename* inside *base_dir* and block traversal."""
    base = os.path.realpath(base_dir)
    target = os.path.realpath(os.path.join(base, filename))
    if not target.startswith(base + os.sep) and target != base:
        abort(403)
    if not os.path.isfile(target):
        abort(404)
    return target


def _parse_range(range_header, file_size):
    """
    Parse an RFC 7233 Range header.
    Returns (start, end) inclusive or raises ValueError.
    Supports only single-range byte ranges.
    """
    if not range_header:
        return 0, file_size - 1

    m = re.match(r'^bytes=(\d*)-(\d*)$', range_header.strip())
    if not m:
        raise ValueError("Invalid Range header")

    start_str, end_str = m.group(1), m.group(2)

    if start_str and end_str:
        start, end = int(start_str), int(end_str)
    elif start_str:
        start = int(start_str)
        end = file_size - 1
    elif end_str:
        # suffix range: last N bytes
        suffix = int(end_str)
        start = max(file_size - suffix, 0)
        end = file_size - 1
    else:
        raise ValueError("Invalid Range header")

    if start > end or start >= file_size or end >= file_size or start < 0:
        raise ValueError("Range not satisfiable")

    return start, end


def stream_video(filepath, request_headers=None):
    """
    Stream a video file with HTTP Range support (RFC 7233).

    Returns a Flask Response with 200 (full) or 206 (partial) status.
    Raises 416 if the Range header is invalid / out of bounds.
    """
    if request_headers is None:
        from flask import request
        request_headers = request.headers

    file_size = os.path.getsize(filepath)
    range_header = request_headers.get('Range', '')

    try:
        start, end = _parse_range(range_header, file_size)
    except ValueError:
        resp = Response(status=416)
        resp.headers['Content-Range'] = f'bytes */{file_size}'
        return resp

    length = end - start + 1

    def generate():
        with open(filepath, 'rb') as f:
            f.seek(start)
            remaining = length
            while remaining > 0:
                chunk = f.read(min(CHUNK_SIZE, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk

    if range_header:
        resp = Response(generate(), status=206, mimetype='video/mp4')
        resp.headers['Content-Range'] = f'bytes {start}-{end}/{file_size}'
    else:
        resp = Response(generate(), status=200, mimetype='video/mp4')

    resp.headers['Content-Length'] = str(length)
    resp.headers['Accept-Ranges'] = 'bytes'
    return resp
