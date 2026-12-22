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

```powershell
pip install -r requirements.txt
```

Make sure the `stockfish` executable and `cloudflared` are both on PATH. Or set `STOCKFISH_PATH` to the full path of your Stockfish executable.

## Run normally

Start both services with:

```powershell
python run.py
```

This starts the Cloudflare Quick Tunnel and MCP server together. Keep the terminal open while using ChessCoach. Press Ctrl+C to stop both.

## Development: keep the tunnel alive

You no longer need to recreate the Quick Tunnel after every Python code change.

**Terminal 1 — start the tunnel once:**

```powershell
python tunnel.py
```

Wait for it to print the MCP URL. Keep this terminal running.

**Terminal 2 — start or restart the MCP server:**

```powershell
python server.py
```

Now edit your Python files and restart only `server.py`. The tunnel process and public URL remain unchanged. The tunnel hostname is stored in the temporary `.cloudflare-host` file and read by the server at startup.

If you stop the tunnel, the temporary hostname file is removed. Quick Tunnel URLs are temporary, so a new URL is expected when you start a new tunnel process.

The local server listens on `http://127.0.0.1:8000/mcp`.

## MCP tools

| Tool | What it does |
| --- | --- |
| `analyze_game` | Analyze a PGN |
| `analyze_lichess_game` | Fetch a public Lichess game by ID or URL and analyze it |
| `analyze_chesscom_game` | Fetch a public Chess.com game using its URL and username |
| `analyze_position` | Analyze a FEN position and return multiple principal variations |
| `get_best_move` | Return the best line for a FEN |
| `engine_info` | Show the Stockfish executable and engine identity |

## Run regression tests

```powershell
python -m unittest discover -s tests -v
```

## Example prompts

- "Analyze this PGN and explain my biggest mistakes."
- "Analyze this Lichess game: `https://lichess.org/game/ZLEOruL5` (or just `ZLEOruL5`)."
- "Analyze this Chess.com game URL for username `your_username`."
- "Give me five candidate lines for this FEN."

Have fun. And yes, Stockfish will probably roast your opening. 🙂
