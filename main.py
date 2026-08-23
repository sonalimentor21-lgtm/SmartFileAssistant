import tkinter as tk
from gui.dashboard import Dashboard
from storage.logger import log_event

def main():
    log_event("Application startup initialized.")
    
    root = tk.Tk()
    root.title("🛡 Smart File Assistant")
    root.geometry("900x650")
    root.configure(bg="#212121")
    root.minsize(800, 550)

    # Initialize Dashboard UI
    app = Dashboard(root)

    def on_closing():
        log_event("Application shutting down.")
        app.stop_monitoring() # Stop monitor thread if running
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()
