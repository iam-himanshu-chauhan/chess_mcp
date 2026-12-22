# ChessCoach ♟️

A small MCP server that lets ChatGPT use Stockfish to look at chess games and positions. Stockfish does the calculating; the AI does the explaining.

## What it can do

- Analyze a full PGN.
- Analyze a public Lichess game using its game ID.
- Analyze a public Chess.com game using its game URL and the player's Chess.com username.
- Analyze a position from FEN.
- Return multiple engine lines (principal variations).
- Classify moves from best to blunder and estimate each player's accuracy.

Accuracy is an approximation based on engine centipawn loss. It is **not** Chess.com's proprietary formula. This version avoids inventing "brilliant", "great", or "book" labels without the extra context needed to justify them.

## Setup

You need Python 3.11+ and Stockfish installed.

Install dependencies:

```bash
pip install -r requirements.txt
```

Make sure the `stockfish` executable is on PATH, or set `STOCKFISH_PATH` to its full path.

Run the server:

```bash
python server.py
```

The MCP server listens on `http://127.0.0.1:8000/mcp`.

For a temporary public tunnel, run `tunnel.bat` in another terminal. A trycloudflare hostname changes between runs, so set `CLOUDFLARE_HOST` to the current hostname before starting the MCP server. Example in Windows CMD:

```bat
set CLOUDFLARE_HOST=your-host.trycloudflare.com
python server.py
```

## MCP tools

| Tool | What it does |
| --- | --- |
| `analyze_game` | Analyze a PGN |
| `analyze_lichess_game` | Fetch a public Lichess game by ID and analyze it |
| `analyze_chesscom_game` | Fetch a public Chess.com game using its URL and username |
| `analyze_position` | Analyze a FEN and return multiple principal variations |
| `get_best_move` | Return the best line for a FEN |
| `engine_info` | Show the Stockfish executable and engine identity |

## Example prompts

- "Analyze this PGN and explain my biggest mistakes."
- "Analyze this Lichess game: `ZLEOruL5`."
- "Analyze this Chess.com game URL for username `your_username`."
- "Give me five candidate lines for this FEN."

Have fun. And yes, Stockfish will probably roast your opening. 🙂
