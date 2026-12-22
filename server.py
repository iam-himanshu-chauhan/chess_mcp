
import atexit
import io
import os
import re
import json
import shutil
import threading

import requests
import chess
import chess.pgn
import chess.engine

from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings


# ==================================================
# CONFIGURATION
# ==================================================

STOCKFISH_PATH = shutil.which("stockfish")

if not STOCKFISH_PATH:
    raise RuntimeError(
        "Stockfish not found. Check Windows PATH."
    )

print(f"Stockfish: {STOCKFISH_PATH}")

CLOUDFLARE_HOST = (
    "rates-christina-sophisticated-aerospace.trycloudflare.com"
)

DEFAULT_DEPTH = 14
MAX_DEPTH = 25
MAX_PLIES = 120
MULTIPV = 3

mcp = MCPServer(
    "ChessCoach",
    instructions=(
        "You are connected to Stockfish through ChessCoach. "
        "You can analyze complete games, Lichess game IDs "
        "and individual chess positions. "
        "Explain moves like a chess coach. "
        "Distinguish engine evaluations from human explanations. "
        "Never invent tactical explanations."
    )
)


# ==================================================
# STOCKFISH ENGINE
# ==================================================

_engine = None
_engine_lock = threading.RLock()


def get_engine():
    global _engine

    with _engine_lock:
        if _engine is None:
            _engine = chess.engine.SimpleEngine.popen_uci(
                STOCKFISH_PATH,
                timeout=60
            )

            print("Stockfish engine initialized.")

        return _engine


def close_engine():
    global _engine

    with _engine_lock:
        if _engine is not None:
            try:
                _engine.quit()
            except Exception:
                pass
            finally:
                _engine = None


atexit.register(close_engine)


# ==================================================
# HELPERS
# ==================================================

def validate_depth(depth):
    if not 8 <= depth <= MAX_DEPTH:
        raise ValueError(
            f"Depth must be between 8 and {MAX_DEPTH}."
        )

    return depth


def score_cp(score, color):
    return score.pov(color).score(mate_score=100000)


def format_score(cp):
    if cp is None:
        return "Unknown"

    if cp >= 99000:
        return "Winning by mate"

    if cp <= -99000:
        return "Losing by mate"

    return f"{cp / 100:+.2f}"


def classify_move(loss):
    if loss <= 20:
        return "Best / Excellent"
    elif loss <= 50:
        return "Good"
    elif loss <= 100:
        return "Inaccuracy"
    elif loss <= 200:
        return "Mistake"
    else:
        return "Blunder"


def format_pv(board, pv):
    temp = board.copy()
    moves = []

    for move in pv:
        if move not in temp.legal_moves:
            break

        moves.append(temp.san(move))
        temp.push(move)

    return " ".join(moves)


def analyze_board(board, depth):
    """
    Return up to three candidate variations.
    """

    engine = get_engine()

    infos = engine.analyse(
        board,
        chess.engine.Limit(depth=depth),
        multipv=MULTIPV
    )

    if isinstance(infos, dict):
        infos = [infos]

    results = []

    for info in infos:
        pv = info.get("pv", [])

        if not pv:
            continue

        results.append({
            "score": info["score"],
            "evaluation": format_score(
                score_cp(info["score"], board.turn)
            ),
            "best_move": board.san(pv[0]),
            "best_move_uci": pv[0].uci(),
            "pv": format_pv(board, pv),
            "depth": info.get("depth", depth)
        })

    return results


# ==================================================
# LICHESS GAME FETCHING
# ==================================================

def fetch_lichess_pgn(game_id):

    game_id = game_id.strip()

    if not re.fullmatch(r"[a-zA-Z0-9]{8}", game_id):
        raise ValueError("Invalid Lichess game ID.")

    url = f"https://lichess.org/game/export/{game_id}"

    response = requests.get(
        url,
        headers={
            "Accept": "application/x-chess-pgn",
            "User-Agent": "ChessCoach/1.0"
        },
        timeout=30
    )

    if response.status_code == 404:
        raise ValueError("Lichess game not found.")

    if response.status_code == 429:
        raise RuntimeError(
            "Lichess rate limit reached. Try again later."
        )

    response.raise_for_status()

    pgn = response.text.strip()

    if not pgn or "[Event " not in pgn:
        raise ValueError("Invalid PGN returned by Lichess.")

    return pgn


# ==================================================
# TOOL 1: ANALYZE PGN GAME
# ==================================================

