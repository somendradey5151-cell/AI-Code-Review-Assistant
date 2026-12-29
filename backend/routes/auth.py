import os
import bcrypt
import smtplib

from email.message import EmailMessage

from flask import (
    Blueprint,
    request,
    jsonify,
    current_app
)

from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity
)

from itsdangerous import (
    URLSafeTimedSerializer,
    SignatureExpired,
    BadSignature
)

from models import db, User

auth = Blueprint("auth", __name__)


def hashed(password):
    return bcrypt.hashpw(
        password.encode(),
        bcrypt.gensalt()
    ).decode()


def reset_serializer():
    return URLSafeTimedSerializer(
        current_app.config["SECRET_KEY"],
        salt="password-reset"
    )


def send_reset_email(email, token):
    frontend_url = os.getenv(
        "FRONTEND_URL",
        "http://localhost:5173"
    )

    reset_link = (
        f"{frontend_url}/?reset_token={token}"
    )

    message = EmailMessage()
    message["Subject"] = "Reset Your Code Review Assistant Password"
    message["From"] = os.getenv("MAIL_USERNAME")
    message["To"] = email

    message.set_content(
        f"""
Hello,

We received a request to reset your password.

Click the link below to create a new password:

{reset_link}

This link expires in 15 minutes.

If you did not request this password reset, you can ignore this email.

Regards,
AI Code Review Assistant
"""
    )

    with smtplib.SMTP(
        os.getenv("MAIL_SERVER", "smtp.gmail.com"),
        int(os.getenv("MAIL_PORT", "587"))
    ) as server:

        server.starttls()

        server.login(
            os.getenv("MAIL_USERNAME"),
            os.getenv("MAIL_PASSWORD")
        )

        server.send_message(message)


@auth.post("/register")
def register():
    d = request.get_json(silent=True) or {}

    email = d.get("email", "").strip().lower()
    pw = d.get("password", "")

    if "@" not in email or not 8 <= len(pw.encode()) <= 72:
        return jsonify(
            error="Enter a valid email and a password of 8 to 72 characters"
        ), 400

    if User.query.filter_by(email=email).first():
        return jsonify(error="That email is already registered"), 409

    user = User(
        name=d.get("name") or email.split("@")[0],
        email=email,
        password_hash=hashed(pw)
    )

    db.session.add(user)
    db.session.commit()

    return jsonify(
        token=create_access_token(identity=str(user.id))
    ), 201


@auth.post("/login")
def login():
    d = request.get_json(silent=True) or {}

    email = d.get("email", "").strip().lower()
    user = User.query.filter_by(email=email).first()

    pw = d.get("password", "").encode()

    if (
        not user
        or len(pw) > 72
        or not bcrypt.checkpw(pw, user.password_hash.encode())
    ):
        return jsonify(error="Wrong email or password"), 401

    return jsonify(
        token=create_access_token(identity=str(user.id))
    )


@auth.post("/forgot-password")
def forgot_password():
    d = request.get_json(silent=True) or {}

    email = d.get("email", "").strip().lower()

    user = User.query.filter_by(email=email).first()

    # Always return the same response to avoid revealing
    # whether an email address has an account.
    response = jsonify(
        message="If an account exists with that email, a password reset link will be sent."
    )

    if not user:
        return response, 200

    try:
        token = reset_serializer().dumps({
            "user_id": user.id,
            "password_hash": user.password_hash
        })

        send_reset_email(email, token)

    except Exception:
        current_app.logger.exception(
            "Password reset email could not be sent"
        )

        return jsonify(
            error="Unable to send the reset email. Please try again later."
        ), 500

    return response, 200


@auth.post("/reset-password")
def reset_password():
    d = request.get_json(silent=True) or {}

    token = d.get("token", "")
    new_password = d.get("password", "")

    if not token:
        return jsonify(error="Invalid or missing reset token"), 400

    if not 8 <= len(new_password.encode()) <= 72:
        return jsonify(
            error="Password must be 8 to 72 characters"
        ), 400

    try:
        data = reset_serializer().loads(
            token,
            max_age=900
        )

    except SignatureExpired:
        return jsonify(
            error="This reset link has expired. Please request another one."
        ), 400

    except BadSignature:
        return jsonify(
            error="Invalid password reset link"
        ), 400

    user = db.session.get(User, data.get("user_id"))

    if not user or user.password_hash != data.get("password_hash"):
        return jsonify(
            error="This reset link is no longer valid. Please request another one."
        ), 400

    user.password_hash = hashed(new_password)

    db.session.commit()

    return jsonify(
        message="Password successfully reset. You can now log in."
    ), 200


@auth.get("/profile")
@jwt_required()
def get_profile():
    user = db.get_or_404(
        User,
        int(get_jwt_identity())
    )

    return jsonify(
        name=user.name,
        email=user.email
    )


@auth.put("/profile")
@jwt_required()
def profile():
    d = request.get_json(silent=True) or {}

    user = db.get_or_404(
        User,
        int(get_jwt_identity())
    )

    user.name = d.get("name") or user.name

    if d.get("password"):
        if not 8 <= len(d["password"].encode()) <= 72:
            return jsonify(
                error="Password must be 8 to 72 characters"
            ), 400

        user.password_hash = hashed(d["password"])

    db.session.commit()

    return jsonify(name=user.name)
