from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def now():
    return datetime.now(timezone.utc)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    created_at = db.Column(db.DateTime, default=now)


class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.ForeignKey("user.id"), nullable=False)
    project_name = db.Column(db.String(120))
    upload_type = db.Column(db.String(10))
    created_at = db.Column(db.DateTime, default=now)


class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.ForeignKey("project.id"), nullable=False)
    review_score = db.Column(db.Integer)
    summary = db.Column(db.Text)
    details = db.Column(db.JSON)  # metrics and documentation
    created_at = db.Column(db.DateTime, default=now)
    project = db.relationship(Project)
    findings = db.relationship("Finding", cascade="all, delete-orphan")


class Finding(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    review_id = db.Column(db.ForeignKey("review.id"), nullable=False)
    severity = db.Column(db.String(10))
    issue = db.Column(db.Text)
    explanation = db.Column(db.Text)
    suggestion = db.Column(db.Text)
    file_name = db.Column(db.String(200))
    line_number = db.Column(db.Integer)
