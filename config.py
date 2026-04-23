# -*- coding: utf-8 -*-
"""
Configuration management for Sincronizador XML.
Stores settings in %APPDATA%\SincronizadorXML\config.json
"""

import os
import sys
import json
import threading

def get_app_dir():
    """Get the directory where the executable/script is located."""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

CONFIG_DIR = get_app_dir()
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")

_lock = threading.Lock()

DEFAULT_CONFIG = {
    "amsoft_paths": [],
    "accountant_email": "",
    "smtp": {
        "server": "",
        "port": 587,
        "tls": True,
        "username": "",
        "password": ""
    },
    "last_sent": {}
}


def _ensure_dir():
    """Ensure the config directory exists."""
    if not os.path.exists(CONFIG_DIR):
        os.makedirs(CONFIG_DIR)


def load():
    """Load configuration from disk. Returns default config if file doesn't exist."""
    with _lock:
        if not os.path.exists(CONFIG_FILE):
            return dict(DEFAULT_CONFIG)
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            # Merge with defaults to ensure all keys exist
            merged = dict(DEFAULT_CONFIG)
            merged.update(data)
            if "smtp" in data:
                smtp = dict(DEFAULT_CONFIG["smtp"])
                smtp.update(data["smtp"])
                merged["smtp"] = smtp
            if "last_sent" not in merged:
                merged["last_sent"] = {}
            return merged
        except (json.JSONDecodeError, IOError):
            return dict(DEFAULT_CONFIG)


def save(config):
    """Save configuration to disk."""
    with _lock:
        _ensure_dir()
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)


def is_configured(config=None):
    """Check if the minimum required configuration is set."""
    if config is None:
        config = load()
    return (
        len(config.get("amsoft_paths", [])) > 0
        and config.get("accountant_email", "").strip() != ""
        and config.get("smtp", {}).get("server", "").strip() != ""
        and config.get("smtp", {}).get("username", "").strip() != ""
        and config.get("smtp", {}).get("password", "").strip() != ""
    )


def get_last_sent(config, amsoft_path):
    """Get the last sent period for an AMSOFT path (e.g., '202603')."""
    return config.get("last_sent", {}).get(amsoft_path)


def set_last_sent(config, amsoft_path, period):
    """Set the last sent period for an AMSOFT path and save."""
    if "last_sent" not in config:
        config["last_sent"] = {}
    config["last_sent"][amsoft_path] = period
    save(config)
