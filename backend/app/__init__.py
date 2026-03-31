import os

from flask import Flask
from flask_cors import CORS

from .extensions import db
from .routes import api


def create_app(testing: bool = False):
    app = Flask(__name__)

    db_url = os.getenv("DATABASE_URL", "sqlite:///gym_brain.db")
    if testing:
        db_url = "sqlite:///:memory:"

    app.config.update(
        SQLALCHEMY_DATABASE_URI=db_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )

    CORS(app)
    db.init_app(app)
    app.register_blueprint(api)

    with app.app_context():
        db.create_all()

    @app.get("/health")
    def health():
        return {"status": "ok", "waba_token_configured": bool(os.getenv("WABA_TOKEN"))}

    return app
