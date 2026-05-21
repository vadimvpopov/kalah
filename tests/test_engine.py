"""Unit tests for the Kalah engine."""
import pytest
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from engine import KalahState, best_move, PITS, SIZE, STRENGTH_DEPTHS, _STORE, _SIDE, _opposite


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_state(board, player=0):
    s = object.__new__(KalahState)
    s.board = list(board)
    s.current_player = player
    s.done = False
    return s


# ---------------------------------------------------------------------------
# Board initialisation
# ---------------------------------------------------------------------------

def test_initial_board_default_seeds():
    s = KalahState(seeds=6)
    assert s.board == [6, 6, 6, 6, 6, 6, 0, 6, 6, 6, 6, 6, 6, 0]

def test_initial_player_is_zero():
    assert KalahState().current_player == 0

def test_initial_not_done():
    assert not KalahState().done

def test_total_seeds_preserved_after_init():
    assert sum(KalahState(seeds=4).board) == 48

def test_custom_seeds():
    s = KalahState(seeds=3)
    assert s.board[:6] == [3, 3, 3, 3, 3, 3]
    assert s.board[7:13] == [3, 3, 3, 3, 3, 3]
    assert s.board[6] == s.board[13] == 0


# ---------------------------------------------------------------------------
# Board geometry helpers
# ---------------------------------------------------------------------------

def test_opposite_symmetry():
    for i in range(PITS):
        assert _opposite(_opposite(i)) == i

def test_opposite_pairs():
    assert _opposite(0) == 12
    assert _opposite(5) == 7
    assert _opposite(2) == 10


# ---------------------------------------------------------------------------
# Legal moves
# ---------------------------------------------------------------------------

def test_legal_moves_initial_player0():
    assert KalahState().legal_moves() == list(range(6))

def test_legal_moves_initial_player1():
    s = KalahState()
    s.current_player = 1
    assert s.legal_moves() == list(range(7, 13))

def test_legal_moves_exclude_empty_pits():
    s = KalahState()
    s.board[0] = 0
    s.board[3] = 0
    moves = s.legal_moves()
    assert 0 not in moves
    assert 3 not in moves
    assert all(m in range(6) for m in moves)

def test_no_legal_moves_when_side_empty():
    board = [0] * SIZE
    board[_STORE[0]] = 36
    board[_STORE[1]] = 36
    s = make_state(board, player=0)
    assert s.legal_moves() == []


# ---------------------------------------------------------------------------
# Clone
# ---------------------------------------------------------------------------

def test_clone_is_independent():
    s = KalahState()
    c = s.clone()
    c.board[0] = 99
    c.current_player = 1
    assert s.board[0] == 6
    assert s.current_player == 0


# ---------------------------------------------------------------------------
# Extra turn
# ---------------------------------------------------------------------------

def test_extra_turn_player0():
    # pit 5 has 1 seed → lands in store 6 → extra turn for player 0
    board = [6, 6, 6, 6, 6, 1, 0, 6, 6, 6, 6, 6, 6, 0]
    s = make_state(board, player=0)
    s.step(5)
    assert s.current_player == 0

def test_extra_turn_player1():
    # pit 7 has 6 seeds → lands in store 13 → extra turn for player 1
    board = [6, 6, 6, 6, 6, 6, 0, 6, 6, 6, 6, 6, 6, 0]
    s = make_state(board, player=1)
    s.step(7)
    assert s.current_player == 1

def test_no_extra_turn_on_regular_move():
    # pit 0 with 1 seed -> lands at pit 1, no extra turn
    board = [1, 6, 6, 6, 6, 6, 0, 6, 6, 6, 6, 6, 6, 0]
    s = make_state(board, player=0)
    s.step(0)
    assert s.current_player == 1


# ---------------------------------------------------------------------------
# Capture
# ---------------------------------------------------------------------------

def test_capture_player0():
    # pit 2 has 1 seed; pit 3 is empty; _opposite(3)=9 has 5 seeds
    board = [6, 6, 1, 0, 6, 6, 0, 6, 6, 5, 6, 6, 6, 0]
    s = make_state(board, player=0)
    store_before = s.board[_STORE[0]]
    s.step(2)
    assert s.board[3] == 0
    assert s.board[9] == 0
    assert s.board[_STORE[0]] == store_before + 1 + 5

def test_no_capture_when_opposite_empty():
    # pit 2 has 1 seed; pit 3 is empty; opposite _opposite(3)=9 is also empty
    board = [6, 6, 1, 0, 6, 6, 0, 6, 6, 0, 6, 6, 6, 0]
    s = make_state(board, player=0)
    store_before = s.board[_STORE[0]]
    s.step(2)
    assert s.board[3] == 1      # seed was placed, not captured
    assert s.board[_STORE[0]] == store_before  # store unchanged


# ---------------------------------------------------------------------------
# Seed conservation
# ---------------------------------------------------------------------------

