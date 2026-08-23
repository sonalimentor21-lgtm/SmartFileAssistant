import shutil
from pathlib import Path
from file_manager.file_info import get_category
from storage.logger import log_event

CATEGORIES = ["Images", "Documents", "Videos", "Audio", "Archives", "Others"]

def organize_folder(folder_path: Path, dry_run: bool = False) -> list:
    """Organizes files in the given folder_path by moving them into subfolders based on category.
    
    Args:
        folder_path (Path): Path of the folder to organize.
        dry_run (bool): If True, only returns the list of planned moves without executing them.
        
    Returns:
        list: A list of dicts with keys 'file', 'from', 'to', and 'status' indicating planned/completed operations.
    """
    moves_log = []
    
    if not folder_path.exists() or not folder_path.is_dir():
        log_event(f"Organizer failed: {folder_path} is not a valid directory.", "error")
        return moves_log

    # Create category folders if not in dry_run
    if not dry_run:
        for cat in CATEGORIES:
            (folder_path / cat).mkdir(exist_ok=True)

    # Scan top-level files in the folder (do not organize files already in subdirectories)
    for path in folder_path.iterdir():
        if path.is_file():
            # Skip application-specific files if they happen to be in the folder
            if path.name in ["config.json", "chat_history.json", "activity.log"]:
                continue
                
            category = get_category(path.suffix)
            dest_dir = folder_path / category
            dest_path = dest_dir / path.name
            
            # If the destination path is the same as the current path, skip (e.g. file is somehow already there, though iterdir wouldn't do this for subdirs)
            if path.parent.name == category:
                continue

            move_info = {
                "filename": path.name,
                "from": str(path.resolve()),
                "to": str(dest_path.resolve()),
                "category": category,
                "status": "pending"
            }
            
            if not dry_run:
                try:
                    # In case a file with the same name already exists in destination
                    # to prevent overwriting, generate a unique name
                    final_dest = dest_path
                    counter = 1
                    while final_dest.exists():
                        name_stem = path.stem
                        suffix = path.suffix
                        final_dest = dest_dir / f"{name_stem}_{counter}{suffix}"
                        counter += 1
                    
                    shutil.move(str(path), str(final_dest))
                    move_info["to"] = str(final_dest.resolve())
                    move_info["status"] = "moved"
                    log_event(f"Organizer: Moved {path.name} to {final_dest.relative_to(folder_path)}")
                except Exception as e:
                    move_info["status"] = f"error: {str(e)}"
                    log_event(f"Organizer error moving {path.name}: {e}", "error")
            else:
                move_info["status"] = "planned"

            moves_log.append(move_info)
            
    return moves_log
