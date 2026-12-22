"""Run a persistent Cloudflare Quick Tunnel independently of the MCP server.

Start this in one terminal, then start/restart server.py in another.
The discovered hostname is written to .cloudflare-host for server.py to read.
"""

import queue
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOST_FILE = ROOT / ".cloudflare-host"
LOCAL_URL = "http://127.0.0.1:8000"
URL_PATTERN = re.compile(r"https://([a-z0-9-]+\\.trycloudflare\\.com)", re.IGNORECASE)


def main():
    cloudflared = shutil.which("cloudflared")
    if not cloudflared:
        raise SystemExit("cloudflared was not found on PATH.")

    HOST_FILE.unlink(missing_ok=True)
    discovered = queue.Queue(maxsize=1)
    process = subprocess.Popen(
        [cloudflared, "tunnel", "--url", LOCAL_URL],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )

    def read_output():
        for line in process.stdout:
            print("[cloudflared]", line.rstrip(), flush=True)
            match = URL_PATTERN.search(line)
            if match:
                try:
                    discovered.put_nowait(match.group(1))
                except queue.Full:
                    pass

    threading.Thread(target=read_output, daemon=True).start()
    try:
        try:
            hostname = discovered.get(timeout=60)
        except queue.Empty:
            if process.poll() is not None:
                raise SystemExit("cloudflared exited before creating a tunnel.")
            raise SystemExit("Timed out waiting for the Cloudflare tunnel URL.")

        HOST_FILE.write_text(hostname, encoding="utf-8")
        print(f"\\nTunnel ready: https://{hostname}/mcp", flush=True)
        print("Keep this terminal running. Restart server.py freely; the URL stays the same.", flush=True)
        process.wait()
        if process.returncode:
            raise SystemExit(process.returncode)
    except KeyboardInterrupt:
        print("\\nStopping Cloudflare Tunnel...", flush=True)
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        HOST_FILE.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
