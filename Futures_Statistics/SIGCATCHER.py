import win32gui
import win32api
import win32con
import psutil
import time
from datetime import datetime

def log_event(event_type, details):
    """Logs system events to a file."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open("system_event_log.txt", "a") as log_file:
        log_file.write(f"[{timestamp}] {event_type}: {details}\n")
    print(f"{event_type}: {details}")

def monitor_windows():
    """Monitors window events."""
    def callback(hwnd, extra):
        """Callback for enumerating windows."""
        window_text = win32gui.GetWindowText(hwnd)
        if window_text:
            log_event("Window Found", f"Handle: {hwnd}, Title: {window_text}")

    while True:
        try:
            win32gui.EnumWindows(callback, None)
            time.sleep(5)  # Check every 5 seconds
        except KeyboardInterrupt:
            log_event("Script Terminated", "KeyboardInterrupt detected.")
            break

def monitor_processes():
    """Monitors process events."""
    known_processes = set(p.pid for p in psutil.process_iter())
    while True:
        try:
            current_processes = set(p.pid for p in psutil.process_iter())
            terminated = known_processes - current_processes
            started = current_processes - known_processes

            for pid in terminated:
                try:
                    process = psutil.Process(pid)
                    log_event("Process Terminated", f"PID: {pid}, Name: {process.name()}")
                except psutil.NoSuchProcess:
                    pass

            for pid in started:
                try:
                    process = psutil.Process(pid)
                    log_event("Process Started", f"PID: {pid}, Name: {process.name()}")
                except psutil.NoSuchProcess:
                    pass

            known_processes = current_processes
            time.sleep(5)  # Check every 5 seconds
        except KeyboardInterrupt:
            log_event("Script Terminated", "KeyboardInterrupt detected.")
            break

if __name__ == "__main__":
    print("Monitoring system events. Press Ctrl+C to stop.")
    try:
        from threading import Thread
        # Run both monitors in separate threads
        Thread(target=monitor_windows).start()
        Thread(target=monitor_processes).start()
    except KeyboardInterrupt:
        log_event("Script Terminated", "KeyboardInterrupt detected.")