import math

# These are practical centipawn-loss bands, not Chess.com's proprietary rules.
def classify_move(loss_cp, is_best=False):
    if is_best and loss_cp <= 10:
        return "Best"
    if loss_cp <= 20:
        return "Excellent"
    if loss_cp <= 50:
        return "Good"
    if loss_cp <= 100:
        return "Inaccuracy"
    if loss_cp <= 200:
        return "Mistake"
    return "Blunder"


def estimate_accuracy(losses_cp):
    """Return a transparent, approximate accuracy score (0-100)."""
    if not losses_cp:
        return None
    average_pawn_loss = sum(max(0, x) for x in losses_cp) / len(losses_cp) / 100
    return round(max(0.0, min(100.0, 100 * math.exp(-0.08 * average_pawn_loss))), 1)
