"""Flask application factory."""

import os

import server.compat  # noqa: F401  # must run before Flask/Werkzeug import

from flask import Flask
from flask_migrate import Migrate

from server.config import Config, sqlite_path
from server.models import db
from server.routes.exercises import exercises_bp
from server.routes.workouts import workouts_bp


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.json.sort_keys = False

    database_path = sqlite_path(app.config.get("SQLALCHEMY_DATABASE_URI", ""))
    if database_path:
        folder = os.path.dirname(database_path)
        if folder:
            os.makedirs(folder, exist_ok=True)

    db.init_app(app)
    if not app.config.get("TESTING"):
        Migrate(app, db)

    app.register_blueprint(workouts_bp)
    app.register_blueprint(exercises_bp)

    @app.get("/")
    def index():
        return {
            "name": "Workout Application Backend",
            "endpoints": [
                "GET /workouts",
                "GET /workouts/<id>",
                "POST /workouts",
                "DELETE /workouts/<id>",
                "POST /workouts/<id>/exercises",
                "GET /exercises",
                "GET /exercises/<id>",
                "POST /exercises",
                "DELETE /exercises/<id>",
            ],
        }

    @app.errorhandler(404)
    def not_found(_err):
        return {"error": "Resource not found."}, 404

    @app.errorhandler(405)
    def method_not_allowed(_err):
        return {"error": "That method is not supported on this endpoint."}, 405

    @app.errorhandler(500)
    def server_error(_err):
        return {"error": "Internal server error."}, 500

    return app


app = create_app()
