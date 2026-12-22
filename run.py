"""Start Cloudflare Quick Tunnel and ChessCoach with the discovered hostname."""

import os
import queue
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOCAL_URL = "http://127.0.0.1:8000"
LOCAL_HOST = "127.0.0.1"
LOCAL_PORT = 8000
TUNNEL_URL_PATTERN = re.compile(
    r"https://([a-z0-9-]+\.trycloudflare\.com)", re.IGNORECASE
)


def wait_for_server(process, tunnel_process, timeout=30):
    """Wait for the local listener while checking that both child processes stay alive."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise SystemExit(
                "ChessCoach exited while starting. Port 8000 may already be in use; "
                "check the server output above."
            )
        if tunnel_process.poll() is not None:
            raise SystemExit("Cloudflare tunnel exited while ChessCoach was starting.")

        try:
            with socket.create_connection((LOCAL_HOST, LOCAL_PORT), timeout=0.5):
                # Give a bind failure a moment to surface if another app owns the port.
                time.sleep(0.2)
                if process.poll() is not None:
                    raise SystemExit(
                        "ChessCoach could not claim port 8000. Stop the other process "
                        "using that port and try again."
                    )
                return
        except OSError:
            time.sleep(0.25)
    raise SystemExit("Timed out waiting for ChessCoach to start on port 8000.")


def print_connection_box(public_url):
    """Print the public MCP endpoint in a visible terminal banner."""
    lines = [
        "CHESSCOACH IS READY",
        f"MCP URL: {public_url}/mcp",
        "Keep this terminal running while using ChessCoach.",
    ]
    width = max(map(len, lines)) + 4
    print("\n+" + "-" * width + "+", flush=True)
    for line in lines:
        print(f"|  {line:<{width - 4}}  |", flush=True)
    print("+" + "-" * width + "+\n", flush=True)


def main():
    cloudflared = shutil.which("cloudflared")
    if not cloudflared:
        raise SystemExit(
            "cloudflared was not found on PATH. Install cloudflared first, "
            "then open a new terminal and run: python run.py"
        )

    discovered = queue.Queue(maxsize=1)
    print("Starting Cloudflare Quick Tunnel...")

    tunnel = subprocess.Popen(
        [cloudflared, "tunnel", "--url", LOCAL_URL],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )

    def read_tunnel_output():
        for line in tunnel.stdout:
            print("[cloudflared]", line.rstrip(), flush=True)
            match = TUNNEL_URL_PATTERN.search(line)
            if match:
                try:
                    discovered.put_nowait(match.group(1))
                except queue.Full:
                    pass

    reader = threading.Thread(target=read_tunnel_output, daemon=True)
    reader.start()

    server = None
    try:
        try:
            hostname = discovered.get(timeout=60)
        except queue.Empty:
            if tunnel.poll() is not None:
                raise SystemExit(
                    "cloudflared exited before providing a tunnel URL. "
                    "Check the cloudflared output above."
                )
            raise SystemExit(
                "Timed out waiting for Cloudflare to provide a URL. "
                "Check your internet connection and cloudflared installation."
            )

        public_url = f"https://{hostname}"
        print("\nTunnel is ready:", public_url)
        print("Starting ChessCoach with the detected hostname...\n")

        env = os.environ.copy()
        env["CLOUDFLARE_HOST"] = hostname

        server = subprocess.Popen(
            [sys.executable, str(ROOT / "server.py")],
            cwd=ROOT,
            env=env,
        )
        wait_for_server(server, tunnel)
        print_connection_box(public_url)

        while True:
            server_code = server.poll()
            if server_code is not None:
                if server_code:
                    raise SystemExit(server_code)
                break
            if tunnel.poll() is not None:
                raise SystemExit(
                    "Cloudflare tunnel stopped unexpectedly. Restart python run.py "
                    "to create a new tunnel URL."
                )
            time.sleep(0.5)

    except KeyboardInterrupt:
        print("\nShutting down ChessCoach...")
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
