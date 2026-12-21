import re
from datetime import datetime, timedelta, timezone

import jwt
from flask import Blueprint, current_app, g, jsonify, request
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app.auth_utils import require_auth, require_role
from app.extensions import db
from app.models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _error_response(code: str, message: str, status_code: int):
    return jsonify({"code": code, "message": message}), status_code


def _serialize_user_profile(user: User):
    return {
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "created_at": user.created_at.isoformat(),
    }


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error_response("validation_error", "Request body must be valid JSON.", 400)

    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str) or not isinstance(password, str):
        return _error_response(
            "validation_error",
            "Both 'email' and 'password' are required and must be strings.",
            400,
        )

    email = email.strip().lower()

    if len(email) < 5 or len(email) > 255 or not EMAIL_RE.match(email):
        return _error_response(
            "validation_error",
            "Email must be a valid email address between 5 and 255 characters.",
            400,
        )

    if len(password) < 8 or len(password) > 128:
        return _error_response(
            "validation_error",
            "Password must be between 8 and 128 characters.",
            400,
        )

    if User.query.filter_by(email=email).first() is not None:
        return _error_response(
            "email_already_exists",
            "An account with that email already exists.",
            409,
        )

    user = User(
        email=email,
        password_hash=generate_password_hash(password),
        role="user",
    )
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _error_response(
            "email_already_exists",
            "An account with that email already exists.",
            409,
        )

    return jsonify(
        {
            "id": user.id,
            "email": user.email,
            "role": user.role,
            "created_at": user.created_at.isoformat(),
        }
    ), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error_response("validation_error", "Request body must be valid JSON.", 400)

    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str) or not isinstance(password, str):
        return _error_response(
            "validation_error",
            "Both 'email' and 'password' are required and must be strings.",
            400,
        )

    email = email.strip().lower()

    user = User.query.filter_by(email=email).first()
    if user is None or not check_password_hash(user.password_hash, password):
        return _error_response(
            "invalid_credentials",
            "Invalid email or password.",
            401,
        )

    lifetime_seconds = current_app.config["JWT_ACCESS_TOKEN_LIFETIME_SECONDS"]
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": datetime.now(timezone.utc) + timedelta(seconds=lifetime_seconds),
    }
    token = jwt.encode(
        payload,
        current_app.config["JWT_SECRET"],
        algorithm="HS256",
    )

    return jsonify({"access_token": token}), 200


@auth_bp.get("/me")
@require_auth
def me():
    user = db.session.get(User, g.user_id)
    if user is None:
        return _error_response("user_not_found", "User not found.", 404)

    return jsonify(_serialize_user_profile(user)), 200


@auth_bp.patch("/me")
@require_auth
def update_me():
    user = db.session.get(User, g.user_id)
    if user is None:
        return _error_response("user_not_found", "User not found.", 404)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return _error_response("validation_error", "Request body must be valid JSON.", 400)

    if "email" not in data:
        return _error_response(
            "validation_error",
            "No updatable fields provided. Allowed fields: 'email'.",
            400,
        )

    email = data.get("email")
    if not isinstance(email, str):
        return _error_response(
            "validation_error",
            "'email' must be a string.",
            400,
        )

    email = email.strip().lower()
    if len(email) < 5 or len(email) > 255 or not EMAIL_RE.match(email):
        return _error_response(
            "validation_error",
            "Email must be a valid email address between 5 and 255 characters.",
            400,
        )

    existing = User.query.filter_by(email=email).first()
    if existing is not None and existing.id != user.id:
        return _error_response(
            "email_already_exists",
            "An account with that email already exists.",
            409,
        )

    user.email = email
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return _error_response(
            "email_already_exists",
            "An account with that email already exists.",
            409,
        )

    return jsonify(_serialize_user_profile(user)), 200


@auth_bp.get("/admin/users")
@require_role("admin")
def list_users_admin():
    users = User.query.order_by(User.id.asc()).all()
    return jsonify([_serialize_user_profile(u) for u in users]), 200
