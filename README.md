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

Now edit your Python files and restart only `server.py`. **Do not restart `tunnel.py` or use `run.py` for each code change.** The tunnel process and public URL remain unchanged while the MCP server restarts.

The tunnel hostname is stored in the temporary `.cloudflare-host` file. `analyzer/config.py` reads it when `server.py` starts, so the tunnel must be running first.

When you finish development, press Ctrl+C in Terminal 2 to stop the MCP server, then press Ctrl+C in Terminal 1 to stop the tunnel. If you stop the tunnel, its temporary hostname file is removed. Quick Tunnel URLs are temporary, so a new URL is expected the next time you start `tunnel.py`.

**Important:** Use either the normal workflow (`python run.py`) or the two-terminal development workflow above. Do not run both at the same time; they use the same local port.

The local server listens on `http://127.0.0.1:8000/mcp`.

### Development troubleshooting

- If the tunnel terminal does not print a URL, check that `cloudflared` is installed and available on PATH.
- If `server.py` cannot bind to port 8000, stop any other ChessCoach/server process already using that port.
- If you restart the tunnel, use the newly printed MCP URL in ChatGPT because a Quick Tunnel URL can change.
- If you only restart `server.py`, keep using the existing MCP URL.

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
