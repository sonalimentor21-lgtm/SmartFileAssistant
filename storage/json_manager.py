import json
from pathlib import Path
from storage.logger import log_event

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CONFIG_FILE = DATA_DIR / "config.json"
HISTORY_FILE = DATA_DIR / "chat_history.json"

DEFAULT_CONFIG = {
    "monitor_folder": "",
    "auto_organize": False
}

def ensure_data_dir():
    """Ensures data directory exists."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

def load_config() -> dict:
    """Loads settings from config.json, returning defaults if file does not exist or is corrupt."""
    ensure_data_dir()
    if not CONFIG_FILE.exists():
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()
    
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        log_event(f"Error loading config.json: {e}. Resetting to defaults.", "warning")
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()

def save_config(config: dict):
    """Saves settings to config.json."""
    ensure_data_dir()
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4)
    except Exception as e:
        log_event(f"Error saving config.json: {e}", "error")

def load_chat_history() -> list:
    """Loads chat history list from chat_history.json."""
    ensure_data_dir()
    if not HISTORY_FILE.exists():
        return []
    
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        log_event(f"Error loading chat_history.json: {e}. Returning empty history.", "warning")
        return []

def save_chat_history(history: list):
    """Saves chat history list to chat_history.json. Keeps only last 100 entries to prevent bloat."""
    ensure_data_dir()
    try:
        # Keep only the last 100 entries
        trimmed_history = history[-100:]
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(trimmed_history, f, indent=4)
    except Exception as e:
        log_event(f"Error saving chat_history.json: {e}", "error")
