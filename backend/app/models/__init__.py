from datetime import datetime, timezone

from app.extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True, nullable=False)
    email = db.Column(db.String(255), unique=True, index=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(
        db.String(50),
        nullable=False,
        default="user",
        server_default="user",
    )
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    patterns = db.relationship("Pattern", back_populates="user", lazy=True)


class Pattern(db.Model):
    __tablename__ = "patterns"

    id = db.Column(db.Integer, primary_key=True, nullable=False)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        index=True,
        nullable=False,
    )
    title = db.Column(db.String(255), nullable=False)
    width = db.Column(db.Integer, nullable=False)
    height = db.Column(db.Integer, nullable=False)
    total_stitches = db.Column(db.Integer, nullable=False)
    completed_stitches = db.Column(
        db.Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    status = db.Column(
        db.String(50),
        nullable=False,
        default="in_progress",
        server_default="in_progress",
    )
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    user = db.relationship("User", back_populates="patterns")
