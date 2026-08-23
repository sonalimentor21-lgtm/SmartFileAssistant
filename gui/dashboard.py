import queue
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from monitor.file_monitor import FileMonitor
from gui.chat_ui import ChatUI
from storage.json_manager import load_config, save_config
from storage.logger import get_recent_logs, log_event

class Dashboard(ttk.Frame):
    def __init__(self, root):
        """Initializes the main Dashboard layout and style."""
        super().__init__(root)
        self.root = root
        self.event_queue = queue.Queue()
        self.monitor_thread = None
        self.config = load_config()
        
        self._setup_style()
        self._create_widgets()
        
        # Start queue polling
        self.root.after(100, self.process_queue)

        # Restore folder from config and auto start monitor if saved
        saved_folder = self.config.get("monitor_folder", "")
        if saved_folder:
            self.folder_var.set(saved_folder)
            self.start_monitoring()
        else:
            # Default to Downloads folder
            downloads_folder = str(Path.home() / "Downloads")
            if Path(downloads_folder).exists():
                self.folder_var.set(downloads_folder)
                self.config["monitor_folder"] = downloads_folder
                save_config(self.config)

    def _setup_style(self):
        """Configures clean styles for the dashboard."""
        self.style = ttk.Style()
        self.style.theme_use("clam")
        
        # Dark Theme Palette
        self.style.configure(".", background="#212121", foreground="#ffffff", fieldbackground="#2d2d2d")
        self.style.configure("TFrame", background="#212121")
        self.style.configure("TLabel", background="#212121", foreground="#ffffff")
        self.style.configure("TLabelframe", background="#212121", foreground="#00e676", bordercolor="#424242")
        self.style.configure("TLabelframe.Label", background="#212121", foreground="#00e676", font=("Segoe UI", 10, "bold"))
        self.style.configure("TButton", background="#424242", foreground="#ffffff", borderwidth=1, focuscolor="none")
        self.style.map("TButton", background=[("active", "#616161")])
        self.style.configure("Status.TLabel", font=("Segoe UI", 11, "bold"))

    def _create_widgets(self):
        # Grid layout configuration
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)
        self.rowconfigure(2, weight=0)

        # 1. Title bar
        title_label = ttk.Label(self, text="🛡 SMART FILE ASSISTANT", font=("Segoe UI", 16, "bold"), foreground="#00e676")
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 10), sticky="w")

        # 2. Left Panel: File Monitor Config & Stats
        monitor_frame = ttk.LabelFrame(self, text="📁 FILE MONITOR")
        monitor_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 5), pady=5)
        monitor_frame.columnconfigure(1, weight=1)

        # Folder selection
        ttk.Label(monitor_frame, text="Folder:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.folder_var = tk.StringVar()
        folder_entry = ttk.Entry(monitor_frame, textvariable=self.folder_var, state="readonly", width=30)
        folder_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        
        select_btn = ttk.Button(monitor_frame, text="Browse...", command=self.browse_folder)
        select_btn.grid(row=0, column=2, padx=5, pady=5)

        # Status indicator
        ttk.Label(monitor_frame, text="Status:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.status_var = tk.StringVar(value="Stopped")
        self.status_label = ttk.Label(monitor_frame, textvariable=self.status_var, style="Status.TLabel", foreground="#ff1744")
        self.status_label.grid(row=1, column=1, padx=5, pady=5, sticky="w")

        # Statistics Labels Frame
        stats_frame = ttk.LabelFrame(monitor_frame, text="Statistics")
        stats_frame.grid(row=2, column=0, columnspan=3, padx=5, pady=5, sticky="ew")
        stats_frame.columnconfigure(1, weight=1)

        self.stat_vars = {
            "total": tk.StringVar(value="0"),
            "Images": tk.StringVar(value="0"),
            "Documents": tk.StringVar(value="0"),
            "Videos": tk.StringVar(value="0"),
            "Audio": tk.StringVar(value="0"),
            "Archives": tk.StringVar(value="0"),
            "Others": tk.StringVar(value="0"),
        }

        row = 0
        for name, var in self.stat_vars.items():
            display_name = name.capitalize() if name == "total" else name
            ttk.Label(stats_frame, text=f"{display_name}:").grid(row=row, column=0, padx=10, pady=2, sticky="w")
            ttk.Label(stats_frame, textvariable=var, font=("Segoe UI", 9, "bold")).grid(row=row, column=1, padx=10, pady=2, sticky="e")
            row += 1

        # Control Buttons
        btn_frame = ttk.Frame(monitor_frame)
        btn_frame.grid(row=3, column=0, columnspan=3, padx=5, pady=10, sticky="ew")
        btn_frame.columnconfigure((0, 1), weight=1)

        self.start_btn = ttk.Button(btn_frame, text="Start Monitor", command=self.start_monitoring)
        self.start_btn.grid(row=0, column=0, padx=5, pady=2, sticky="ew")
        
        self.stop_btn = ttk.Button(btn_frame, text="Stop Monitor", command=self.stop_monitoring, state=tk.DISABLED)
        self.stop_btn.grid(row=0, column=1, padx=5, pady=2, sticky="ew")

        scan_btn = ttk.Button(btn_frame, text="Scan Now", command=self.trigger_scan)
        scan_btn.grid(row=1, column=0, padx=5, pady=2, sticky="ew")

        org_btn = ttk.Button(btn_frame, text="Organize Files", command=self.trigger_organize)
        org_btn.grid(row=1, column=1, padx=5, pady=2, sticky="ew")

        # 3. Right Panel: Chat UI
        self.chat_ui = ChatUI(self, self.event_queue, self.folder_var.get)
        self.chat_ui.grid(row=1, column=1, sticky="nsew", padx=(5, 0), pady=5)

        # 4. Bottom Panel: Activity Log
        log_frame = ttk.LabelFrame(self, text="📝 ACTIVITY LOG")
        log_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        log_frame.columnconfigure(0, weight=1)

        self.log_text = tk.Text(log_frame, height=6, bg="#1e1e1e", fg="#00e676", font=("Consolas", 9), wrap=tk.WORD, state=tk.DISABLED)
        self.log_text.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
        
        # Pull initial log history
        self._refresh_activity_log()

    def browse_folder(self):
        """Allows selecting a target directory using standard folder picker dialog."""
        folder = filedialog.askdirectory(initialdir=self.folder_var.get() or Path.home())
        if folder:
            self.folder_var.set(folder)
            self.config["monitor_folder"] = folder
            save_config(self.config)
            log_event(f"Dashboard: Selected folder to monitor: {folder}")
            # If monitoring is active, restart it on the new directory
            if self.monitor_thread and self.monitor_thread.is_alive():
                self.stop_monitoring()
                self.start_monitoring()
            else:
                self.trigger_scan()

    def start_monitoring(self):
        """Starts the folder monitoring background worker thread."""
        folder = self.folder_var.get()
        if not folder:
            messagebox.showwarning("Warning", "Please select a folder to monitor.")
            return

        if self.monitor_thread and self.monitor_thread.is_alive():
            return

        self.monitor_thread = FileMonitor(Path(folder), self.event_queue)
        self.monitor_thread.start()
        
        self.status_var.set("Monitoring")
        self.status_label.config(foreground="#00e676")
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        log_event("Monitor started")

    def stop_monitoring(self):
        """Gracefully stops the folder monitoring background thread."""
        if self.monitor_thread:
            self.monitor_thread.stop()
            self.monitor_thread = None
        
        self.status_var.set("Stopped")
        self.status_label.config(foreground="#ff1744")
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        log_event("Monitor stopped")

    def trigger_scan(self):
        """Executes folder scan in a separate thread to keep UI responsive."""
        folder = self.folder_var.get()
        if not folder:
            messagebox.showwarning("Warning", "Please select a folder to scan.")
            return
            
        self.chat_ui.append_message("Assistant", "Running manual directory scan...")
        self.chat_ui.send_button.config(state=tk.DISABLED)
        
        # Trigger async command via Chat UI thread launcher
        self.chat_ui._run_command_async({"action": "scan"}, folder)

    def trigger_organize(self):
        """Asks for confirmation and triggers file organization on a background thread."""
        folder = self.folder_var.get()
        if not folder:
            messagebox.showwarning("Warning", "Please select a folder to organize.")
            return
            
        if messagebox.askyesno("Confirm Organize", "This will sort files in the selected folder into subcategories (Images, Documents, etc.). Do you want to proceed?"):
            self.chat_ui.append_message("Assistant", "Running folder organizer...")
            self.chat_ui.send_button.config(state=tk.DISABLED)
            
            self.chat_ui._run_command_async({"action": "organize"}, folder)

    def process_queue(self):
        """Polls the queue for events sent by background tasks and updates Tkinter widgets."""
        try:
            while True:
                event = self.event_queue.get_nowait()
                self._handle_queue_event(event)
                self.event_queue.task_done()
        except queue.Empty:
            pass
        
        # Schedule next queue check
        self.root.after(100, self.process_queue)

    def _handle_queue_event(self, event: dict):
        """Dispatches queue events to appropriate UI updates."""
        etype = event.get("type")
        
        if etype == "status":
            # Set status labels
            msg = event.get("message", "Stopped")
            self.status_var.set(msg)
            if msg == "Monitoring":
                self.status_label.config(foreground="#00e676")
            else:
                self.status_label.config(foreground="#ff1744")
                
        elif etype == "stats_update":
            # Update file category counts
            stats = event.get("stats", {})
            for key, val in stats.items():
                if key in self.stat_vars:
                    self.stat_vars[key].set(str(val))
                    
        elif etype == "file_added":
            # Log new file
            info = event.get("info", {})
            self._log_gui_activity(f"New {info.get('category')} detected: {info.get('filename')}")
            
        elif etype == "file_removed":
            # Log file removal
            path_str = event.get("path")
            self._log_gui_activity(f"File removed: {Path(path_str).name}")
            
        elif etype == "file_modified":
            # Log file modification
            info = event.get("info", {})
            self._log_gui_activity(f"File modified: {info.get('filename')}")
            
        elif etype == "error":
            # Display errors and stop monitor UI
            msg = event.get("message")
            messagebox.showerror("Monitor Error", msg)
            self.stop_monitoring()
            
        elif etype == "command_response":
            # Command execution complete
            self.chat_ui.send_button.config(state=tk.NORMAL)
            resp = event.get("response", {})
            msg = resp.get("message", "Unknown action executed.")
            self.chat_ui.append_message("Assistant", msg)
            
            # If the command updated files (like organizer), refresh stats
            cmd = event.get("command", {})
            action = cmd.get("action")
            if action in ["organize", "scan"]:
                # Force stats check if monitor thread isn't running
                if not self.monitor_thread or not self.monitor_thread.is_alive():
                    self._refresh_stats_direct()
                
                # Check for duplicates on scan
                if action == "scan" and resp.get("success"):
                    data = resp.get("data", {})
                    duplicates = data.get("duplicates", {}) if isinstance(data, dict) else {}
                    if duplicates:
                        self.show_duplicate_manager(duplicates)
            
            self._refresh_activity_log()

    def _log_gui_activity(self, text: str):
        """Prepends action to GUI activity box and refreshes logger list."""
        self._refresh_activity_log()

    def _refresh_activity_log(self):
        """Fetches recent logs from file and updates bottom text box."""
        recent_logs = get_recent_logs(20)
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete("1.0", tk.END)
        for line in recent_logs:
            # We strip level name to match requirement: "10:31 New PDF detected" format
            # Typical format: "2026-08-23 17:10:15 - INFO - Monitor started"
            # Let's format it for clean user viewing
            parts = line.split(" - ")
            if len(parts) >= 3:
                time_str = parts[0].split(" ")[1][:5] # Get HH:MM
                log_msg = parts[2]
                self.log_text.insert(tk.END, f"{time_str} {log_msg}\n")
            else:
                self.log_text.insert(tk.END, f"{line}\n")
        self.log_text.config(state=tk.DISABLED)
        self.log_text.see(tk.END)

    def _refresh_stats_direct(self):
        """Directly calculates directory statistics in the current thread (safe for quick updates)."""
        folder = self.folder_var.get()
        if not folder:
            return
        
        p = Path(folder)
        if not p.exists() or not p.is_dir():
            return
            
        stats = {
            "total": 0,
            "Images": 0,
            "Documents": 0,
            "Videos": 0,
            "Audio": 0,
            "Archives": 0,
            "Others": 0
        }
        
        try:
            from file_manager.file_info import get_category
            for item in p.iterdir():
                if item.is_file():
                    stats["total"] += 1
                    cat = get_category(item.suffix)
                    if cat in stats:
                        stats[cat] += 1
                    else:
                        stats["Others"] += 1
        except Exception:
            pass
            
        for key, val in stats.items():
            if key in self.stat_vars:
                self.stat_vars[key].set(str(val))

    def show_duplicate_manager(self, duplicates: dict):
        """Displays a popup window list of duplicate files, allowing the user to delete selected ones."""
        popup = tk.Toplevel(self)
        popup.title("⚠️ Duplicate Files Manager")
        popup.geometry("650x450")
        popup.configure(bg="#212121")
        
        # Make it transient to dashboard
        popup.transient(self.root)
        
        # Header
        ttk.Label(
            popup, 
            text="Duplicate Files Found", 
            font=("Segoe UI", 12, "bold"), 
            foreground="#00e676"
        ).pack(anchor="w", padx=15, pady=10)
        
        ttk.Label(
            popup, 
            text="Below are groups of files with identical content (same SHA-256 hash).\nYou can choose to delete redundant copies.",
            font=("Segoe UI", 9)
        ).pack(anchor="w", padx=15, pady=(0, 10))

        # Main frame with scrollbar
        container = ttk.Frame(popup)
        container.pack(fill="both", expand=True, padx=15, pady=5)
        
        canvas = tk.Canvas(container, bg="#212121", highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Track UI groups for deletion redrawing
        groups_state = duplicates.copy()

        def draw_list():
            # Clear existing widgets
            for widget in scrollable_frame.winfo_children():
                widget.destroy()
                
            if not groups_state:
                ttk.Label(
                    scrollable_frame, 
                    text="No duplicates found! All cleaned up.", 
                    font=("Segoe UI", 10, "italic")
                ).pack(pady=20)
                return

            group_idx = 1
            for file_hash, paths in list(groups_state.items()):
                # Filter paths that actually exist (in case deleted during session)
                valid_paths = [p for p in paths if Path(p).exists()]
                if len(valid_paths) <= 1:
                    # Remove from state if no longer a duplicate group
                    groups_state.pop(file_hash, None)
                    continue
                    
                group_frame = ttk.LabelFrame(scrollable_frame, text=f"Group {group_idx} (SHA-256: {file_hash[:8]}...)")
                group_frame.pack(fill="x", expand=True, padx=5, pady=5, ipadx=5, ipady=5)
                group_frame.columnconfigure(0, weight=1)
                
                for idx, path_str in enumerate(valid_paths):
                    p = Path(path_str)
                    file_row = ttk.Frame(group_frame)
                    file_row.grid(row=idx, column=0, sticky="ew", pady=2)
                    file_row.columnconfigure(0, weight=1)
                    
                    # File details label
                    lbl = ttk.Label(
                        file_row, 
                        text=f"{p.name} \n({p.parent})", 
                        font=("Segoe UI", 9),
                        justify="left"
                    )
                    lbl.grid(row=0, column=0, sticky="w", padx=5)
                    
                    # Delete button closure
                    def make_delete_cmd(target_path=path_str, hash_val=file_hash):
                        def delete_cmd():
                            tp = Path(target_path)
                            if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete this file?\n{tp.name}"):
                                try:
                                    tp.unlink()
                                    log_event(f"Duplicate Manager: Deleted duplicate file: {tp.name} ({target_path})")
                                    # Update UI state
                                    groups_state[hash_val].remove(target_path)
                                    # Refresh UI
                                    draw_list()
                                    # Refresh main dashboard stats
                                    if not self.monitor_thread or not self.monitor_thread.is_alive():
                                        self._refresh_stats_direct()
                                    self._refresh_activity_log()
                                except Exception as e:
                                    messagebox.showerror("Error", f"Failed to delete file: {e}")
                        return delete_cmd

                    del_btn = ttk.Button(file_row, text="Delete", command=make_delete_cmd(path_str, file_hash))
                    del_btn.grid(row=0, column=1, padx=5)
                    
                group_idx += 1

        draw_list()
