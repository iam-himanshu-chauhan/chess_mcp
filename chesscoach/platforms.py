import re
from urllib.parse import urlparse

import requests

HEADERS = {"User-Agent": "ChessCoach/1.0 (personal chess analysis)"}


def fetch_lichess_pgn(game_id):
    game_id = game_id.strip()
    if not re.fullmatch(r"[a-zA-Z0-9]{8}", game_id):
        raise ValueError("Invalid Lichess game ID.")
    response = requests.get(
        f"https://lichess.org/game/export/{game_id}",
        headers={**HEADERS, "Accept": "application/x-chess-pgn"},
        timeout=30,
    )
    if response.status_code == 404:
        raise ValueError("Lichess game not found.")
    if response.status_code == 429:
        raise RuntimeError("Lichess rate limit reached. Try again later.")
    response.raise_for_status()
    pgn = response.text.strip()
    if not pgn or "[Event " not in pgn:
        raise ValueError("Invalid PGN returned by Lichess.")
    return pgn


def fetch_chesscom_pgn(game_url):
    """Resolve a public Chess.com game URL through its published-data API."""
    parsed = urlparse(game_url.strip())
    if parsed.scheme not in ("http", "https") or parsed.netloc.lower() not in {
        "chess.com", "www.chess.com"
    }:
        raise ValueError("Pass a full public chess.com game URL.")

    match = re.search(r"/game/(?:live|daily)/([a-z0-9-]+)", parsed.path, re.I)
    if not match:
        raise ValueError("Could not identify a Chess.com game URL.")

    # Chess.com publishes game archives by username/month. Find the username
    # in the URL path, then scan that player's archive list for this game.
    parts = [p for p in parsed.path.split("/") if p]
    game_index = next((i for i, p in enumerate(parts) if p.lower() == "game"), None)
    if game_index is None or game_index == 0:
        raise ValueError("Chess.com URL must include the player's profile path.")
    username = parts[game_index - 1]
    archives_url = f"https://api.chess.com/pub/player/{username}/games/archives"
    archives_response = requests.get(archives_url, headers=HEADERS, timeout=30)
    archives_response.raise_for_status()
    archives = archives_response.json().get("archives", [])

    target = game_url.rstrip("/")
    for archive_url in reversed(archives):
        response = requests.get(archive_url, headers=HEADERS, timeout=30)
        if response.status_code == 429:
            raise RuntimeError("Chess.com rate limit reached. Try again later.")
        response.raise_for_status()
        for game in response.json().get("games", []):
            urls = {str(game.get("url", "")).rstrip("/"),
                    str(game.get(" pgn_url", "")).rstrip("/")}
            if target in urls or any(target.endswith("/" + u.split("/")[-1]) for u in urls if u):
                pgn = game.get("pgn")
                if pgn:
                    return pgn
    raise ValueError(
        "Game not found in the player's public Chess.com archives. "
        "You can also pass its PGN to analyze_game."
    )
