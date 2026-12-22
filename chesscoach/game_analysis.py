import io

import chess
import chess.pgn

from .engine import analyze_board, score_cp, format_score
from .grading import classify_move, estimate_accuracy


def analyze_pgn(pgn, depth, max_plies, multipv=3):
    game = chess.pgn.read_game(io.StringIO(pgn))
    if game is None:
        raise ValueError("Could not read PGN.")
    if game.errors:
        raise ValueError(f"PGN errors: {game.errors}")

    board = game.board()
    moves = []
    losses = {"White": [], "Black": []}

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

        before = analyze_board(board, depth, multipv)
        if not before:
            break

        best = before[0]
        best_score = score_cp(best["score"], mover)

        board.push(move)
        fen_after = board.fen()
        after = analyze_board(board, depth, 1)

        # Convert the post-move score back to the player's perspective.
        played_score = score_cp(after[0]["score"], mover) if after else best_score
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
        "accuracy": {
            "white": estimate_accuracy(losses["White"]),
            "black": estimate_accuracy(losses["Black"]),
            "method": "Approximation based on average engine centipawn loss; not Chess.com's formula.",
        },
    }
