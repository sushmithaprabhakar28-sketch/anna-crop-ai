from flask import Flask, render_template, jsonify, request
from config import Config
from database.db import close_db, init_db
from database.seed import seed_database
from routes.pages import pages_bp
from routes.api import api_bp
from services.security import get_current_user
from services.ml_service import ml_service


def create_app() -> Flask:
    Config.ensure_directories()
    init_db()
    seed_database()

    app = Flask(__name__)
    app.config.from_object(Config)

    app.teardown_appcontext(close_db)
    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)

    @app.errorhandler(413)
    def too_large(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Uploaded file is too large (maximum 10 MB)."}), 413
        return render_template(
            "error.html",
            code=413,
            message="Uploaded image exceeds the 10 MB limit.",
            current_user=get_current_user(),
            ml_status=ml_service.status(),
        ), 413

    @app.errorhandler(404)
    def not_found(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "API endpoint not found."}), 404
        return render_template(
            "error.html",
            code=404,
            message="The page you are looking for does not exist.",
            current_user=get_current_user(),
            ml_status=ml_service.status(),
        ), 404

    @app.errorhandler(500)
    def server_error(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "An unexpected server error occurred."}), 500
        return render_template(
            "error.html",
            code=500,
            message="Something went wrong while processing your request.",
            current_user=get_current_user(),
            ml_status=ml_service.status(),
        ), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
