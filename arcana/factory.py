"""Builds the Flask application."""
from flask import Flask

import config
from arcana.settings import ROOT_DIR
from arcana.web import api, download, pages, stream
from arcana.web.security import security_headers

BLUEPRINTS = (pages.bp, stream.bp, api.bp, download.bp)


def create_app() -> Flask:
    """The Flask app, with every route registered.
    Its root is the project folder, so templates/ and static/ are found there."""
    app = Flask("arcana_proxy", root_path=ROOT_DIR)
    app.config["MAX_CONTENT_LENGTH"] = config.MAX_REQUEST_BYTES
    app.after_request(security_headers)
    for blueprint in BLUEPRINTS:
        app.register_blueprint(blueprint)
    return app
