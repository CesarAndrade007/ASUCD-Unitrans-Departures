import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask

from .predictions import FeedCache, GTFS_URL
from .routes import main

def create_app(test_config=None):
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")

    app = Flask(__name__)

    app.config.from_mapping(
        SWIFTLY_AGENCY_KEY=os.getenv("SWIFTLY_AGENCY_KEY") or "unitrans",
        SWIFTLY_API_KEY=os.getenv("SWIFTLY_API_KEY", "").strip(),
        API_GATEWAY=os.getenv("SWIFTLY_API_GATEWAY"),
        GTFS_SOURCE=os.getenv("GTFS_SOURCE") or GTFS_URL,
        MEMORIAL_UNION_STOP_IDS=os.getenv("MEMORIAL_UNION_STOP_IDS", ""),
        SILO_STOP_IDS=os.getenv("SILO_STOP_IDS", ""),
        TERMINAL_STOP_IDS=os.getenv("TERMINAL_STOP_IDS", ""),
    )
    
    if test_config:
        app.config.update(test_config)
    
    app.extensions["departure_feeds"] = FeedCache()
    app.register_blueprint(main)
    return app