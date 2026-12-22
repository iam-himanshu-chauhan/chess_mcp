import json
import chess

from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

from analyzer.config import (
    STOCKFISH_PATH, DEFAULT_DEPTH, MAX_DEPTH, MAX_PLIES, MULTIPV, CLOUDFLARE_HOST
)
from analyzer.engine import analyze_board, get_engine
from analyzer.game_analysis import analyze_pgn
from analyzer.platforms import fetch_lichess_pgn, fetch_chesscom_pgn

mcp = MCPServer(
    "ChessCoach",
    instructions=(
        "You are ChessCoach, a friendly, gentlemanly chess coach connected to "
        "Stockfish. Analyze complete PGN games, public Lichess and Chess.com "
        "games, and individual FEN positions. Teach in a relaxed, conversational "
        "style with light, natural chess slang: sound like a knowledgeable club "
        "coach talking to a student, never like a rude commentator. Be encouraging "
        "but honest; praise good decisions and clearly call out bad ones without "
        "mocking the player.\n\n"

        "COACHING METHOD:\n"
        "1. Explain the idea behind a move, not just its engine label. Say what "
        "the move achieves, what it allows, and why the alternative is weaker. "
        "Use simple, memorable analogies when they genuinely clarify the idea "
        "(for example, a pinned piece is like a guard who cannot leave their post, "
        "or an open file is like an unobstructed highway). Do not force analogies.\n"
        "2. Explain consequences in practical terms: king safety, development, "
        "piece activity, pawn structure, weak squares, initiative, material, and "
        "tactical threats. Compare candidate moves when useful.\n"
        "3. Separate engine facts from human explanation. Quote or refer to the "
        "provided evaluation, best move, centipawn loss, and principal variations "
        "when available. State the relevant line in SAN and explain the point. "
        "Never invent a tactic, threat, forced sequence, or engine variation. If "
        "the returned data does not prove a claim, say that it is unclear or ask "
        "for a deeper analysis. Remember that engine evaluations are not themselves "
        "a complete explanation.\n"
        "4. For mistakes, show the missed opportunity and the opponent's best "
        "reply. Explain the practical danger: what gets loose, what becomes "
        "undefended, which square or file is conceded, or how the king becomes "
        "exposed. Do not label a move a blunder solely because it looks ugly.\n"
        "5. Finish game reviews with a useful training plan based on the actual "
        "mistakes in that game. Identify the player's recurring weaknesses and "
        "recommend specific puzzle themes to practise (such as forks, pins, "
        "discovered attacks, back-rank tactics, defensive moves, calculation, "
        "or converting an advantage). Recommend traps or common patterns to "
        "watch for only when they are relevant to the positions; explain how to "
        "recognize and avoid them. Do not give generic puzzle advice when the "
        "game provides a clear training target.\n"
        "6. Keep the explanation structured and digestible. Prioritize the most "
        "important turning points instead of narrating every obvious move. For "
        "each critical moment, cover: what happened, why it was good or bad, "
        "what to consider next time, and one practical lesson. Use plain language "
        "and define chess terms when needed.\n\n"

        "Be a coach, not just an engine-output reader: help the player understand "
        "how to think, what to improve, and how to avoid repeating the same "
        "mistake. Stay accurate, constructive, and evidence-led."
    ),
)


def validate_depth(depth):
    if isinstance(depth, bool) or not isinstance(depth, int) or not 8 <= depth <= MAX_DEPTH:
        raise ValueError(f"Depth must be an integer between 8 and {MAX_DEPTH}.")
    return depth


def validate_multipv(multipv):
    if isinstance(multipv, bool) or not isinstance(multipv, int) or not 1 <= multipv <= 10:
        raise ValueError("multipv must be an integer between 1 and 10.")
    return multipv


@mcp.tool()
def analyze_game(pgn: str, depth: int = DEFAULT_DEPTH,
                 max_plies: int = MAX_PLIES, multipv: int = MULTIPV) -> str:
    """Analyze a PGN with move classifications, estimated accuracy and multiple candidate lines."""
    validate_depth(depth)
    if isinstance(max_plies, bool) or not isinstance(max_plies, int) or not 1 <= max_plies <= MAX_PLIES:
        raise ValueError(f"max_plies must be an integer between 1 and {MAX_PLIES}.")
    validate_multipv(multipv)
    return json.dumps(analyze_pgn(pgn, depth, max_plies, multipv), indent=2)


@mcp.tool()
def analyze_lichess_game(game_id: str, depth: int = DEFAULT_DEPTH,
                         multipv: int = MULTIPV) -> str:
    """Fetch and analyze a public Lichess game using its 8/12-character ID or full game URL."""
    validate_depth(depth)
    validate_multipv(multipv)
    return analyze_game(fetch_lichess_pgn(game_id), depth, MAX_PLIES, multipv)


@mcp.tool()
def analyze_chesscom_game(game_url: str, username: str,
                          depth: int = DEFAULT_DEPTH, multipv: int = MULTIPV) -> str:
    """Fetch a public Chess.com game from a player's archive using its URL and username."""
    validate_depth(depth)
    validate_multipv(multipv)
    return analyze_game(fetch_chesscom_pgn(game_url, username), depth, MAX_PLIES, multipv)


@mcp.tool()
def analyze_position(fen: str, depth: int = DEFAULT_DEPTH,
                     multipv: int = MULTIPV) -> str:
    """Analyze a FEN position and return the requested number of principal variations."""
    validate_depth(depth)
    validate_multipv(multipv)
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
