import io

import chess
import chess.pgn

from .engine import analyze_board, score_cp, format_score
from .grading import classify_move, estimate_accuracy

MATE_SCORE = 100000


def _terminal_score(board, perspective):
    """Return a mate-scale score from perspective for a finished position."""
    outcome = board.outcome(claim_draw=False)
    if outcome is None:
        return None
    if outcome.winner is None:
        return 0
    return MATE_SCORE if outcome.winner == perspective else -MATE_SCORE


def analyze_pgn(pgn, depth, max_plies, multipv=3):
    if not isinstance(pgn, str) or not pgn.strip():
        raise ValueError("PGN must be a non-empty text string.")

    game = chess.pgn.read_game(io.StringIO(pgn))
    if game is None:
        raise ValueError("Could not read PGN. Check that the supplied text contains a valid game.")
    if game.errors:
        raise ValueError(f"PGN contains errors: {game.errors}")

    board = game.board()
    moves = []
    losses = {"White": [], "Black": []}
    mainline = list(game.mainline_moves())

    for ply, move in enumerate(mainline):
        if ply >= max_plies or board.is_game_over(claim_draw=False):
            break
        if move not in board.legal_moves:
            raise ValueError(f"Illegal move at ply {ply + 1}.")

        mover = board.turn
        player = "White" if mover == chess.WHITE else "Black"
        move_number = board.fullmove_number
        san = board.san(move)
        fen_before = board.fen()

        before = analyze_board(board, depth, multipv)
        if not before:
            raise RuntimeError(
                f"Stockfish returned no analysis for {player}'s move {move_number} ({san})."
            )

        best = before[0]
        best_score = score_cp(best["score"], mover)
        if best_score is None:
            raise RuntimeError("Stockfish did not provide a usable evaluation.")

        board.push(move)
        fen_after = board.fen()
        terminal_score = _terminal_score(board, mover)

        if terminal_score is not None:
            played_score = terminal_score
            after = []
        else:
            after = analyze_board(board, depth, 1)
            if not after:
                raise RuntimeError(
                    f"Stockfish returned no analysis after {player}'s move {move_number} ({san})."
                )
            played_score = score_cp(after[0]["score"], mover)
            if played_score is None:
                raise RuntimeError("Stockfish did not provide a usable post-move evaluation.")

        loss = max(0, best_score - played_score)
        losses[player].append(loss)
        is_engine_best = move.uci() == best["best_move_uci"]

        moves.append({
            "ply": ply + 1,
            "move_number": move_number,
            "player": player,
            "played": san,
            "played_uci": move.uci(),
            "classification": classify_move(loss, is_engine_best),
            "centipawn_loss": round(loss / 100, 2),
            "best_move": best["best_move"],
            "best_line": best["pv"],
            "alternatives": [
                {"move": item["best_move"], "evaluation": item["evaluation"],
                 "line": item["pv"]}
                for item in before
            ],
            "evaluation_before": format_score(best_score),
            "evaluation_after": format_score(played_score),
            "fen_before": fen_before,
            "fen_after": fen_after,
            "depth": depth,
        })

    analyzed_all_moves = len(moves) == len(mainline)
    return {
        "game": {
            "white": game.headers.get("White", "Unknown"),
            "black": game.headers.get("Black", "Unknown"),
            "result": game.headers.get("Result", "*"),
            "event": game.headers.get("Event", "Unknown"),
            "opening": game.headers.get("Opening", "Unknown"),
            "depth": depth,
            "multipv": multipv,
        },
        "moves": moves,
        "total_plies": len(moves),
        "plies_in_pgn": len(mainline),
        "truncated": not analyzed_all_moves,
        "accuracy": {
            "white": estimate_accuracy(losses["White"]),
            "black": estimate_accuracy(losses["Black"]),
            "method": "Approximation based on average engine centipawn loss; not Chess.com's formula.",
        },
    }
