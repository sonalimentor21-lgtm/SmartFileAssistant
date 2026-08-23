import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
import threading
from queue import Queue
from assistant.command_parser import parse_command
from assistant.command_executor import execute_command
from storage.json_manager import load_chat_history, save_chat_history
from storage.logger import log_event

class ChatUI(ttk.LabelFrame):
    def __init__(self, parent, event_queue: Queue, get_monitor_folder_callback):
        """Initializes the chat panel.
        
        Args:
            parent: Tkinter parent widget.
            event_queue (Queue): Queue to post tasks/responses to the main thread.
            get_monitor_folder_callback (callable): Function returning the active monitored folder path.
        """
        super().__init__(parent, text="💬 FILE ASSISTANT")
        self.event_queue = event_queue
        self.get_monitor_folder_callback = get_monitor_folder_callback
        self.chat_history = []
        
        self._create_widgets()
        self._load_history()

    def _create_widgets(self):
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        # Chat Area Frame
        chat_frame = ttk.Frame(self)
        chat_frame.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        chat_frame.rowconfigure(0, weight=1)
        chat_frame.columnconfigure(0, weight=1)

        # ScrolledText for conversation
        self.chat_area = ScrolledText(
            chat_frame, wrap=tk.WORD, height=15, width=40,
            state=tk.DISABLED, bg="#2b2b2b", fg="#ffffff",
            insertbackground="white", font=("Segoe UI", 10)
        )
        self.chat_area.grid(row=0, column=0, sticky="nsew", columnspan=2)

        # Input Frame at the bottom
        input_frame = ttk.Frame(self)
        input_frame.grid(row=1, column=0, sticky="ew", padx=5, pady=5)
        input_frame.columnconfigure(0, weight=1)

        # Entry field
        self.entry_var = tk.StringVar()
        self.entry_field = ttk.Entry(input_frame, textvariable=self.entry_var, font=("Segoe UI", 10))
        self.entry_field.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        self.entry_field.bind("<Return>", lambda e: self.send_message())

        # Send button
        self.send_button = ttk.Button(input_frame, text="Send", command=self.send_message)
        self.send_button.grid(row=0, column=1)

    def _load_history(self):
        """Loads and prints the saved chat history from disk."""
        self.chat_history = load_chat_history()
        
        self.chat_area.config(state=tk.NORMAL)
        self.chat_area.insert(tk.END, "Assistant: Ready.\n\n")
        
        for msg in self.chat_history:
            sender = msg.get("sender", "Unknown")
            text = msg.get("text", "")
            self.chat_area.insert(tk.END, f"{sender}: {text}\n\n")
            
        self.chat_area.config(state=tk.DISABLED)
        self.chat_area.see(tk.END)

    def append_message(self, sender: str, text: str):
        """Appends a single message to the chat pane and saves it to history."""
        self.chat_area.config(state=tk.NORMAL)
        self.chat_area.insert(tk.END, f"{sender}: {text}\n\n")
        self.chat_area.config(state=tk.DISABLED)
        self.chat_area.see(tk.END)
        
        self.chat_history.append({"sender": sender, "text": text})
        save_chat_history(self.chat_history)

    def clear_chat(self):
        """Clears the chat display screen and resets the chat history."""
        self.chat_area.config(state=tk.NORMAL)
        self.chat_area.delete("1.0", tk.END)
        self.chat_area.insert(tk.END, "Assistant: Ready.\n\n")
        self.chat_area.config(state=tk.DISABLED)
        
        self.chat_history = []
        save_chat_history(self.chat_history)
        log_event("Chat history cleared by user.")

    def send_message(self):
        """Handles sending a user message, parsing, and triggering command execution in a background thread."""
        user_text = self.entry_var.get().strip()
        if not user_text:
            return

        self.entry_var.set("")
        
        if user_text.lower() == "clear":
            self.clear_chat()
            return
            
        self.append_message("You", user_text)
        
        # Log search command in activity log
        log_event(f"User Command: {user_text}")

        # Parse command
        parsed_cmd = parse_command(user_text)
        
        # Get target folder
        folder = self.get_monitor_folder_callback()
        if not folder:
            self.append_message("Assistant", "Please select a folder to monitor/interact with first.")
            return

        # Start execution in background thread to keep UI completely responsive
        threading.Thread(
            target=self._run_command_async,
            args=(parsed_cmd, folder),
            daemon=True
        ).start()

    def _run_command_async(self, parsed_cmd: dict, folder: str):
        """Runs command execution on a background thread and posts response to the event queue."""
        try:
            response = execute_command(parsed_cmd, folder)
            self.event_queue.put({
                "type": "command_response",
                "command": parsed_cmd,
                "response": response
            })
        except Exception as e:
            self.event_queue.put({
                "type": "command_response",
                "command": parsed_cmd,
                "response": {"success": False, "message": f"Execution error: {e}"}
            })
