"""ViewModel for the offline inspection window.

Seeded with the finished recording when a session ends. Re-applies the
processing mode over the FULL session (not the rolling window) whenever
the user changes channel or mode - the Matplotlib view only renders.
"""
import numpy as np
from PySide6.QtCore import QObject, Signal

from models.signal_processor import SignalMode, apply_mode


class OfflineViewModel(QObject):
    """Holds one finished recording and serves it per channel and mode.

    Stays empty until `load_session`, so building the window up front
    (before any streaming has happened) is harmless. MODE_LABELS lets
    the View fill its selector without importing from models/.
    """

    offline_updated = Signal(object, object)   # x (s), y - full session

    MODE_LABELS = [mode.value for mode in SignalMode]

    def __init__(self, parent=None):
        """Start with no recording; defaults match the View's selectors."""
        super().__init__(parent)
        self.recording: np.ndarray | None = None
        self.fs = 2000.0
        self.selected_channel = 0
        self.selected_mode = SignalMode.ORIGINAL

    def load_session(self, recording: np.ndarray, fs: float) -> None:
        """Receive the full recording; resets channel/mode to defaults."""
        self.recording = recording
        self.fs = fs
        self.selected_channel = 0
        self.selected_mode = SignalMode.ORIGINAL
        self._emit()

    def set_channel(self, index: int) -> None:
        """Select a channel (clamped) and re-emit the full session."""
        if self.recording is None:
            return
        self.selected_channel = min(max(int(index), 0), self.recording.shape[0] - 1)
        self._emit()

    def set_mode(self, mode_label: str) -> None:
        """Select the processing mode from its GUI label and re-emit.

        Unlike the live ViewModel there is no status bar here, so an
        unknown label is simply ignored.
        """
        try:
            self.selected_mode = SignalMode(mode_label)
        except ValueError:
            return                      # unknown label from the GUI: ignore
        self._emit()

    def _emit(self) -> None:
        """Re-process the whole session and emit it; no-op when empty."""
        if self.recording is None or self.recording.shape[1] == 0:
            return
        y = apply_mode(self.recording[self.selected_channel], self.fs, self.selected_mode)
        x = np.arange(self.recording.shape[1]) / self.fs
        self.offline_updated.emit(x, y)
