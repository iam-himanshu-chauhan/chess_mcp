import re
from urllib.parse import urlparse

import requests

HEADERS = {"User-Agent": "ChessCoach/1.0 (personal chess analysis)"}


def normalize_lichess_game_id(game_id):
    """Accept an 8/12-character Lichess ID or a full lichess.org game URL."""
    value = game_id.strip()
    if not value:
        raise ValueError("Provide a Lichess game ID or game URL.")

    # Extract the game identifier from URLs such as:
    # https://lichess.org/game/7bA3aOSt6Fpp or https://lichess.org/7bA3aOSt6Fpp/white
    if "://" in value:
        parsed = urlparse(value)
        if parsed.hostname not in {"lichess.org", "www.lichess.org"}:
            raise ValueError("Pass a Lichess game ID or a URL from lichess.org.")
        parts = [part for part in parsed.path.split("/") if part]
        if parts and parts[0] == "game":
            parts = parts[1:]
        if not parts:
            raise ValueError("Could not find a game ID in that Lichess URL.")
        value = parts[0]

    # Lichess URLs may contain the 12-character full ID; the export API
    # expects the canonical first 8 characters.
    if not re.fullmatch(r"[a-zA-Z0-9]{8}(?:[a-zA-Z0-9]{4})?", value):
        raise ValueError(
            "Invalid Lichess game ID. Use an 8-character ID or a full Lichess game URL."
        )
    return value[:8]


def fetch_lichess_pgn(game_id):
    game_id = normalize_lichess_game_id(game_id)
    response = requests.get(
        f"https://lichess.org/game/export/{game_id}",
        headers={**HEADERS, "Accept": "application/x-chess-pgn"},
        timeout=30,
    )
    if response.status_code == 404:
        raise ValueError("Lichess game not found. Check that the game is public and the URL is correct.")
    if response.status_code == 429:
        raise RuntimeError("Lichess rate limit reached. Try again later.")
    response.raise_for_status()
    pgn = response.text.strip()
    if not pgn or "[Event " not in pgn:
        raise ValueError("Lichess did not return a valid PGN for this game.")
    return pgn


def fetch_chesscom_pgn(game_url, username):
    """Find a public game in a player's Chess.com published game archives."""
    parsed = urlparse(game_url.strip())
    if parsed.scheme not in ("http", "https") or parsed.netloc.lower() not in {
        "chess.com", "www.chess.com"
    }:
        raise ValueError("Pass a full public chess.com game URL.")

    match = re.search(r"/game/(?:live|daily)/([a-z0-9-]+)", parsed.path, re.I)
    if not match:
        raise ValueError("Could not identify a Chess.com game ID in that URL.")
    target_id = match.group(1).lower()

    username = username.strip()
    if not username:
        raise ValueError("Chess.com username is required to look up its public archives.")

    archives_url = f"https://api.chess.com/pub/player/{username}/games/archives"
    archives_response = requests.get(archives_url, headers=HEADERS, timeout=30)
    if archives_response.status_code == 404:
        raise ValueError("Chess.com player not found.")
    archives_response.raise_for_status()
    archives = archives_response.json().get("archives", [])

    for archive_url in reversed(archives):
        response = requests.get(archive_url, headers=HEADERS, timeout=30)
        if response.status_code == 429:
            raise RuntimeError("Chess.com rate limit reached. Try again later.")
        response.raise_for_status()
        for game in response.json().get("games", []):
            game_url_path = urlparse(game.get("url", "")).path.rstrip("/")
            game_match = re.search(r"/game/(?:live|daily)/([a-z0-9-]+)", game_url_path, re.I)
            if game_match and game_match.group(1).lower() == target_id:
                pgn = game.get("pgn")
                if pgn:
                    return pgn
    raise ValueError(
        "Game not found in that player's public Chess.com archives. "
        "Check the username/game URL, or pass the PGN to analyze_game."
    )
