import os
from flask import Flask, render_template, send_from_directory
from flask_cors import CORS
from app.config import Config
from app.database.db import db

def create_app(config_class=Config):
    # Set templates and static paths to the root folder (relative to the app/ directory)
    app = Flask(
        __name__,
        template_folder='../templates',
        static_folder='../static'
    )
    app.config.from_object(config_class)

    # Initialize CORS
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Initialize Database
    db.init_app(app)
    with app.app_context():
        db.create_all()

    # Register blueprints
    from app.routes.api import api_bp
    from app.routes.views import views_bp
    
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(views_bp)

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('index.html'), 404

    return app
