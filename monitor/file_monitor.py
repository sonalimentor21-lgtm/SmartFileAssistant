import time
import threading
from pathlib import Path
from queue import Queue
from file_manager.file_info import get_file_info
from storage.logger import log_event

class FileMonitor(threading.Thread):
    def __init__(self, folder_path: Path, event_queue: Queue, poll_interval: float = 1.5):
        """Initializes the background file monitor thread.
        
        Args:
            folder_path (Path): Directory to monitor.
            event_queue (Queue): Queue to communicate events back to main Tkinter thread.
            poll_interval (float): Polling interval in seconds.
        """
        super().__init__()
        self.folder_path = Path(folder_path)
        self.event_queue = event_queue
        self.poll_interval = poll_interval
        self._stop_event = threading.Event()
        self.daemon = True
        self.snapshot = {} # maps str(path) -> modified_time

    def stop(self):
        """Signals the monitoring loop to terminate."""
        self._stop_event.set()

    def is_stopped(self) -> bool:
        """Returns True if the thread has been requested to stop."""
        return self._stop_event.is_set()

    def run(self):
        """Main monitoring loop running in background thread."""
        log_event(f"Monitor Thread: Started monitoring folder: {self.folder_path}")
        self.event_queue.put({"type": "status", "message": "Monitoring", "folder": str(self.folder_path)})
        
        # Take initial snapshot
        self.snapshot = self._take_snapshot()
        
        # Emit initial stats count event so UI can display stats quickly
        self._emit_stats()

        while not self._stop_event.is_set():
            # Check if directory still exists
            if not self.folder_path.exists() or not self.folder_path.is_dir():
                log_event(f"Monitor Thread Error: Directory {self.folder_path} no longer exists.", "error")
                self.event_queue.put({"type": "error", "message": f"Folder {self.folder_path} does not exist or was removed."})
                break

            try:
                current_snapshot = self._take_snapshot()
                
                # Compare snapshots
                added = set(current_snapshot.keys()) - set(self.snapshot.keys())
                removed = set(self.snapshot.keys()) - set(current_snapshot.keys())
                modified = []
                
                for path_str in set(current_snapshot.keys()) & set(self.snapshot.keys()):
                    if current_snapshot[path_str] != self.snapshot[path_str]:
                        modified.append(path_str)

                # Process changes
                trigger_ui_refresh = False
                
                for path_str in added:
                    p = Path(path_str)
                    if p.is_file():
                        try:
                            info = get_file_info(p)
                            log_event(f"Monitor Thread: New file detected: {p.name}")
                            self.event_queue.put({"type": "file_added", "path": path_str, "info": info})
                            trigger_ui_refresh = True
                        except Exception:
                            # Skip if file was deleted before we could read it
                            pass

                for path_str in removed:
                    log_event(f"Monitor Thread: File removed: {Path(path_str).name}")
                    self.event_queue.put({"type": "file_removed", "path": path_str})
                    trigger_ui_refresh = True

                for path_str in modified:
                    p = Path(path_str)
                    if p.is_file():
                        try:
                            info = get_file_info(p)
                            log_event(f"Monitor Thread: File modified: {p.name}")
                            self.event_queue.put({"type": "file_modified", "path": path_str, "info": info})
                            trigger_ui_refresh = True
                        except Exception:
                            pass

                if trigger_ui_refresh:
                    self._emit_stats(current_snapshot)

                self.snapshot = current_snapshot

            except Exception as e:
                log_event(f"Monitor Thread: Unexpected polling error: {e}", "error")

            # Sleep using wait on event to support fast shutdown
            self._stop_event.wait(self.poll_interval)
            
        log_event(f"Monitor Thread: Stopped monitoring folder: {self.folder_path}")
        self.event_queue.put({"type": "status", "message": "Stopped", "folder": str(self.folder_path)})

    def _take_snapshot(self) -> dict:
        """Returns a snapshot dictionary mapping absolute path strings to mtime."""
        snap = {}
        if not self.folder_path.exists() or not self.folder_path.is_dir():
            return snap
        
        # We only monitor files in the top-level directory or inside direct folders
        # For Phase 1, we monitor the top-level files to keep it simple and clean.
        # Recursively scanning large directories could cause lag.
        try:
            for item in self.folder_path.iterdir():
                if item.is_file():
                    try:
                        snap[str(item.resolve())] = item.stat().st_mtime
                    except OSError:
                        # Handle file accessibility issues
                        pass
        except OSError as e:
            log_event(f"Monitor Thread: Error reading directory list: {e}", "error")
            
        return snap

    def _emit_stats(self, snap: dict = None):
        """Calculates and emits category counts to the event queue."""
        if snap is None:
            snap = self._take_snapshot()
            
        stats = {
            "total": 0,
            "Images": 0,
            "Documents": 0,
            "Videos": 0,
            "Audio": 0,
            "Archives": 0,
            "Others": 0
        }
        
        for path_str in snap.keys():
            stats["total"] += 1
            p = Path(path_str)
            try:
                # Reuse category parsing from file_info
                from file_manager.file_info import get_category
                cat = get_category(p.suffix)
                if cat in stats:
                    stats[cat] += 1
                else:
                    stats["Others"] += 1
            except Exception:
                stats["Others"] += 1
                
        self.event_queue.put({"type": "stats_update", "stats": stats})
