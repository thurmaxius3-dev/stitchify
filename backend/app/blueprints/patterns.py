from flask import Blueprint, g, jsonify, request

from app.auth_utils import require_auth
from app.extensions import db
from app.models import Pattern

patterns_bp = Blueprint("patterns", __name__, url_prefix="/patterns")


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

    return jsonify({
        "id": pattern.id,
        "user_id": pattern.user_id,
        "title": pattern.title,
        "width": pattern.width,
        "height": pattern.height,
        "total_stitches": pattern.total_stitches,
        "completed_stitches": pattern.completed_stitches,
        "status": pattern.status,
        "created_at": pattern.created_at.isoformat(),
    }), 201


@patterns_bp.get("/")
@require_auth
def list_patterns():
    patterns = (
        Pattern.query.filter_by(user_id=g.user_id)
        .order_by(Pattern.created_at.desc())
        .all()
    )

    return jsonify([
        {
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
        for pattern in patterns
    ]), 200


@patterns_bp.get("/<int:pattern_id>")
@require_auth
def get_pattern(pattern_id):
    pattern = db.session.get(Pattern, pattern_id)
    if pattern is None:
        return jsonify({
            "code": "not_found",
            "message": "Pattern not found."
        }), 404

    return jsonify({
        "id": pattern.id,
        "user_id": pattern.user_id,
        "title": pattern.title,
        "width": pattern.width,
        "height": pattern.height,
        "total_stitches": pattern.total_stitches,
        "completed_stitches": pattern.completed_stitches,
        "status": pattern.status,
        "created_at": pattern.created_at.isoformat(),
    }), 200
