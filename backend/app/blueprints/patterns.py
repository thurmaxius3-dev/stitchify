import math
from flask import Blueprint, g, jsonify, request

from app.auth_utils import require_auth
from app.extensions import db
from app.models import Pattern

patterns_bp = Blueprint("patterns", __name__, url_prefix="/patterns")

ALLOWED_STATUSES = {"in_progress", "completed"}
MAX_PER_PAGE = 50


def _serialize_pattern(pattern):
    return {
        "id": pattern.id,
        "user_id": pattern.user_id,
        "title": pattern.title,
        "width": pattern.width,
        "height": pattern.height,
        "total_stitches": pattern.total_stitches,
        "completed_stitches": pattern.completed_stitches,
        "status": pattern.status,
        "created_at": pattern.created_at.isoformat(),
    }


def _get_owned_pattern(pattern_id):
    pattern = Pattern.query.filter_by(id=pattern_id, user_id=g.user_id).first()
    if pattern is None:
        return None, (
            jsonify({
                "code": "not_found",
                "message": "Pattern not found."
            }),
            404,
        )
    return pattern, None


@patterns_bp.post("/")
@require_auth
def create_pattern():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({
            "code": "validation_error",
            "message": "Request body must be valid JSON."
        }), 400

    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        return jsonify({
            "code": "validation_error",
            "message": "title is required and must be a non-empty string."
        }), 400

    width = data.get("width")
    if isinstance(width, bool) or not isinstance(width, int) or width <= 0:
        return jsonify({
            "code": "validation_error",
            "message": "width is required and must be a positive integer."
        }), 400

    height = data.get("height")
    if isinstance(height, bool) or not isinstance(height, int) or height <= 0:
        return jsonify({
            "code": "validation_error",
            "message": "height is required and must be a positive integer."
        }), 400

    pattern = Pattern(
        user_id=g.user_id,
        title=title.strip(),
        width=width,
        height=height,
        total_stitches=width * height,
        completed_stitches=0,
        status="in_progress",
    )

    db.session.add(pattern)
    db.session.commit()

    return jsonify(_serialize_pattern(pattern)), 201


@patterns_bp.get("/")
@require_auth
def list_patterns():
    page_raw = request.args.get("page", "1")
    per_page_raw = request.args.get("per_page", "10")

    try:
        page = int(page_raw)
        per_page = int(per_page_raw)
    except ValueError:
        return jsonify({
            "code": "validation_error",
            "message": "page and per_page must be integers."
        }), 400

    if page < 1:
        return jsonify({
            "code": "validation_error",
            "message": "page must be a positive integer."
        }), 400

    if per_page < 1 or per_page > MAX_PER_PAGE:
        return jsonify({
            "code": "validation_error",
            "message": f"per_page must be between 1 and {MAX_PER_PAGE}."
        }), 400

    base_query = Pattern.query.filter_by(user_id=g.user_id)
    total = base_query.count()
    pages = math.ceil(total / per_page) if total > 0 else 0

    offset = (page - 1) * per_page
    items = (
        base_query.order_by(Pattern.created_at.desc(), Pattern.id.desc())
        .limit(per_page)
        .offset(offset)
        .all()
    )

    return jsonify({
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": pages,
        "items": [_serialize_pattern(p) for p in items],
    }), 200


@patterns_bp.get("/<int:pattern_id>")
@require_auth
def get_pattern(pattern_id):
    pattern, error = _get_owned_pattern(pattern_id)
    if error is not None:
        return error
    return jsonify(_serialize_pattern(pattern)), 200


@patterns_bp.patch("/<int:pattern_id>")
@require_auth
def update_pattern(pattern_id):
    pattern, error = _get_owned_pattern(pattern_id)
    if error is not None:
        return error

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({
            "code": "validation_error",
            "message": "Request body must be valid JSON."
        }), 400

    if "title" in data:
        title = data["title"]
        if not isinstance(title, str) or not title.strip():
            return jsonify({
                "code": "validation_error",
                "message": "title must be a non-empty string."
            }), 400
        pattern.title = title.strip()

    if "completed_stitches" in data:
        completed_stitches = data["completed_stitches"]
        if (
            isinstance(completed_stitches, bool)
            or not isinstance(completed_stitches, int)
            or completed_stitches < 0
            or completed_stitches > pattern.total_stitches
        ):
            return jsonify({
                "code": "validation_error",
                "message": f"completed_stitches must be an integer between 0 and {pattern.total_stitches}."
            }), 400
        pattern.completed_stitches = completed_stitches

    if "status" in data:
        status = data["status"]
        if not isinstance(status, str) or status not in ALLOWED_STATUSES:
            return jsonify({
                "code": "validation_error",
                "message": "status must be one of: in_progress, completed."
            }), 400
        pattern.status = status

    db.session.commit()
    return jsonify(_serialize_pattern(pattern)), 200


@patterns_bp.delete("/<int:pattern_id>")
@require_auth
def delete_pattern(pattern_id):
    pattern, error = _get_owned_pattern(pattern_id)
    if error is not None:
        return error

    db.session.delete(pattern)
    db.session.commit()
    return "", 204
