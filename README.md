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

## Run

Use one command for both normal use and development:

```powershell
python run.py
```

This starts the Cloudflare Quick Tunnel and MCP server together. It prints your MCP URL, then watches project Python files. Whenever you save a Python file, it automatically restarts **only the MCP server**; the Cloudflare tunnel stays running and the public URL does not change.

Keep the terminal open while using ChessCoach. Press Ctrl+C to stop both the server and tunnel.

If you edit `run.py` itself, restart `python run.py` manually because the watcher is running inside that process.

The local server listens on `http://127.0.0.1:8000/mcp`.

### Troubleshooting

- If no tunnel URL appears, check that `cloudflared` is installed and available on PATH.
- If the server cannot bind to port 8000, stop any other process already using that port.
- If the tunnel itself stops, restart `python run.py`; a new Quick Tunnel URL may be generated.
- If the MCP server fails after a code change, the terminal shows its error. Fix the issue and restart `python run.py`.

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
