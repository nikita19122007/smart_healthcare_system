"""Main Flask application entry point for Smart Healthcare – Hospital & Doctor Discovery Portal."""

from pathlib import Path
from flask import Flask, flash, g, redirect, render_template, request, session, url_for
from config import Config
from database.db import db
from routes.admin_routes import admin_bp
from routes.auth_routes import auth_bp
from routes.hospital_routes import hospital_bp
from routes.patient_routes import patient_bp
from routes.public_routes import public_bp
from services.auth import get_csrf_token, load_current_user, validate_csrf
from services.seed import ensure_seed_data
from services.translations import get_lang_text


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    # Initialize database backend (MySQL Community Edition or local SQLite fallback)
    db.init_app(app)

    # Seed reference data & clearly labelled demo hospitals/doctors on first run
    with app.app_context():
        ensure_seed_data(seed_demo=app.config.get("SEED_DEMO_DATA", True))

    # Register request hooks for session user loading and CSRF validation
    @app.before_request
    def _before_request():
        if "lang" not in session:
            session["lang"] = "en"
        load_current_user()
        validate_csrf()

    # Inject global template helpers
    @app.context_processor
    def _inject_globals():
        lang = session.get("lang", "en")
        return {
            "lang": lang,
            "t": lambda key: get_lang_text(key, lang),
            "csrf_token": get_csrf_token,
            "current_user": g.get("current_user"),
            "current_hospital": g.get("current_hospital"),
            "active_db_backend": app.config.get("ACTIVE_DB_BACKEND", "mysql"),
        }

    # Register Blueprints
    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(hospital_bp)
    app.register_blueprint(patient_bp)
    app.register_blueprint(admin_bp)

    # Error handlers
    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html", error=error), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html", error=error), 404

    @app.errorhandler(413)
    def file_too_large(error):
        flash("Uploaded file exceeds the 5 MB size limit.", "danger")
        return redirect(request.referrer or url_for("public.home"))

    @app.errorhandler(500)
    def server_error(error):
        return render_template("errors/500.html", error=error), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
