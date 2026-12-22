"""Start ChessCoach with one command and reload the MCP server on code changes.

The Cloudflare Quick Tunnel stays alive while server.py is restarted.
"""

import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOST_FILE = ROOT / ".cloudflare-host"
LOCAL_HOST = "127.0.0.1"
LOCAL_PORT = 8000
WATCH_INTERVAL = 1.0
IGNORED_DIRS = {".git", ".venv", "venv", "__pycache__"}


def source_snapshot():
    """Return modification times for project Python files."""
    snapshot = {}
    for path in ROOT.rglob("*.py"):
        if any(part in IGNORED_DIRS for part in path.relative_to(ROOT).parts):
            continue
        try:
            snapshot[str(path)] = path.stat().st_mtime_ns
        except FileNotFoundError:
            pass
    return snapshot


def wait_for_tunnel(process, timeout=65):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("Cloudflare tunnel exited during startup.")
        if HOST_FILE.exists():
            hostname = HOST_FILE.read_text(encoding="utf-8").strip()
            if hostname:
                return hostname
        time.sleep(0.25)
    raise RuntimeError("Timed out waiting for Cloudflare to create a tunnel.")


def wait_for_server(process, timeout=30):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("ChessCoach exited while starting; check its output.")
        try:
            with socket.create_connection((LOCAL_HOST, LOCAL_PORT), timeout=0.5):
                time.sleep(0.2)
                if process.poll() is not None:
                    raise RuntimeError("ChessCoach failed to claim port 8000.")
                return
        except OSError:
            time.sleep(0.25)
    raise RuntimeError("Timed out waiting for ChessCoach on port 8000.")


def stop_process(process):
    if process is not None and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def main():
    tunnel = subprocess.Popen([sys.executable, str(ROOT / "tunnel.py")], cwd=ROOT)
    server = None
    try:
        hostname = wait_for_tunnel(tunnel)
        print(f"\nMCP URL: https://{hostname}/mcp", flush=True)
        print("Watching Python files. Save a change to restart the MCP server; the tunnel stays up.", flush=True)

        snapshot = source_snapshot()
        server = subprocess.Popen([sys.executable, str(ROOT / "server.py")], cwd=ROOT)
        wait_for_server(server)

        while True:
            if tunnel.poll() is not None:
                raise RuntimeError("Cloudflare tunnel stopped. Restart python run.py.")
            if server.poll() is not None:
                raise RuntimeError(
                    f"ChessCoach stopped with exit code {server.returncode}. "
                    "Fix the error and restart python run.py."
                )

            time.sleep(WATCH_INTERVAL)
            current = source_snapshot()
            if current != snapshot:
                print("\nPython changes detected. Restarting MCP server...", flush=True)
                stop_process(server)
                snapshot = current
                server = subprocess.Popen(
                    [sys.executable, str(ROOT / "server.py")], cwd=ROOT
                )
                wait_for_server(server)
                print("ChessCoach restarted. Cloudflare URL is unchanged.", flush=True)

    except KeyboardInterrupt:
        print("\nShutting down ChessCoach...", flush=True)
    except RuntimeError as error:
        print(f"\nError: {error}", file=sys.stderr, flush=True)
        raise SystemExit(1)
    finally:
        stop_process(server)
        stop_process(tunnel)
        HOST_FILE.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
