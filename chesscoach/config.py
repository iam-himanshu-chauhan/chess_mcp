import os
import shutil

STOCKFISH_PATH = os.getenv("STOCKFISH_PATH") or shutil.which("stockfish")
if not STOCKFISH_PATH:
    raise RuntimeError("Stockfish not found. Set STOCKFISH_PATH or add it to PATH.")

DEFAULT_DEPTH = int(os.getenv("CHESSCOACH_DEFAULT_DEPTH", "14"))
MAX_DEPTH = int(os.getenv("CHESSCOACH_MAX_DEPTH", "25"))
MAX_PLIES = int(os.getenv("CHESSCOACH_MAX_PLIES", "120"))
MULTIPV = int(os.getenv("CHESSCOACH_MULTIPV", "3"))
CLOUDFLARE_HOST = os.getenv(
    "CLOUDFLARE_HOST",
    "rates-christina-sophisticated-aerospace.trycloudflare.com",
)
