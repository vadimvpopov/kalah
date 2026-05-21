"""Kalah (Mancala) game engine with minimax + alpha-beta AI."""

from __future__ import annotations
from typing import Optional

PITS = 6
SIZE = 2 * PITS + 2  # 14 slots total

# Board layout:
#   [0..5]  player 0 pits   [6]  player 0 store
#   [7..12] player 1 pits   [13] player 1 store
_STORE = [PITS, SIZE - 1]                        # [6, 13]
_SIDE  = [range(0, PITS), range(PITS + 1, SIZE - 1)]  # [range(0,6), range(7,13)]


def _opposite(pit: int) -> int:
    """Pit on the opposing side directly across the board."""
    return SIZE - 2 - pit   # 0↔12, 1↔11, 2↔10, 3↔9, 4↔8, 5↔7


class KalahState:
    __slots__ = ("board", "current_player", "done")

    def __init__(self, seeds: int = 6) -> None:
        self.board: list[int] = [seeds] * PITS + [0] + [seeds] * PITS + [0]
        self.current_player: int = 0
        self.done: bool = False

    def clone(self) -> KalahState:
        s = object.__new__(KalahState)
        s.board = self.board[:]
        s.current_player = self.current_player
        s.done = self.done
        return s

    def legal_moves(self) -> list[int]:
        return [i for i in _SIDE[self.current_player] if self.board[i] > 0]

    def step(self, pit: int) -> None:
        """Apply a move in-place. current_player stays the same on an extra turn."""
        self.step_with_frames(pit)

    def step_with_frames(self, pit: int) -> list[list[int]]:
        """Apply a move in-place and return one board snapshot per stage.

        Snapshots are emitted at:
          - pit emptied
          - after each seed is placed
          - after a capture (if any)
          - final state for this move
        """
        frames: list[list[int]] = []
        p = self.current_player
        seeds = self.board[pit]
        self.board[pit] = 0
        frames.append(list(self.board))          # pit emptied

        skip = _STORE[1 - p]
        pos = pit
        while seeds:
            pos = (pos + 1) % SIZE
            if pos == skip:
                pos = (pos + 1) % SIZE
            self.board[pos] += 1
            seeds -= 1
            frames.append(list(self.board))      # one seed placed

        extra_turn = (pos == _STORE[p])

        if pos == _STORE[p]:
            self._collect_if_done()
        else:
            # Capture: last seed lands in own empty pit and opposite is non-empty
            if pos in _SIDE[p] and self.board[pos] == 1:
                opp = _opposite(pos)
                if self.board[opp] > 0:
                    self.board[_STORE[p]] += 1 + self.board[opp]
                    self.board[pos] = 0
                    self.board[opp] = 0
                    frames.append(list(self.board))  # capture applied

            self._collect_if_done()
            if not self.done:
                self.current_player ^= 1

        frames.append(list(self.board))          # final state for this move
        return frames

    def _collect_if_done(self) -> None:
        """End the game if any side is empty; sweep remaining seeds to their stores."""
        for p in (0, 1):
            if all(self.board[i] == 0 for i in _SIDE[p]):
                for q in (0, 1):
                    for i in _SIDE[q]:
                        self.board[_STORE[q]] += self.board[i]
                        self.board[i] = 0
                self.done = True
                return

    def result(self) -> Optional[int]:
        """0 = player 0 wins, 1 = player 1 wins, -1 = draw, None = game ongoing."""
        if not self.done:
            return None
        s0, s1 = self.board[_STORE[0]], self.board[_STORE[1]]
        if s0 > s1:
            return 0
        if s1 > s0:
            return 1
        return -1


# ---------------------------------------------------------------------------
# Minimax with alpha-beta pruning
# ---------------------------------------------------------------------------

_INF = float("inf")

# Maps UI strength levels 1-5 to minimax search depths.
STRENGTH_DEPTHS = {1: 2, 2: 4, 3: 6, 4: 8, 5: 10}

# Maps UI strength levels 1-5 to minimax search depths.
STRENGTH_DEPTHS = {1: 2, 2: 4, 3: 6, 4: 8, 5: 10}


def _score(board: list[int]) -> float:
    """Heuristic: store difference from player 0's perspective."""
    return board[_STORE[0]] - board[_STORE[1]]


def _minimax(state: KalahState, depth: int, alpha: float, beta: float) -> float:
    if state.done or depth == 0:
        return _score(state.board)

    moves = state.legal_moves()
    if not moves:
        return _score(state.board)

    if state.current_player == 0:  # maximising
        v = -_INF
        for m in moves:
            child = state.clone()
            child.step(m)
            v = max(v, _minimax(child, depth - 1, alpha, beta))
            alpha = max(alpha, v)
            if alpha >= beta:
                break
        return v
    else:  # minimising
        v = _INF
        for m in moves:
            child = state.clone()
            child.step(m)
            v = min(v, _minimax(child, depth - 1, alpha, beta))
            beta = min(beta, v)
            if alpha >= beta:
                break
        return v


def best_move(state: KalahState, depth: int = 10) -> int:
    """Return the best pit index for the current player."""
    p = state.current_player
    moves = state.legal_moves()
    assert moves, "No legal moves available"

    best_val = -_INF if p == 0 else _INF
    best_m = moves[0]
    alpha, beta = -_INF, _INF

    for m in moves:
        child = state.clone()
        child.step(m)
        val = _minimax(child, depth - 1, alpha, beta)
        if p == 0 and val > best_val:
            best_val, best_m = val, m
            alpha = max(alpha, val)
        elif p == 1 and val < best_val:
            best_val, best_m = val, m
            beta = min(beta, val)

    return best_m
