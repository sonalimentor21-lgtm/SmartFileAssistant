import os
from pathlib import Path
import datetime

# Category mappings
EXTENSIONS_MAP = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".webp"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".xlsx", ".xls", ".pptx", ".ppt", ".csv", ".rtf", ".odt"},
    "Videos": {".mp4", ".avi", ".mkv", ".mov", ".flv", ".wmv", ".mpeg"},
    "Audio": {".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2"}
}

def get_category(extension: str) -> str:
    """Returns the category name based on the lowercase file extension."""
    ext = extension.lower()
    for category, extensions in EXTENSIONS_MAP.items():
        if ext in extensions:
            return category
    return "Others"

def get_file_info(filepath: Path) -> dict:
    """Collects and returns structured metadata for a given file path.
    
    Returns a dict with:
        filename: str
        extension: str (e.g. '.pdf')
        size: int (bytes)
        full_path: str
        category: str
        modified_time: float (timestamp)
        modified_time_str: str (formatted datetime)
    """
    try:
        stat = filepath.stat()
        mtime = stat.st_mtime
        mtime_str = datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
        ext = filepath.suffix
        
        return {
            "filename": filepath.name,
            "extension": ext,
            "size": stat.st_size,
            "full_path": str(filepath.resolve()),
            "category": get_category(ext),
            "modified_time": mtime,
            "modified_time_str": mtime_str
        }
    except Exception as e:
        # Return partial info or raise if appropriate
        raise OSError(f"Failed to read file info for {filepath}: {e}")
