import os
from pathlib import Path
from file_manager.file_info import get_file_info

def search_files(folder_path: Path, query: str, recursive: bool = False) -> list:
    """Searches for files matching the query (case-insensitive, partial matching) in the folder.
    
    Returns a list of file info dicts.
    """
    results = []
    if not folder_path.exists() or not folder_path.is_dir():
        return results

    query_lower = query.lower()

    def scan_dir(directory: Path):
        try:
            for item in directory.iterdir():
                if item.is_file():
                    # Check if query is in filename
                    if query_lower in item.name.lower():
                        try:
                            results.append(get_file_info(item))
                        except Exception:
                            pass
                elif item.is_dir() and recursive:
                    # Skip hidden/system folders
                    if not item.name.startswith("."):
                        scan_dir(item)
        except OSError:
            pass

    scan_dir(folder_path)
    return results
