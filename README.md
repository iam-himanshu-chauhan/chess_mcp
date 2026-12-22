# ChessCoach ♟️

A small MCP server that lets ChatGPT use Stockfish to look at chess games and positions. Stockfish does the calculating; the AI does the explaining.

## What it can do

- Analyze a full PGN.
- Analyze a public Lichess game using its 8/12-character ID or full game URL.
- Analyze a public Chess.com game using its game URL and the player's Chess.com username.
- Analyze a position from FEN.
- Return multiple engine lines (principal variations).
- Classify moves from best to blunder and estimate each player's accuracy.

Accuracy is an approximation based on engine centipawn loss. It is **not** Chess.com's proprietary formula. This version avoids inventing "brilliant", "great", or "book" labels without the extra context needed to justify them.

## Setup

You need Python 3.11+, Stockfish, and `cloudflared` installed.

Install Python dependencies:

```bash
pip install -r requirements.txt
```

Make sure the `stockfish` executable and `cloudflared` are both on PATH. Or set `STOCKFISH_PATH` to the full path of your Stockfish executable.

## Run everything

Just run:

```bash
python run.py
```

That's it. `run.py` will:

1. Start a Cloudflare Quick Tunnel pointing at the local MCP server.
2. Read the generated `trycloudflare.com` hostname from cloudflared's output.
3. Pass that hostname to ChessCoach automatically.
4. Start the MCP server with the matching allowed-host and origin settings.

No copying the tunnel URL into the code or environment every time. Keep this terminal open while using ChessCoach. Press Ctrl+C to stop both processes.

The MCP endpoint is:

```
https://<generated-hostname>/mcp
```

The local server listens on `http://127.0.0.1:8000`.

## MCP tools

| Tool | What it does |
| --- | --- |
| `analyze_game` | Analyze a PGN |
| `analyze_lichess_game` | Fetch a public Lichess game by ID or URL and analyze it |
| `analyze_chesscom_game` | Fetch a public Chess.com game using its URL and username |
| `analyze_position` | Analyze a FEN and return multiple principal variations |
| `get_best_move` | Return the best line for a FEN |
| `engine_info` | Show the Stockfish executable and engine identity |

## Run regression tests

Run the built-in tests from the repository root:

```bash
python -m unittest discover -s tests -v
```

## Example prompts

- "Analyze this PGN and explain my biggest mistakes."
- "Analyze this Lichess game: `https://lichess.org/game/ZLEOruL5` (or just `ZLEOruL5`)."
- "Analyze this Chess.com game URL for username `your_username`."
- "Give me five candidate lines for this FEN."

Have fun. And yes, Stockfish will probably roast your opening. 🙂
