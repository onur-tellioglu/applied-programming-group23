"""Stores every sample received during one streaming session.

Split from the TCP model on purpose (spec section 4): the transport
returns packets and forgets them; this class owns history. It serves
both the live rolling window and the full offline recording from one
source of truth.

Packets are kept in a Python list and only concatenated on demand -
concatenating onto a growing array every tick would be O(N^2) over a
session and visibly slow down the live view.
"""
import numpy as np


class SignalRecorder:
    """Accumulates the packets of one session and serves two views of them.

    The live plot asks for `rolling_window()` (the newest few seconds);
    the offline window asks for `full_recording()` (everything). Both
    are derived from the same packet list, so they can never disagree.
    """

    def __init__(
        self,
        sampling_rate: float = 2000.0,
        channels: int = 32,
        window_seconds: float = 10.0,
    ):
        """Configure an empty recorder.

        `window_seconds` sets how much history the live view shows; it
        is converted to a sample count once, here, so the hot tick path
        does no arithmetic on it.
        """
        self.sampling_rate = sampling_rate
        self.channels = channels
        self.window_size = int(sampling_rate * window_seconds)
        self._packets: list[np.ndarray] = []
        self._total_samples = 0

    def append(self, packets: list[np.ndarray]) -> None:
        """Store new packets (each shaped (channels, samples))."""
        for packet in packets:
            self._packets.append(packet)
            self._total_samples += packet.shape[1]

    @property
    def has_data(self) -> bool:
        """True once there is enough data to draw a line (two samples)."""
        return self._total_samples >= 2

    @property
    def signal_time_seconds(self) -> float:
        """Elapsed signal time, derived from received samples (not wall clock)."""
        return self._total_samples / self.sampling_rate

    def rolling_window(self) -> np.ndarray:
        """The newest `window_size` samples for the live plot.

        Walks the packet list from the end, so the cost is bounded by
        the window size - not by the session length.
        """
        if not self._packets:
            return np.empty((self.channels, 0))
        tail: list[np.ndarray] = []
        collected = 0
        for packet in reversed(self._packets):
            tail.append(packet)
            collected += packet.shape[1]
            if collected >= self.window_size:
                break
        window = np.concatenate(tail[::-1], axis=1)
        return window[:, -self.window_size:]

    def full_recording(self) -> np.ndarray:
        """The entire session, concatenated once, for the offline plot."""
        if not self._packets:
            return np.empty((self.channels, 0))
        return np.concatenate(self._packets, axis=1)

    def clear(self) -> None:
        """Drop the previous session (called before each new connect)."""
        self._packets = []
        self._total_samples = 0