def test_seeds_conserved_through_multiple_moves():
    s = KalahState()
    total = sum(s.board)
    for pit in [2, 9, 0, 7, 5]:
        if not s.done and pit in s.legal_moves():
            s.step(pit)
    assert sum(s.board) == total

def test_seeds_conserved_after_capture():
    board = [6, 6, 1, 0, 6, 6, 0, 6, 6, 6, 6, 5, 6, 0]
    s = make_state(board, player=0)
    total = sum(s.board)
    s.step(2)
    assert sum(s.board) == total


# ---------------------------------------------------------------------------
# Game end
# ---------------------------------------------------------------------------

def test_game_ends_when_side_cleared():
    board = [0, 0, 0, 0, 0, 1, 10, 0, 0, 0, 0, 0, 0, 10]
    s = make_state(board, player=0)
    s.step(5)
    assert s.done

def test_game_end_sweeps_remaining_seeds():
    board = [0, 0, 0, 0, 0, 1, 10, 0, 0, 0, 0, 0, 0, 10]
    s = make_state(board, player=0)
    s.step(5)
    assert all(s.board[i] == 0 for i in range(6))
    assert all(s.board[i] == 0 for i in range(7, 13))
    assert sum(s.board) == 21   # 1 sown seed + 10 + 10 stores

def test_result_player0_wins():
    board = [0] * SIZE
    board[_STORE[0]] = 40
    board[_STORE[1]] = 32
    s = make_state(board)
    s.done = True
    assert s.result() == 0

def test_result_player1_wins():
    board = [0] * SIZE
    board[_STORE[0]] = 30
    board[_STORE[1]] = 42
    s = make_state(board)
    s.done = True
    assert s.result() == 1

def test_result_draw():
    board = [0] * SIZE
    board[_STORE[0]] = 36
    board[_STORE[1]] = 36
    s = make_state(board)
    s.done = True
    assert s.result() == -1

def test_result_none_when_ongoing():
    assert KalahState().result() is None


# ---------------------------------------------------------------------------
# step_with_frames
# ---------------------------------------------------------------------------

def test_step_with_frames_returns_list():
    s = KalahState()
    frames = s.step_with_frames(0)
    assert isinstance(frames, list)
    assert len(frames) >= 2

def test_step_with_frames_board_size_correct():
    s = KalahState()
    for frame in s.step_with_frames(0):
        assert len(frame) == SIZE

def test_step_with_frames_same_final_state_as_step():
    s1 = KalahState()
    s2 = KalahState()
    s1.step(3)
    s2.step_with_frames(3)
    assert s1.board == s2.board
    assert s1.current_player == s2.current_player


# ---------------------------------------------------------------------------
# AI: best_move
# ---------------------------------------------------------------------------

def test_best_move_returns_legal_move_player0():
    s = KalahState()
    assert best_move(s, depth=2) in s.legal_moves()

def test_best_move_returns_legal_move_player1():
    s = KalahState()
    s.current_player = 1
    assert best_move(s, depth=2) in s.legal_moves()

def test_best_move_legal_across_all_strength_depths():
    s = KalahState()
    for depth in STRENGTH_DEPTHS.values():
        assert best_move(s.clone(), depth=depth) in s.legal_moves()

def test_best_move_takes_extra_turn_when_only_better_option():
    # pit 5 (1 seed → store 6, extra turn, then pit 0 gains +1) vs
    # pit 0 (1 seed → pit 1, immediate turn loss).
    # Board chosen so captures cannot fire — opp pits of reachable targets are empty.
    board = [1, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0]
    s = make_state(board, player=0)
    assert best_move(s, depth=2) == 5

def test_best_move_captures_when_clearly_profitable():
    # pit 1 (1 seed) → captures opposite pit 10 (4 seeds) for +5 material.
    # pit 0 (3 seeds) offers no capture.
    board = [3, 1, 0, 0, 0, 0, 0, 0, 0, 0, 4, 4, 4, 0]
    s = make_state(board, player=0)
    assert best_move(s, depth=4) == 1

def test_best_move_does_not_raise_at_game_end_position():
    # Near end — only one legal move; should not error.
    board = [0, 0, 0, 0, 0, 3, 5, 0, 0, 0, 0, 0, 0, 4]
    s = make_state(board, player=0)
    assert best_move(s, depth=2) == 5


# ---------------------------------------------------------------------------
# STRENGTH_DEPTHS constant
# ---------------------------------------------------------------------------

def test_strength_depths_keys():
    assert set(STRENGTH_DEPTHS.keys()) == {1, 2, 3, 4, 5}

def test_strength_depths_increasing():
    depths = [STRENGTH_DEPTHS[k] for k in sorted(STRENGTH_DEPTHS)]
    assert depths == sorted(depths)

def test_strength_depths_positive():
    assert all(d > 0 for d in STRENGTH_DEPTHS.values())
