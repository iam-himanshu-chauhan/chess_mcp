import json
import chess

from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

from chesscoach.config import (
    STOCKFISH_PATH, DEFAULT_DEPTH, MAX_DEPTH, MAX_PLIES, CLOUDFLARE_HOST
)
from chesscoach.engine import analyze_board, get_engine
from chesscoach.game_analysis import analyze_pgn
from chesscoach.platforms import fetch_lichess_pgn, fetch_chesscom_pgn

mcp = MCPServer(
    "ChessCoach",
    instructions=(
        "You are connected to Stockfish through ChessCoach. Analyze complete "
        "PGN games, public Lichess and Chess.com games, and individual FEN "
        "positions. Explain moves like a chess coach. Give evidence from the "
        "engine lines, distinguish evaluation from explanation, and never "
        "invent tactical explanations."
    ),
)


def validate_depth(depth):
    if not 8 <= depth <= MAX_DEPTH:
        raise ValueError(f"Depth must be between 8 and {MAX_DEPTH}.")
    return depth


@mcp.tool()
def analyze_game(pgn: str, depth: int = DEFAULT_DEPTH,
                 max_plies: int = MAX_PLIES, multipv: int = 3) -> str:
    """Analyze a PGN with move classifications, estimated accuracy and multiple candidate lines."""
    validate_depth(depth)
    if not 1 <= max_plies <= MAX_PLIES:
        raise ValueError(f"max_plies must be between 1 and {MAX_PLIES}.")
    if not 1 <= multipv <= 10:
        raise ValueError("multipv must be between 1 and 10.")
    return json.dumps(analyze_pgn(pgn, depth, max_plies, multipv), indent=2)


@mcp.tool()
def analyze_lichess_game(game_id: str, depth: int = DEFAULT_DEPTH,
                         multipv: int = 3) -> str:
    """Fetch and analyze a public Lichess game by its 8-character game ID."""
    validate_depth(depth)
    return analyze_game(fetch_lichess_pgn(game_id), depth, MAX_PLIES, multipv)


@mcp.tool()
def analyze_chesscom_game(game_url: str, username: str,
                          depth: int = DEFAULT_DEPTH, multipv: int = 3) -> str:
    """Fetch a public Chess.com game from a player's archive using its URL and username."""
    validate_depth(depth)
    return analyze_game(fetch_chesscom_pgn(game_url, username), depth, MAX_PLIES, multipv)


@mcp.tool()
def analyze_position(fen: str, depth: int = DEFAULT_DEPTH,
                     multipv: int = 3) -> str:
    """Analyze a FEN position and return the requested number of principal variations."""
    validate_depth(depth)
    if not 1 <= multipv <= 10:
        raise ValueError("multipv must be between 1 and 10.")
    try:
        board = chess.Board(fen)
    except ValueError as exc:
        raise ValueError(f"Invalid FEN: {exc}") from exc
    if not board.is_valid():
        raise ValueError("Invalid chess position.")

    lines = analyze_board(board, depth, multipv)
    return json.dumps({
        "fen": board.fen(),
        "side_to_move": "White" if board.turn else "Black",
        "evaluation": lines[0]["evaluation"] if lines else None,
        "best_move": lines[0]["best_move"] if lines else None,
        "variations": lines,
    }, indent=2)


@mcp.tool()
def get_best_move(fen: str, depth: int = DEFAULT_DEPTH) -> str:
    """Return Stockfish's best move for a FEN."""
    return analyze_position(fen, depth, 1)


@mcp.tool()
def engine_info() -> str:
    """Return Stockfish engine identity and configured executable path."""
    engine = get_engine()
    return json.dumps({"engine": engine.id, "path": STOCKFISH_PATH}, indent=2)


security = TransportSecuritySettings(
    allowed_hosts=[CLOUDFLARE_HOST, f"{CLOUDFLARE_HOST}:*"],
    allowed_origins=[f"https://{CLOUDFLARE_HOST}"],
)


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8000,
        stateless_http=True,
        json_response=True,
        transport_security=security,
    )
