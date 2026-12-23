import re
from urllib.parse import urlparse

import requests

HEADERS = {"User-Agent": "ChessCoach/1.0 (personal chess analysis)"}
REQUEST_TIMEOUT = 30


def _request(url, *, headers=None):
    """Make a bounded HTTP request and turn network failures into useful errors."""
    try:
        response = requests.get(
            url,
            headers=headers or HEADERS,
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        return response
    except requests.Timeout as exc:
        raise RuntimeError(f"Request timed out while contacting {urlparse(url).netloc}.") from exc
    except requests.ConnectionError as exc:
        raise RuntimeError(f"Could not connect to {urlparse(url).netloc}. Check your internet connection.") from exc
    except requests.RequestException as exc:
        raise RuntimeError(f"Request to {urlparse(url).netloc} failed: {exc}") from exc


def normalize_lichess_game_id(game_id):
    """Accept an 8/12-character Lichess ID or a full lichess.org game URL."""
    if not isinstance(game_id, str):
        raise ValueError("Lichess game ID must be text.")

    value = game_id.strip()
    if not value:
        raise ValueError("Provide a Lichess game ID or game URL.")

    # Also accept a domain pasted without an explicit scheme.
    if value.lower().startswith(("lichess.org/", "www.lichess.org/")):
        value = "https://" + value

    if "://" in value:
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or parsed.hostname not in {
            "lichess.org", "www.lichess.org"
        }:
            raise ValueError("Pass a Lichess game ID or a URL from lichess.org.")

        parts = [part for part in parsed.path.split("/") if part]
        if parts and parts[0].lower() == "game":
            parts = parts[1:]
        if not parts:
            raise ValueError("Could not find a game ID in that Lichess URL.")
        value = parts[0]

    if not re.fullmatch(r"[a-zA-Z0-9]{8}(?:[a-zA-Z0-9]{4})?", value):
        raise ValueError(
            "Invalid Lichess game ID. Use an 8/12-character ID or a full Lichess game URL."
        )
    return value[:8]


def fetch_lichess_pgn(game_id):
    game_id = normalize_lichess_game_id(game_id)
    url = f"https://lichess.org/game/export/{game_id}"
    try:
        response = requests.get(
            url,
            headers={**HEADERS, "Accept": "application/x-chess-pgn"},
            timeout=REQUEST_TIMEOUT,
        )
    except requests.Timeout as exc:
        raise RuntimeError("Lichess took too long to respond. Try again.") from exc
    except requests.RequestException as exc:
        raise RuntimeError(f"Could not fetch the Lichess game: {exc}") from exc

    if response.status_code == 404:
        raise ValueError("Lichess game not found. Check that the game is public and the URL is correct.")
    if response.status_code == 429:
        raise RuntimeError("Lichess rate limit reached. Try again later.")
    try:
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(f"Lichess returned HTTP {response.status_code}.") from exc

    pgn = response.text.strip()
    if not pgn or "[Event " not in pgn:
        raise ValueError("Lichess did not return a valid PGN for this game.")
    return pgn


def fetch_chesscom_pgn(game_url, username):
    """Find a public game in a player's Chess.com published game archives."""
    if not isinstance(game_url, str):
        raise ValueError("Chess.com game URL must be text.")
    parsed = urlparse(game_url.strip())
    if parsed.scheme not in ("http", "https") or parsed.hostname not in {
        "chess.com", "www.chess.com"
    }:
        raise ValueError("Pass a full public chess.com game URL.")

    match = re.fullmatch(r"/game/(?:live|daily)/([a-z0-9-]+)/?", parsed.path, re.I)
    if not match:
        raise ValueError("Could not identify a Chess.com game ID in that URL.")
    target_id = match.group(1).lower()

    if not isinstance(username, str):
        raise ValueError("Chess.com username must be text.")
    username = username.strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,30}", username):
        raise ValueError("Invalid Chess.com username. Use only letters, numbers, underscores or hyphens.")

    archives_url = f"https://api.chess.com/pub/player/{username}/games/archives"
    archives_response = _request(archives_url)
    try:
        archives = archives_response.json().get("archives", [])
    except (ValueError, AttributeError) as exc:
        raise RuntimeError("Chess.com returned an invalid archives response.") from exc

    if not isinstance(archives, list):
        raise RuntimeError("Chess.com returned an unexpected archives format.")

    for archive_url in reversed(archives):
        archive = _request(archive_url)
        try:
            games = archive.json().get("games", [])
        except (ValueError, AttributeError) as exc:
            raise RuntimeError("Chess.com returned an invalid game archive.") from exc

        if not isinstance(games, list):
            raise RuntimeError("Chess.com returned an unexpected game archive format.")

        for game in games:
            if not isinstance(game, dict):
                continue
            game_url_path = urlparse(game.get("url", "")).path.rstrip("/")
            game_match = re.search(r"/game/(?:live|daily)/([a-z0-9-]+)", game_url_path, re.I)
            if game_match and game_match.group(1).lower() == target_id:
                pgn = game.get("pgn")
                if isinstance(pgn, str) and pgn.strip():
                    return pgn.strip()

    raise ValueError(
        "Game not found in that player's public Chess.com archives. "
        "Check the username/game URL, or pass the PGN to analyze_game."
    )
