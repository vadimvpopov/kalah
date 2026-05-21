"""PySide6 + QML desktop UI for testing the Kalah engine.

Run with:
    QT_QUICK_BACKEND=software QT_QPA_PLATFORM=xcb python ui_main.py
"""

import sys
from pathlib import Path

from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

from engine import KalahState, best_move, STRENGTH_DEPTHS

# ms between each animation frame (one seed placed = one frame)
_FRAME_MS  = 250
# extra pause frames inserted between moves so the eye can follow transitions
_PAUSE_FRAMES = 2


class KalahBackend(QObject):
    stateChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._state    = KalahState()
        self._human    = 0
        self._strength = 3
        self._game_id  = 0
        self._frames: list[list[int]] = []

        self._timer = QTimer(self)
        self._timer.setInterval(_FRAME_MS)
        self._timer.timeout.connect(self._advance_frame)

    # ------------------------------------------------------------------ #
    # Properties
    # ------------------------------------------------------------------ #

    @Property(list, notify=stateChanged)
    def board(self):
        return self._frames[0] if self._frames else self._state.board

    @Property(int, notify=stateChanged)
    def currentPlayer(self):
        return self._state.current_player

    @Property(bool, notify=stateChanged)
    def done(self):
        return self._state.done

    @Property(int, notify=stateChanged)
    def result(self):
        r = self._state.result()
        return -2 if r is None else r

    @Property(int, notify=stateChanged)
    def humanPlayer(self):
        return self._human

    @Property(int, notify=stateChanged)
    def gameId(self):
        return self._game_id

    @Property(bool, notify=stateChanged)
    def animating(self):
        return bool(self._frames)

    @Property(int, notify=stateChanged)
    def strength(self):
        return self._strength

    # ------------------------------------------------------------------ #
    # Slots
    # ------------------------------------------------------------------ #

    @Slot()
    def newGame(self):
        self._timer.stop()
        self._frames.clear()
        self._state   = KalahState()
        self._game_id += 1
        self._ai_play_instant()
        self.stateChanged.emit()

    @Slot(int)
    def makeMove(self, pit: int):
        if self._frames:          # block input while animating
            return
        if self._state.done:
            return
        if self._state.current_player != self._human:
            return
        if pit not in self._state.legal_moves():
            return

        depth = STRENGTH_DEPTHS[self._strength]
        frames: list[list[int]] = []

        # Human's move — apply to _state and collect per-seed frames
        frames.extend(self._state.step_with_frames(pit))
        frames.extend([frames[-1]] * _PAUSE_FRAMES)

        # AI's response(s) — same approach, including any extra turns
        ai = 1 - self._human
        while not self._state.done and self._state.current_player == ai:
            ai_pit = best_move(self._state, depth=depth)
            frames.extend(self._state.step_with_frames(ai_pit))
            frames.extend([frames[-1]] * _PAUSE_FRAMES)

        self._frames = frames
        self._timer.start()
        self.stateChanged.emit()  # show first frame immediately

    @Slot(int)
    def setHumanPlayer(self, player: int):
        self._human = player
        self.newGame()

    @Slot(int)
    def setStrength(self, strength: int):
        if strength in STRENGTH_DEPTHS:
            self._strength = strength
            self.stateChanged.emit()

    # ------------------------------------------------------------------ #
    # Internal
    # ------------------------------------------------------------------ #

    def _advance_frame(self):
        if self._frames:
            self._frames.pop(0)
        if not self._frames:
            self._timer.stop()
        self.stateChanged.emit()

    def _ai_play_instant(self):
        """Used by newGame — AI first move with no animation."""
        depth = STRENGTH_DEPTHS[self._strength]
        ai = 1 - self._human
        while not self._state.done and self._state.current_player == ai:
            self._state.step(best_move(self._state, depth=depth))


def main():
    app = QGuiApplication(sys.argv)
    engine = QQmlApplicationEngine()

    backend = KalahBackend()
    engine.rootContext().setContextProperty("backend", backend)

    qml_file = Path(__file__).parent / "main.qml"
    engine.load(qml_file)

    if not engine.rootObjects():
        sys.exit(1)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
