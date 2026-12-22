"""Start the Cloudflare tunnel and ChessCoach together for normal use.

For development, run tunnel.py once in one terminal and server.py in another.
You can then restart server.py without changing the public tunnel URL.
"""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOST_FILE = ROOT / ".cloudflare-host"
LOCAL_HOST = "127.0.0.1"
LOCAL_PORT = 8000


def wait_for_tunnel(process, timeout=65):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise SystemExit("Cloudflare tunnel process exited during startup.")
        if HOST_FILE.exists():
            hostname = HOST_FILE.read_text(encoding="utf-8").strip()
            if hostname:
                return hostname
        time.sleep(0.25)
    raise SystemExit("Timed out waiting for Cloudflare to create a tunnel.")


def wait_for_server(process, timeout=30):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise SystemExit("ChessCoach exited while starting; check its output.")
        try:
            with socket.create_connection((LOCAL_HOST, LOCAL_PORT), timeout=0.5):
                time.sleep(0.2)
                if process.poll() is not None:
                    raise SystemExit("ChessCoach failed to claim port 8000.")
                return
        except OSError:
            time.sleep(0.25)
    raise SystemExit("Timed out waiting for ChessCoach on port 8000.")


def main():
    tunnel = subprocess.Popen([sys.executable, str(ROOT / "tunnel.py")], cwd=ROOT)
    server = None
    try:
        hostname = wait_for_tunnel(tunnel)
        print(f"\\nMCP URL: https://{hostname}/mcp", flush=True)
        server = subprocess.Popen([sys.executable, str(ROOT / "server.py")], cwd=ROOT)
        wait_for_server(server)

        while server.poll() is None:
            if tunnel.poll() is not None:
                raise SystemExit("Cloudflare tunnel stopped. Restart python run.py.")
            time.sleep(0.5)
        if server.returncode:
            raise SystemExit(server.returncode)
    except KeyboardInterrupt:
        print("\\nShutting down ChessCoach...", flush=True)
    finally:
        if server is not None and server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()
        if tunnel.poll() is None:
            tunnel.terminate()
            try:
                tunnel.wait(timeout=10)
            except subprocess.TimeoutExpired:
                tunnel.kill()
                tunnel.wait()


if __name__ == "__main__":
    main()
