import os
from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from config import Config
from models import db
from routes.auth import auth
from routes.review import reviews


def create_app(overrides=None):
    app = Flask(__name__)

    app.config.from_object(Config)
    app.config.update(overrides or {})

    CORS(
        app,
        origins=os.getenv(
            "FRONTEND_URL",
            "http://localhost:5173"
        ).rstrip("/")
    )

    db.init_app(app)
    JWTManager(app)

    app.register_blueprint(auth, url_prefix="/api")
    app.register_blueprint(reviews, url_prefix="/api/reviews")

    @app.get("/health")
    def health():
        return jsonify(
            status="healthy",
            message="AI Code Review Assistant backend is running"
        ), 200

    app.register_error_handler(
        404,
        lambda e: (jsonify(error="Not found"), 404)
    )

    app.register_error_handler(
        413,
        lambda e: (jsonify(error="Upload is over 1 MB"), 413)
    )

    with app.app_context():
        db.create_all()

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True, port=5000)