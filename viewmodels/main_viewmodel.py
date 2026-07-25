"""ViewModel for the live streaming side.

Owns the QTimer polling loop (10 ms), the connection lifecycle, and all
live-view state (selected channel, mode, all-channels toggle). Models
raise or latch flags; this class translates them into Qt signals - the
Views never see a socket or an exception.
"""
import numpy as np
from PySide6.QtCore import QObject, QTimer, Signal

from models.signal_processor import SignalMode, apply_mode
from models.signal_recorder import SignalRecorder
from models.tcp_client_model import TcpClientModel

SAMPLING_RATE = 2000.0
TICK_MS = 10
# The 32-channel view refreshes every 10th tick (~100 ms): filtering all
# channels at 100 Hz would be 32x the work for no visible benefit.
ALL_CHANNELS_EVERY_N_TICKS = 10


class MainViewModel(QObject):
    """Drives the live session: polling, processing, and view state.

    The View calls the `*_clicked` / `set_*` methods and renders what
    arrives on the signals below; it never touches a model. MODE_LABELS
    is exposed so the View can fill its mode selector without importing
    from models/ (the boundary lint forbids that).
    """

    plot_updated = Signal(object, object)          # x (s), y - selected channel
    all_channels_updated = Signal(object, object)  # x (s), Y (32, W) - current mode
    status_updated = Signal(str)                   # connection status / errors
    signal_time_updated = Signal(float)            # elapsed signal time (s)
    session_ended = Signal(object, float)          # full recording (32, N), fs

    MODE_LABELS = [mode.value for mode in SignalMode]

    def __init__(self, tcp: TcpClientModel | None = None,
                 recorder: SignalRecorder | None = None, parent=None):
        """Build the ViewModel and its (stopped) polling timer.

        `tcp` and `recorder` are injectable so a caller can substitute
        fakes; both default to real instances for normal use.
        """
        super().__init__(parent)
        self.tcp = tcp or TcpClientModel()
        self.recorder = recorder or SignalRecorder(sampling_rate=SAMPLING_RATE)
        self.selected_channel = 0
        self.selected_mode = SignalMode.ORIGINAL
        self.all_channels_active = False
        self.is_streaming = False
        self._tick_count = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)

    # ---- called by the View ------------------------------------------------

    def connect_clicked(self, port_text: str) -> None:
        """Validate the port, connect, and start streaming immediately."""
        if self.is_streaming:
            return
        try:
            port = int(port_text)
        except ValueError:
            self.status_updated.emit("Enter a valid port (1-65535).")
            return
        if not 1 <= port <= 65535:
            self.status_updated.emit("Enter a valid port (1-65535).")
            return
        self.recorder.clear()
        try:
            self.tcp.connect(port)
        except OSError as error:
            self.status_updated.emit(f"Could not connect: {error}")
            return
        self.is_streaming = True
        self._tick_count = 0
        self.status_updated.emit(f"Connected to localhost:{port} - streaming.")
        self._timer.start(TICK_MS)

    def disconnect_clicked(self) -> None:
        """Stop the session on the user's request."""
        self._end_session("Disconnected.")

    def set_channel(self, index: int) -> None:
        """Clamp instead of raising - an invalid index must never crash."""
        self.selected_channel = min(max(int(index), 0), TcpClientModel.CHANNELS - 1)

    def set_mode(self, mode_label: str) -> None:
        """Select the processing mode from its GUI label.

        An unrecognised label is reported in the status bar and
        otherwise ignored, so a stale selector cannot break streaming.
        """
        try:
            self.selected_mode = SignalMode(mode_label)
        except ValueError:
            self.status_updated.emit(f"Unknown mode: {mode_label}")

    def toggle_all_channels(self, active: bool) -> None:
        """Enable or disable the 32-channel updates."""
        self.all_channels_active = bool(active)

    # ---- QTimer tick ---------------------------------------------------------

    def _on_tick(self) -> None:
        """Poll the socket once (every TICK_MS) and refresh the views."""
        packets = self.tcp.receive_data()
        # Append BEFORE the lost-check so the stream's tail is recorded.
        self.recorder.append(packets)
        if self.tcp.connection_lost:
            self._end_session("Stream ended.")
            return
        if self.recorder.has_data:
            self._emit_live_update()

    def _emit_live_update(self) -> None:
        """Process the rolling window and emit it to the live views.

        The selected channel is emitted every tick; the 32-channel view
        only every ALL_CHANNELS_EVERY_N_TICKS, and only while active.
        """
        window = self.recorder.rolling_window()
        x = self._seconds_axis(window.shape[1])
        try:
            y = apply_mode(window[self.selected_channel], SAMPLING_RATE, self.selected_mode)
        except ValueError as error:
            self.status_updated.emit(f"Processing error: {error}")
            return
        self.plot_updated.emit(x, y)
        self.signal_time_updated.emit(self.recorder.signal_time_seconds)
        self._tick_count += 1
        if self.all_channels_active and self._tick_count % ALL_CHANNELS_EVERY_N_TICKS == 0:
            processed = apply_mode(window, SAMPLING_RATE, self.selected_mode)
            self.all_channels_updated.emit(x, processed)

    def _seconds_axis(self, window_samples: int) -> np.ndarray:
        """Absolute signal time: the window's right edge is the total
        received time, so the axis scrolls with the recording."""
        end = self.recorder.signal_time_seconds
        start = end - window_samples / SAMPLING_RATE
        return np.linspace(start, end, window_samples, endpoint=False)

    def _end_session(self, message: str) -> None:
        """Single exit path for user disconnect, stream end, and drops."""
        if not self.is_streaming:
            return
        self._timer.stop()
        self.is_streaming = False
        self.tcp.disconnect()
        if self.recorder.has_data:
            self.status_updated.emit(message)
            self.session_ended.emit(self.recorder.full_recording(), SAMPLING_RATE)
        else:
            self.status_updated.emit(f"{message} No data recorded.")
