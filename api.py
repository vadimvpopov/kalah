"""FastAPI REST interface for the Kalah engine.

Run with:
    uvicorn api:app --reload

Endpoints
---------
GET  /kalah/new          Start a new game (AI moves first if human_player=1).
POST /kalah/move         Submit the human's move; AI responds immediately.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, field_validator
from typing import Optional

from engine import KalahState, best_move, SIZE, STRENGTH_DEPTHS

app = FastAPI(title="Kalah API")


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class GameState(BaseModel):
    board: list[int]          # 14 elements
    current_player: int       # whose turn it is next (after AI has played)
    done: bool
    result: Optional[int]     # 0=p0 wins, 1=p1 wins, -1=draw, None=ongoing


class MoveRequest(BaseModel):
    board: list[int]
    current_player: int
    human_player: int         # 0 or 1 — which side the human plays
    pit: int                  # pit index the human wants to sow from
    strength: int = 3         # AI strength 1 (shallow) – 5 (deep)

    @field_validator("board")
    @classmethod
    def _check_board(cls, v: list[int]) -> list[int]:
        if len(v) != SIZE:
            raise ValueError(f"board must have exactly {SIZE} elements")
        return v

    @field_validator("strength")
    @classmethod
    def _check_strength(cls, v: int) -> int:
        if v not in STRENGTH_DEPTHS:
            raise ValueError("strength must be between 1 and 5")
        return v


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build(board: list[int], current_player: int) -> KalahState:
    s = object.__new__(KalahState)
    s.board = list(board)
    s.current_player = current_player
    s.done = False
    return s


def _to_response(state: KalahState) -> GameState:
    return GameState(
        board=state.board,
        current_player=state.current_player,
        done=state.done,
        result=state.result(),
    )


def _ai_play(state: KalahState, ai: int, depth: int) -> None:
    """Let the AI play until it's no longer its turn (handles extra turns)."""
    while not state.done and state.current_player == ai:
        state.step(best_move(state, depth=depth))


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/kalah/new", response_model=GameState)
def new_game(seeds: int = 6, human_player: int = 0, strength: int = 3):
    """
    Start a fresh game.

    - **seeds**: seeds per pit at the start (default 6)
    - **human_player**: 0 if the human plays first, 1 if the AI plays first
    - **strength**: AI search depth, 1 (easy) to 5 (hard)
    """
    if strength not in STRENGTH_DEPTHS:
        raise HTTPException(status_code=422, detail="strength must be between 1 and 5")
    state = KalahState(seeds=seeds)
    _ai_play(state, 1 - human_player, depth=STRENGTH_DEPTHS[strength])
    return _to_response(state)


@app.post("/kalah/move", response_model=GameState)
def make_move(req: MoveRequest):
    """
    Submit the human's move.  The server applies it, then plays all AI turns
    (including any extra turns the AI earns), and returns the resulting state.

    The client should send the full board + current_player echoed back from the
    previous response — the API is intentionally stateless.
    """
    state = _build(req.board, req.current_player)
    human = req.human_player
    ai = 1 - human
    depth = STRENGTH_DEPTHS[req.strength]

    if state.current_player != human:
        raise HTTPException(status_code=400, detail="Not the human player's turn")
    if req.pit not in state.legal_moves():
        raise HTTPException(status_code=400, detail="Illegal move")

    state.step(req.pit)
    _ai_play(state, ai, depth=depth)
    return _to_response(state)
