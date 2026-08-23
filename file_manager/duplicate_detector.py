import hashlib
from pathlib import Path
from storage.logger import log_event

def calculate_sha256(filepath: Path, chunk_size: int = 65536) -> str:
    """Calculates the SHA-256 hash of a file in chunks to avoid blocking/memory issues."""
    hasher = hashlib.sha256()
    try:
        with open(filepath, "rb") as f:
            for byte_block in iter(lambda: f.read(chunk_size), b""):
                hasher.update(byte_block)
        return hasher.hexdigest()
    except Exception as e:
        log_event(f"Error calculating hash for {filepath}: {e}", "error")
        return ""

def find_duplicates(file_paths: list) -> dict:
    """Scans a list of file paths and identifies duplicates based on SHA-256 hash.
    
    Returns a dict mapping hash -> list of file paths that have this hash (only for hashes with > 1 file).
    """
    hash_map = {}
    duplicates = {}
    
    for path_str in file_paths:
        path = Path(path_str)
        if not path.is_file():
            continue
            
        file_hash = calculate_sha256(path)
        if not file_hash:
            continue
            
        if file_hash in hash_map:
            hash_map[file_hash].append(path_str)
        else:
            hash_map[file_hash] = [path_str]
            
    # Filter only duplicates (hashes with more than one file)
    for file_hash, paths in hash_map.items():
        if len(paths) > 1:
            duplicates[file_hash] = paths
            
    return duplicates
