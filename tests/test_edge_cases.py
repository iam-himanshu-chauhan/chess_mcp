import unittest
from unittest.mock import Mock, patch

import chess

from analyzer.platforms import normalize_lichess_game_id, fetch_lichess_pgn
from analyzer.game_analysis import _terminal_score


class LichessIdTests(unittest.TestCase):
    def test_accepts_short_id(self):
        self.assertEqual(normalize_lichess_game_id("7bA3aOSt"), "7bA3aOSt")

    def test_accepts_full_id_and_uses_short_id(self):
        self.assertEqual(normalize_lichess_game_id("7bA3aOSt6Fpp"), "7bA3aOSt")

    def test_accepts_game_url(self):
        self.assertEqual(
            normalize_lichess_game_id("https://lichess.org/game/7bA3aOSt6Fpp"),
            "7bA3aOSt",
        )

    def test_accepts_player_side_url(self):
        self.assertEqual(
            normalize_lichess_game_id("https://lichess.org/7bA3aOSt6Fpp/white"),
            "7bA3aOSt",
        )

    def test_accepts_domain_without_scheme(self):
        self.assertEqual(
            normalize_lichess_game_id("lichess.org/game/7bA3aOSt6Fpp"),
            "7bA3aOSt",
        )

    def test_rejects_foreign_host_and_bad_id(self):
        with self.assertRaises(ValueError):
            normalize_lichess_game_id("https://example.com/game/7bA3aOSt")
        with self.assertRaises(ValueError):
            normalize_lichess_game_id("short")

    @patch("analyzer.platforms.requests.get")
    def test_404_has_clear_message(self, get):
        get.return_value = Mock(status_code=404)
        with self.assertRaisesRegex(ValueError, "Lichess game not found"):
            fetch_lichess_pgn("7bA3aOSt")


class TerminalScoreTests(unittest.TestCase):
    def test_checkmate_score_is_from_requested_players_perspective(self):
        board = chess.Board()
        for san in ["e4", "e5", "Qh5", "Nc6", "Bc4", "Nf6", "Qxf7#"]:
            board.push_san(san)

        self.assertEqual(_terminal_score(board, chess.WHITE), 100000)
        self.assertEqual(_terminal_score(board, chess.BLACK), -100000)

    def test_stalemate_is_zero(self):
        board = chess.Board("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")
        self.assertTrue(board.is_stalemate())
        self.assertEqual(_terminal_score(board, chess.WHITE), 0)

    def test_non_terminal_position_returns_none(self):
        self.assertIsNone(_terminal_score(chess.Board(), chess.WHITE))


if __name__ == "__main__":
    unittest.main()
