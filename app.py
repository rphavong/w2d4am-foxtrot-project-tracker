"""Entry point for the Foxtrot Project Tracker JSON API.

Run it with:  python app.py
"""
import os

from dotenv import load_dotenv
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from models import db
from routes import api

# Read DATABASE_URL (and anything else) from the .env file into os.environ.
load_dotenv()


def create_app(database_url=None):
    """Build and return a configured Flask app.

    database_url lets tests point the app at a separate test database.
    """
    app = Flask(__name__)

    url = database_url or os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set. Copy .env.example to .env first.")
    # Plan risk: plain postgresql:// makes SQLAlchemy look for psycopg2,
    # but this project installs psycopg (version 3).
    if not url.startswith("postgresql+psycopg://"):
        raise RuntimeError(
            "DATABASE_URL must start with 'postgresql+psycopg://' "
            "(this project uses psycopg 3, not psycopg2)."
        )
    app.config["SQLALCHEMY_DATABASE_URI"] = url

    db.init_app(app)
    app.register_blueprint(api)

    # Return errors as JSON (e.g. {"error": "Not Found", ...}) instead of HTML.
    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return jsonify({"error": error.name, "message": error.description}), error.code

    return app


if __name__ == "__main__":
    create_app().run(debug=True, port=8000)
