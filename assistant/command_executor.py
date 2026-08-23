import os
import sys
import subprocess
from pathlib import Path
from assistant.file_search import search_files
from file_manager.organizer import organize_folder
from file_manager.duplicate_detector import find_duplicates
from file_manager.file_info import get_category, get_file_info
from storage.logger import log_event

def open_file_default(filepath: str):
    """Opens a file using the operating system's default application."""
    if sys.platform.startswith('win'):
        os.startfile(filepath)
    elif sys.platform.startswith('darwin'):
        subprocess.call(('open', filepath))
    else:
        subprocess.call(('xdg-open', filepath))

def execute_command(command: dict, monitor_folder: str) -> dict:
    """Executes a parsed command and returns a response dictionary.
    
    Args:
        command (dict): Parsed command containing 'action' and optional 'query'.
        monitor_folder (str): Current monitored folder path.
        
    Returns:
        dict: Response containing 'success' (bool), 'message' (str), and optional 'data' (any).
    """
    action = command.get("action", "unknown")
    query = command.get("query", "").strip()
    
    if not monitor_folder:
        return {
            "success": False,
            "message": "No folder is currently being monitored. Please select a folder first."
        }
        
    folder_path = Path(monitor_folder)
    if not folder_path.exists() or not folder_path.is_dir():
        return {
            "success": False,
            "message": f"Monitored folder '{monitor_folder}' does not exist or is invalid."
        }

    log_event(f"Executor: Executing action '{action}' with query '{query}'")

    if action == "open":
        # Search files matching the query
        matches = search_files(folder_path, query, recursive=True)
        if not matches:
            # File is not there, so let's create it in the root folder_path
            new_filename = query
            new_file_path = folder_path / new_filename
            if not new_file_path.suffix:
                new_file_path = folder_path / f"{new_filename}.txt"
            try:
                new_file_path.touch()
                log_event(f"Executor: File not found. Created empty file: {new_file_path.name}")
                # Open the newly created file
                open_file_default(str(new_file_path.resolve()))
                return {
                    "success": True,
                    "message": f"Could not find '{query}'. Created and opened a new file '{new_file_path.name}'."
                }
            except Exception as e:
                return {
                    "success": False,
                    "message": f"Could not find '{query}' and failed to create a new file: {e}"
                }
        
        # If exactly one match or we can pick the best match
        # Let's check for an exact match first, then fall back to the first match
        exact_matches = [m for m in matches if m["filename"].lower() == query.lower()]
        best_match = exact_matches[0] if exact_matches else matches[0]
        
        filepath = best_match["full_path"]
        try:
            open_file_default(filepath)
            log_event(f"Executor: Opened file: {best_match['filename']}")
            return {
                "success": True,
                "message": f"Found '{best_match['filename']}'. Opening file...",
                "data": best_match
            }
        except Exception as e:
            log_event(f"Executor: Error opening file {filepath}: {e}", "error")
            return {
                "success": False,
                "message": f"Error opening file '{best_match['filename']}': {e}"
            }

    elif action == "create":
        if not query:
            return {
                "success": False,
                "message": "Please specify a filename to create."
            }
        
        new_file_path = folder_path / query
        if not new_file_path.suffix:
            new_file_path = folder_path / f"{query}.txt"
            
        try:
            if new_file_path.exists():
                return {
                    "success": True,
                    "message": f"File '{new_file_path.name}' already exists at: {new_file_path}"
                }
            new_file_path.touch()
            log_event(f"Executor: Created file: {new_file_path.name}")
            return {
                "success": True,
                "message": f"Successfully created empty file '{new_file_path.name}' at: {new_file_path}"
            }
        except Exception as e:
            log_event(f"Executor: Error creating file {new_file_path}: {e}", "error")
            return {
                "success": False,
                "message": f"Error creating file '{new_file_path.name}': {e}"
            }

    elif action == "read":
        # Search files matching the query
        matches = search_files(folder_path, query, recursive=True)
        if not matches:
            # File is not there, let's create it and read it (it will be empty)
            new_filename = query
            new_file_path = folder_path / new_filename
            if not new_file_path.suffix:
                new_file_path = folder_path / f"{new_filename}.txt"
            try:
                new_file_path.touch()
                log_event(f"Executor: File to read not found. Created empty file: {new_file_path.name}")
                return {
                    "success": True,
                    "message": f"Could not find '{query}'. Created a new file '{new_file_path.name}'. File is currently empty."
                }
            except Exception as e:
                return {
                    "success": False,
                    "message": f"Could not find '{query}' and failed to create it: {e}"
                }
        
        exact_matches = [m for m in matches if m["filename"].lower() == query.lower()]
        best_match = exact_matches[0] if exact_matches else matches[0]
        filepath = Path(best_match["full_path"])
        category = best_match["category"]

        # If it is a binary/media type (Images, Videos, Audio, Archives), don't read as text
        if category in ["Images", "Videos", "Audio", "Archives"]:
            # If it's an image, let the user know they can open it
            if category == "Images":
                try:
                    open_file_default(str(filepath))
                    log_event(f"Executor: Opened image file instead of reading: {best_match['filename']}")
                    return {
                        "success": True,
                        "message": f"'{best_match['filename']}' is an image file. Opened the image for you."
                    }
                except Exception as e:
                    return {
                        "success": False,
                        "message": f"'{best_match['filename']}' is an image file, but failed to open it: {e}"
                    }
            return {
                "success": False,
                "message": f"'{best_match['filename']}' is in category '{category}' and cannot be read as text. Would you like to open it instead?"
            }

        # Otherwise, try reading as text
        try:
            # Let's read first 1000 characters to prevent crashing UI
            with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                content = f.read(1000)
            
            suffix = ""
            if filepath.stat().st_size > 1000:
                suffix = "\n... [truncated]"
                
            return {
                "success": True,
                "message": f"Reading '{best_match['filename']}':\n---\n{content}{suffix}\n---"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Error reading file '{best_match['filename']}': {e}"
            }

    elif action == "search":
        matches = search_files(folder_path, query, recursive=True)
        if not matches:
            return {
                "success": True,
                "message": f"No files found matching '{query}'.",
                "data": []
            }
        
        msg = f"Found {len(matches)} file(s) matching '{query}':\n"
        for i, m in enumerate(matches[:15], 1):
            msg += f"{i}. {m['filename']} ({m['category']}) - {m['full_path']}\n"
        if len(matches) > 15:
            msg += f"... and {len(matches) - 15} more."
            
        log_event(f"Executor: Search performed for '{query}', found {len(matches)} matches.")
        return {
            "success": True,
            "message": msg,
            "data": matches
        }

    elif action == "show":
        # Check query against categories
        # Norm query (e.g. "pdfs" -> "Documents")
        norm_query = query.lower()
        target_category = None
        
        if norm_query in ["pdf", "pdfs", "doc", "docs", "document", "documents"]:
            target_category = "Documents"
        elif norm_query in ["image", "images", "photo", "photos", "picture", "pictures"]:
            target_category = "Images"
        elif norm_query in ["video", "videos", "movie", "movies"]:
            target_category = "Videos"
        elif norm_query in ["audio", "audios", "sound", "sounds", "music"]:
            target_category = "Audio"
        elif norm_query in ["zip", "zips", "archive", "archives", "compressed"]:
            target_category = "Archives"
        elif norm_query in ["others", "other"]:
            target_category = "Others"

        if not target_category:
            return {
                "success": False,
                "message": f"Unknown category '{query}'. Supported categories: Images, Documents, Videos, Audio, Archives, Others."
            }

        # Gather files belonging to target category
        category_files = []
        try:
            for item in folder_path.rglob("*"):
                if item.is_file():
                    # Check if it's in the category folders or skips application files
                    if item.name in ["config.json", "chat_history.json", "activity.log"]:
                        continue
                    if get_category(item.suffix) == target_category:
                        category_files.append(item)
        except OSError as e:
            return {
                "success": False,
                "message": f"Error scanning files for category '{target_category}': {e}"
            }

        if not category_files:
            return {
                "success": True,
                "message": f"No files found in category '{target_category}'.",
                "data": []
            }

        msg = f"Files in category '{target_category}' ({len(category_files)}):\n"
        for i, item in enumerate(category_files[:15], 1):
            msg += f"{i}. {item.name}\n"
        if len(category_files) > 15:
            msg += f"... and {len(category_files) - 15} more."
            
        return {
            "success": True,
            "message": msg,
            "data": [str(p.resolve()) for p in category_files]
        }

    elif action == "scan":
        # Scan now: triggers full directory check, checks statistics, detects duplicates
        try:
            all_files = []
            for item in folder_path.rglob("*"):
                if item.is_file():
                    if item.name in ["config.json", "chat_history.json", "activity.log"]:
                        continue
                    all_files.append(str(item.resolve()))

            duplicates = find_duplicates(all_files)
            
            msg = f"Full scan completed. Checked {len(all_files)} file(s).\n"
            if duplicates:
                msg += f"\n⚠️ Found {len(duplicates)} set(s) of duplicate files:\n"
                for i, (fhash, paths) in enumerate(duplicates.items(), 1):
                    msg += f"Set {i} (Hash: {fhash[:8]}...):\n"
                    for p in paths:
                        msg += f" - {Path(p).name} ({p})\n"
            else:
                msg += "No duplicate files found."
                
            log_event("Executor: Triggered manual directory scan.")
            return {
                "success": True,
                "message": msg,
                "data": {
                    "total_files": len(all_files),
                    "duplicates": duplicates
                }
            }
        except Exception as e:
            log_event(f"Executor: Error during scan: {e}", "error")
            return {
                "success": False,
                "message": f"Scan failed: {e}"
            }

    elif action == "organize":
        # Run organizer
        try:
            moves = organize_folder(folder_path, dry_run=False)
            if not moves:
                msg = "No files needed organization."
            else:
                msg = f"Successfully organized {len(moves)} file(s):\n"
                for m in moves:
                    msg += f" - Moved '{m['filename']}' to '{m['category']}/'\n"
            log_event("Executor: Organized files.")
            return {
                "success": True,
                "message": msg,
                "data": moves
            }
        except Exception as e:
            log_event(f"Executor: Error organizing folder: {e}", "error")
            return {
                "success": False,
                "message": f"Organization failed: {e}"
            }

    else:
        return {
            "success": False,
            "message": f"I parsed your command but '{action}' is not supported yet in Phase 1."
        }
