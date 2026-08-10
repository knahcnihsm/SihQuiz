"""
run.py - Starts both the Frontend (React/Vite) and Backend (Go/Gin) servers.
Run with: python run.py
Press Ctrl+C to stop both servers.
"""

import subprocess
import threading
import sys
import os
import signal
import time

# ─── Configuration ────────────────────────────────────────────────────────────

BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "quiz")
BACKEND_DIR  = os.path.join(BASE_DIR, "backend")

# Shell commands to launch each service
FRONTEND_CMD = ["npm", "run", "dev"]
BACKEND_CMD  = ["go", "run", "src/main.go"]

# ANSI colour codes for pretty log prefixes
RESET   = "\033[0m"
BOLD    = "\033[1m"
CYAN    = "\033[36m"
GREEN   = "\033[32m"
YELLOW  = "\033[33m"
RED     = "\033[31m"
MAGENTA = "\033[35m"

# ─── Globals ──────────────────────────────────────────────────────────────────

processes: list[subprocess.Popen] = []
stop_event = threading.Event()


# ─── Helpers ──────────────────────────────────────────────────────────────────

def prefix(label: str, colour: str) -> str:
    return f"{colour}{BOLD}[{label}]{RESET} "


def stream_output(proc: subprocess.Popen, label: str, colour: str) -> None:
    """Read stdout line-by-line and print with a coloured prefix."""
    tag = prefix(label, colour)
    try:
        for line in iter(proc.stdout.readline, ""):
            if stop_event.is_set():
                break
            sys.stdout.write(tag + line)
            sys.stdout.flush()
    except Exception:
        pass


def start_process(cmd: list[str], cwd: str, label: str, colour: str) -> subprocess.Popen:
    """Launch a subprocess and wire up a reader thread for its output."""
    print(f"{colour}{BOLD}  => Starting {label}...{RESET}")
    proc = subprocess.Popen(
        cmd,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        shell=(sys.platform == "win32"),
    )
    processes.append(proc)

    t = threading.Thread(target=stream_output, args=(proc, label, colour), daemon=True)
    t.start()

    return proc


def kill_all() -> None:
    """Terminate every tracked subprocess."""
    stop_event.set()
    for proc in processes:
        try:
            if proc.poll() is None:
                proc.terminate()
                time.sleep(0.3)
                if proc.poll() is None:
                    proc.kill()
        except Exception:
            pass


# ─── Main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    if sys.platform == "win32":
        os.system("")

    print(f"\n{MAGENTA}{BOLD}==================================")
    print(f"    QuizSih - Dev Launcher")
    print(f"=================================={RESET}\n")

    for name, path in [("Frontend", FRONTEND_DIR), ("Backend", BACKEND_DIR)]:
        if not os.path.isdir(path):
            print(f"{RED}ERROR: {name} directory not found: {path}{RESET}")
            sys.exit(1)

    start_process(BACKEND_CMD,  BACKEND_DIR,  "BACKEND",  GREEN)
    time.sleep(1)
    start_process(FRONTEND_CMD, FRONTEND_DIR, "FRONTEND", CYAN)

    print(f"\n{YELLOW}{BOLD}  Both servers are running. Press Ctrl+C to stop.{RESET}\n")

    try:
        while True:
            for proc in processes:
                if proc.poll() is not None:
                    label = "BACKEND" if proc == processes[0] else "FRONTEND"
                    print(f"\n{RED}{BOLD}[{label}] exited with code {proc.returncode}. "
                          f"Stopping all...{RESET}\n")
                    kill_all()
                    sys.exit(proc.returncode)
            time.sleep(1)
    except KeyboardInterrupt:
        print(f"\n\n{YELLOW}{BOLD}Ctrl+C detected - shutting down...{RESET}\n")
    finally:
        kill_all()
        print(f"{GREEN}{BOLD}All servers stopped. Goodbye!{RESET}\n")


if __name__ == "__main__":
    if sys.platform == "win32":
        signal.signal(signal.SIGINT, lambda *_: None)
    main()
