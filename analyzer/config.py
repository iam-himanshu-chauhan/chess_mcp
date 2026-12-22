import os
import shutil


def _read_int(name, default):
    raw = os.getenv(name, str(default))
    try:
        return int(raw)
    except (TypeError, ValueError) as exc:
        raise RuntimeError(f"{name} must be an integer; received {raw!r}.") from exc


STOCKFISH_PATH = os.getenv("STOCKFISH_PATH") or shutil.which("stockfish")
if not STOCKFISH_PATH:
    raise RuntimeError("Stockfish not found. Set STOCKFISH_PATH or add it to PATH.")

DEFAULT_DEPTH = _read_int("CHESSCOACH_DEFAULT_DEPTH", 14)
MAX_DEPTH = _read_int("CHESSCOACH_MAX_DEPTH", 25)
MAX_PLIES = _read_int("CHESSCOACH_MAX_PLIES", 120)
MULTIPV = _read_int("CHESSCOACH_MULTIPV", 3)

if MAX_DEPTH < 8:
    raise RuntimeError("CHESSCOACH_MAX_DEPTH must be at least 8.")
if not 8 <= DEFAULT_DEPTH <= MAX_DEPTH:
    raise RuntimeError(
        f"CHESSCOACH_DEFAULT_DEPTH must be between 8 and CHESSCOACH_MAX_DEPTH ({MAX_DEPTH})."
    )
if MAX_PLIES < 1:
    raise RuntimeError("CHESSCOACH_MAX_PLIES must be at least 1.")
if not 1 <= MULTIPV <= 10:
    raise RuntimeError("CHESSCOACH_MULTIPV must be between 1 and 10.")

# run.py replaces this with the generated Quick Tunnel hostname.
# The local default avoids accidentally trusting a stale tunnel hostname.
CLOUDFLARE_HOST = os.getenv("CLOUDFLARE_HOST", "127.0.0.1")
