from flask import Flask, got_request_exception, request

from app.extensions import csrf, db, login_manager, migrate


def _configure_request_exception_logging(app):
    if app.logger.handlers:
        app.logger.setLevel(app.config.get("DEBUG") and "DEBUG" or "INFO")

    @got_request_exception.connect_via(app)
    def log_request_exception(sender, exception, **extra):
        sender.logger.exception(
            "Unhandled exception for %s %s",
            request.method,
            request.path,
            exc_info=(type(exception), exception, exception.__traceback__),
        )


def create_app(config_object=None):
    app = Flask(__name__)
    if config_object is None:
        from config import Config
        config_object = Config
    app.config.from_object(config_object)

    if not app.config.get("SECRET_KEY"):
        if not app.config.get("TESTING"):
            raise RuntimeError("SECRET_KEY is required. Copy .env.example to .env and configure it.")
        app.config["SECRET_KEY"] = "test-only-secret"

    if not app.config.get("SQLALCHEMY_DATABASE_URI"):
        raise RuntimeError("DATABASE_URL is required. PostgreSQL configuration is required outside tests.")

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    _configure_request_exception_logging(app)

    from app.auth import auth_bp
    from app.main import main_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)

    with app.app_context():
        from app import models  # noqa: F401

    return app
