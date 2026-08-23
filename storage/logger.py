import logging
import os
from pathlib import Path

# Base directory setup
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LOG_FILE = DATA_DIR / "activity.log"

def setup_logger():
    """Sets up and configures the logger to write to data/activity.log."""
    if not DATA_DIR.exists():
        DATA_DIR.mkdir(parents=True, exist_ok=True)
    
    # Check if log file exists, if not create it
    if not LOG_FILE.exists():
        LOG_FILE.touch()

    # Configure logging
    logger = logging.getLogger("SmartFileAssistant")
    logger.setLevel(logging.INFO)

    # Prevent adding multiple handlers if already initialized
    if not logger.handlers:
        file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
        formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        
        # Also log to console for debugging
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

    return logger

# Initialize once
logger = setup_logger()

def log_event(message: str, level: str = "info"):
    """Logs an event with a specific level."""
    if level.lower() == "error":
        logger.error(message)
    elif level.lower() == "warning":
        logger.warning(message)
    else:
        logger.info(message)

def get_recent_logs(limit: int = 50) -> list:
    """Reads and returns the last 'limit' lines from the activity log file."""
    if not LOG_FILE.exists():
        return []
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            lines = f.readlines()
            return [line.strip() for line in lines[-limit:]]
    except Exception as e:
        print(f"Error reading logs: {e}")
        return []
