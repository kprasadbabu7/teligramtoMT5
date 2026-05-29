"""
Entry point for the packaged Windows executable.
Starts the FastAPI server then opens the browser automatically.
"""
import sys
import os
import threading
import webbrowser
import time

# When frozen by PyInstaller, adjust paths so data files resolve correctly
if getattr(sys, "frozen", False):
    BASE_DIR = sys._MEIPASS          # temp folder PyInstaller unpacks into
    DATA_DIR = os.path.join(os.path.dirname(sys.executable), "data")
    os.makedirs(DATA_DIR, exist_ok=True)
    # Make the app's working directory next to the .exe so data/ persists
    os.chdir(os.path.dirname(sys.executable))
    # Add the bundled package root to sys.path
    sys.path.insert(0, BASE_DIR)
else:
    BASE_DIR = os.path.dirname(__file__)
    DATA_DIR = os.path.join(BASE_DIR, "data")

import uvicorn


def _open_browser():
    time.sleep(3)
    webbrowser.open("http://localhost:8001")


if __name__ == "__main__":
    threading.Thread(target=_open_browser, daemon=True).start()
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
        log_level="info",
    )