@mcp.tool()
def analyze_game(
    pgn: str,
    depth: int = DEFAULT_DEPTH,
    max_plies: int = MAX_PLIES
) -> str:

    depth = validate_depth(depth)

    if not 1 <= max_plies <= MAX_PLIES:
        raise ValueError("Invalid max_plies.")

    game = chess.pgn.read_game(io.StringIO(pgn))

    if game is None:
        raise ValueError("Could not read PGN.")

    if game.errors:
        raise ValueError(f"PGN errors: {game.errors}")

    board = game.board()

    report = {
        "game": {
            "white": game.headers.get("White", "Unknown"),
            "black": game.headers.get("Black", "Unknown"),
            "result": game.headers.get("Result", "*"),
            "event": game.headers.get("Event", "Unknown"),
            "opening": game.headers.get("Opening", "Unknown"),
            "depth": depth
        },
        "moves": []
    }

    with _engine_lock:

        for ply, move in enumerate(game.mainline_moves()):

            if ply >= max_plies or board.is_game_over():
                break

            if move not in board.legal_moves:
                raise ValueError(f"Illegal move at ply {ply + 1}.")

            mover = board.turn
            player = "White" if mover == chess.WHITE else "Black"

            move_number = board.fullmove_number
            san = board.san(move)

            fen_before = board.fen()

            before = analyze_board(board, depth)

            if not before:
                break

            best = before[0]

            best_score = score_cp(best["score"], mover)

            # Apply actual move
            board.push(move)

            fen_after = board.fen()

            after = analyze_board(board, depth)

            if after:
                played_score = score_cp(
                    after[0]["score"],
                    mover
                )
            else:
                played_score = best_score

            loss = max(0, best_score - played_score)

            report["moves"].append({
                "ply": ply + 1,
                "move_number": move_number,
                "player": player,
                "played": san,
                "played_uci": move.uci(),
                "classification": classify_move(loss),
                "centipawn_loss": round(loss / 100, 2),
                "best_move": best["best_move"],
                "best_line": best["pv"],
                "alternatives": [
                    {
                        "move": item["best_move"],
                        "evaluation": item["evaluation"],
                        "line": item["pv"]
                    }
                    for item in before
                ],
                "evaluation_before": format_score(best_score),
                "evaluation_after": format_score(played_score),
                "fen_before": fen_before,
                "fen_after": fen_after,
                "depth": depth
            })

    report["total_plies"] = len(report["moves"])

    return json.dumps(report, indent=2)


# ==================================================
# TOOL 2: ANALYZE LICHESS GAME ID
# ==================================================

@mcp.tool()
def analyze_lichess_game(
    game_id: str,
    depth: int = DEFAULT_DEPTH
) -> str:
    """
    Fetch a public Lichess game and analyze it.

    Example:
    game_id = ZLEOruL5
    """

    pgn = fetch_lichess_pgn(game_id)

    return analyze_game(
        pgn=pgn,
        depth=depth,
        max_plies=MAX_PLIES
    )


# ==================================================
# TOOL 3: ANALYZE POSITION
# ==================================================

@mcp.tool()
def analyze_position(
    fen: str,
    depth: int = DEFAULT_DEPTH
) -> str:

    depth = validate_depth(depth)

    try:
        board = chess.Board(fen)
    except ValueError as exc:
        raise ValueError(f"Invalid FEN: {exc}") from exc

    if not board.is_valid():
        raise ValueError("Invalid chess position.")

    with _engine_lock:
        lines = analyze_board(board, depth)

    return json.dumps({
        "fen": board.fen(),
        "side_to_move": (
            "White" if board.turn else "Black"
        ),
        "evaluation": lines[0]["evaluation"] if lines else None,
        "best_move": lines[0]["best_move"] if lines else None,
        "variations": lines
    }, indent=2)


# ==================================================
# TOOL 4: GET BEST MOVE
# ==================================================

@mcp.tool()
def get_best_move(
    fen: str,
    depth: int = DEFAULT_DEPTH
) -> str:

    return analyze_position(fen, depth)


# ==================================================
# TOOL 5: ENGINE INFORMATION
# ==================================================

@mcp.tool()
def engine_info() -> str:

    with _engine_lock:
        engine = get_engine()

        return json.dumps({
            "engine": engine.id,
            "path": STOCKFISH_PATH
        }, indent=2)


# ==================================================
# CLOUDFARE + MCP SERVER
# ==================================================

security = TransportSecuritySettings(
    allowed_hosts=[
        CLOUDFLARE_HOST,
        f"{CLOUDFLARE_HOST}:*"
    ],
    allowed_origins=[
        f"https://{CLOUDFLARE_HOST}"
    ]
)


if __name__ == "__main__":

    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8000,
        stateless_http=True,
        json_response=True,
        transport_security=security
    )
