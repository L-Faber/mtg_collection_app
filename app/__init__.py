from __future__ import annotations

import logging
from pathlib import Path
from threading import Thread
from time import sleep

from dotenv import load_dotenv
from flask import Flask

from .config import get_config
from .models import db
from .services.file_watcher import FileWatcher

load_dotenv()

watcher_thread: Thread | None = None


def create_app(config_name: str | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    cfg = get_config(config_name)
    app.config.from_object(cfg)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app)

    with app.app_context():
        from .models import Card, PriceHistory  # noqa: F401 - import necessario per la creazione delle tabelle

        db.create_all()

    from .routes.dashboard import dashboard_bp
    from .api.cards import cards_bp
    from .api.prices import prices_bp

    app.register_blueprint(dashboard_bp)
    app.register_blueprint(cards_bp, url_prefix="/api/cards")
    app.register_blueprint(prices_bp, url_prefix="/api/prices")

    start_watcher(app)

    return app


def start_watcher(app: Flask) -> None:
    global watcher_thread

    if watcher_thread and watcher_thread.is_alive():
        return

    def run_watcher():
        with app.app_context():
            watcher = FileWatcher(
                csv_dir=app.config["DELVERLENS_CSV_DIR"],
                imported_subdir=app.config["IMPORTED_SUBDIR"],
                interval=app.config["FILE_WATCH_INTERVAL"],
            )
            while True:
                try:
                    watcher.scan_and_process()
                except Exception as exc:  # pragma: no cover / ignorato nei test
                    logging.exception("Errore del file watcher: %s", exc)
                sleep(app.config["FILE_WATCH_INTERVAL"])

    watcher_thread = Thread(target=run_watcher, daemon=True)
    watcher_thread.start()
