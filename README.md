# Kalah

A Kalah (Mancala) implementation with a minimax AI, a stateless FastAPI backend, and a PySide6/QML desktop UI.

## Rules

Each player has 6 pits (6 seeds each at start) and one store. On your turn, pick a non-empty pit on your side: seeds are sown counter-clockwise, skipping the opponent's store. Two special rules apply:

- **Extra turn** — last seed lands in your own store.
- **Capture** — last seed lands in an empty pit on your side and the directly opposite pit is non-empty; both pits' seeds go into your store.

The game ends when one side is fully empty; remaining seeds on the other side go to that player's store. Most seeds wins.

## Project layout

```
kalah/
├── engine.py          # Game rules + minimax AI (no dependencies)
├── api.py             # Stateless FastAPI REST server
├── ui_main.py         # PySide6 backend (QML property bridge)
├── main.qml           # Qt Quick UI with animations
├── tests/
│   └── test_engine.py # Pytest unit tests for the engine
├── requirements.txt        # API deps (fastapi, uvicorn)
└── requirements-ui.txt     # UI dep (pyside6)
```

## Setup

```bash
cd kalah
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-ui.txt   # only needed for the desktop UI
```

## Running

### Desktop UI

```bash
python ui_main.py
```

On headless Linux add `QT_QUICK_BACKEND=software QT_QPA_PLATFORM=xcb` before the command.

### REST API

```bash
uvicorn api:app --reload
```

Interactive docs at `http://localhost:8000/docs`.

### Tests

```bash
pip install pytest
pytest tests/
```

## REST API

### `GET /kalah/new`

Start a new game.

| Query param    | Default | Description |
|----------------|---------|-------------|
| `seeds`        | `6`     | Seeds per pit |
| `human_player` | `0`     | `0` = human goes first, `1` = AI goes first |
| `strength`     | `3`     | AI strength 1–5 |

Returns a `GameState` JSON object.

### `POST /kalah/move`

Submit the human's move. The server applies it, lets the AI respond (including any extra turns), and returns the updated state.

Request body:

```json
{
  "board": [6,6,6,6,6,6,0,6,6,6,6,6,6,0],
  "current_player": 0,
  "human_player": 0,
  "pit": 2,
  "strength": 3
}
```

The `board` and `current_player` fields should be echoed back from the previous response — the API is stateless.

### `GameState` response

```json
{
  "board": [...],        // 14 integers
  "current_player": 0,  // whose turn it is next
  "done": false,
  "result": null         // null=ongoing, 0=p0 wins, 1=p1 wins, -1=draw
}
```

## AI

The AI uses minimax search with alpha-beta pruning. The heuristic is the difference between the two stores (player 0's perspective). The strength slider maps 1–5 to search depths 2–10:

| Strength | Depth | Character |
|----------|-------|-----------|
| 1        | 2     | Easy — looks 2 plies ahead |
| 2        | 4     | Casual |
| 3        | 6     | Default |
| 4        | 8     | Strong |
| 5        | 10    | Very hard |

## Board encoding

The board is a flat list of 14 integers:

```
index:  0  1  2  3  4  5  [6]  7  8  9 10 11 12  [13]
        ←── player 0 pits ──→  store  ←── player 1 pits ──→  store
```

Moves are identified by pit index (0–5 for player 0, 7–12 for player 1).
