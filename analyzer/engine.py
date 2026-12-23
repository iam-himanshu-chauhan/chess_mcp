import atexit
import threading

import chess
import chess.engine

from .config import STOCKFISH_PATH, MULTIPV

_engine = None
_engine_lock = threading.RLock()


def get_engine():
    global _engine
    with _engine_lock:
        if _engine is None:
            _engine = chess.engine.SimpleEngine.popen_uci(
                STOCKFISH_PATH, timeout=60
            )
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


def format_pv(board, pv):
    position = board.copy()
    san_moves = []
    for move in pv:
        if move not in position.legal_moves:
            break
        san_moves.append(position.san(move))
        position.push(move)
    return " ".join(san_moves)


def analyze_board(board, depth, multipv=MULTIPV):
    with _engine_lock:
        engine = get_engine()
        infos = engine.analyse(
            board,
            chess.engine.Limit(depth=depth),
            multipv=max(1, min(int(multipv), 10)),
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
            "evaluation": format_score(score_cp(info["score"], board.turn)),
            "best_move": board.san(pv[0]),
            "best_move_uci": pv[0].uci(),
            "pv": format_pv(board, pv),
            "depth": info.get("depth", depth),
        })
    return results
