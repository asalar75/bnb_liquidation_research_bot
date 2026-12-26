import time
import subprocess
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

PROJECT_DIR = Path(__file__).resolve().parent

IGNORE_DIRS = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "node_modules"
}

def update_github():
    print("Checking project changes...")

    subprocess.run(["git", "add", "-A"], cwd=PROJECT_DIR)

    result = subprocess.run(
        ["git", "diff", "--cached", "--quiet"],
        cwd=PROJECT_DIR
    )

    if result.returncode == 0:
        print("No changes.")
        return

    subprocess.run(
        ["git", "commit", "-m", "Automatic update"],
        cwd=PROJECT_DIR
    )

    result = subprocess.run(
        ["git", "push", "origin", "main"],
        cwd=PROJECT_DIR
    )

    if result.returncode == 0:
        print("GitHub successfully updated!")
    else:
        print("Push failed. Check connection or Git status.")

class ChangeHandler(FileSystemEventHandler):

    def on_any_event(self, event):
        if event.is_directory:
            return

        path = Path(event.src_path)

        if any(part in IGNORE_DIRS for part in path.parts):
            return

        time.sleep(2)
        update_github()

if __name__ == "__main__":

    observer = Observer()

    observer.schedule(
        ChangeHandler(),
        str(PROJECT_DIR),
        recursive=True
    )

    observer.start()

    print("Automatic GitHub synchronization is active...")
    print("Press CTRL+C to stop.")

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        observer.stop()

    observer.join()