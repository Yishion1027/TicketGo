from flask import Flask, jsonify
from sqlalchemy import text

from config import Config
from ticketgo.extensions import db


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    from ticketgo import models  # noqa: F401

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/db-check")
    def db_check():
        row = db.session.execute(
            text("SELECT VERSION() AS version, DATABASE() AS database_name")
        ).mappings().one()
        return jsonify(
            {
                "status": "ok",
                "database": row["database_name"],
                "mysql_version": row["version"],
            }
        )

    @app.context_processor
    def inject_current_identity():
        from flask import session

        return {
            "current_identity": {
                "role": session.get("role"),
                "account_id": session.get("account_id"),
                "display_name": session.get("display_name"),
            }
            if session.get("role")
            else None
        }

    from ticketgo.routes.admin_routes import admin_bp
    from ticketgo.routes.auth_routes import auth_bp
    from ticketgo.routes.event_routes import event_bp
    from ticketgo.routes.order_routes import order_bp
    from ticketgo.routes.page_routes import page_bp
    from ticketgo.routes.stats_routes import stats_bp

    app.register_blueprint(page_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(event_bp)
    app.register_blueprint(order_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(stats_bp)

    return app
