from functools import wraps

import jwt
from flask import current_app, g, jsonify, request


def _auth_error(code: str, message: str, status_code: int = 401):
    return jsonify({"code": code, "message": message}), status_code


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return _auth_error(
                "missing_token",
                "Authorization header with Bearer token is required.",
            )

        token = auth_header[len("Bearer "):].strip()
        if not token:
            return _auth_error(
                "missing_token",
                "Bearer token is missing.",
            )

        try:
            payload = jwt.decode(
                token,
                current_app.config["JWT_SECRET"],
                algorithms=["HS256"],
            )
        except jwt.ExpiredSignatureError:
            return _auth_error("token_expired", "Token has expired.")
        except jwt.InvalidTokenError:
            return _auth_error("invalid_token", "Invalid authentication token.")

        sub = payload.get("sub")
        if sub is None:
            return _auth_error("invalid_token", "Token payload is missing 'sub'.")

        try:
            g.user_id = int(sub)
        except (TypeError, ValueError):
            return _auth_error("invalid_token", "Token 'sub' claim must be a valid integer.")

        g.user_role = payload.get("role", "user")
        g.jwt_payload = payload

        return fn(*args, **kwargs)

    return wrapper


def require_role(*allowed_roles: str):
    def decorator(fn):
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            if g.user_role not in allowed_roles:
                return _auth_error(
                    "forbidden",
                    "You do not have permission to access this resource.",
                    status_code=403,
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator
