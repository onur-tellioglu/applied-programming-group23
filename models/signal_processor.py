"""Pure signal-processing functions and the `SignalMode` enum (spec §5.3).

Parameters (documented in the README as required by the assignment):
- Band-pass: Butterworth order 4, 20-450 Hz, zero-phase (filtfilt),
  the standard surface-EMG band used in Exercise 2.
- RMS: centered moving window of 100 ms (200 samples at 2000 Hz),
  computed on the band-pass-filtered signal (Exercise 2 pipeline:
  raw -> band-pass -> RMS).

No classes with state, no Qt, no I/O: both the live and offline
viewmodels call the same free functions here, so the two views can
never drift to different parameters.
"""
from enum import StrEnum

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, filtfilt


class SignalMode(StrEnum):
    """Processing mode selectable in the GUI; values double as labels."""

    ORIGINAL = "Original"
    FILTERED = "Filtered"
    RMS = "RMS"


def bandpass(
    data: np.ndarray,
    fs: float = 2000,
    low: float = 20.0,
    high: float = 450.0,
    order: int = 4,
) -> np.ndarray:
    """Zero-phase Butterworth band-pass along the last (time) axis.

    Accepts `(N,)` or `(C, N)` and returns the same shape. Inputs
    shorter than `filtfilt`'s minimum length (its `padlen` of
    `3 * (2 * order + 1)` samples, ~27 for order 4) are returned
    unchanged; the caller decides how to surface that (see
    `MainViewModel`).
    """
    data = np.asarray(data, dtype=np.float64)
    min_samples = 3 * (2 * order + 1) + 1
    if data.shape[-1] < min_samples:
        return data.copy()
    nyquist = fs / 2.0
    b, a = butter(order, [low / nyquist, high / nyquist], btype="band")
    return filtfilt(b, a, data, axis=-1)


def rms(data: np.ndarray, fs: float = 2000, window_ms: float = 100.0) -> np.ndarray:
    """Centered moving-window RMS along the last (time) axis.

    The window spans `round(window_ms/1000 * fs)` samples (200 at the
    default 100 ms / 2000 Hz). Vectorized via a uniform (moving-average)
    filter over the squared signal: O(N) per channel instead of the
    reference's O(N * window) double loop. Same shape in and out.
    """
    data = np.asarray(data, dtype=np.float64)
    window = max(1, round(window_ms / 1000.0 * fs))
    mean_square = uniform_filter1d(np.square(data), size=window, axis=-1, mode="nearest")
    return np.sqrt(np.maximum(mean_square, 0.0))


def apply_mode(data: np.ndarray, fs: float, mode: SignalMode) -> np.ndarray:
    """Single dispatch point used by every view (final - not a placeholder).

    Routes to the mode-specific processing:
      - ORIGINAL -> `data` unchanged
      - FILTERED -> `bandpass(data, fs)`
      - RMS -> `rms(bandpass(data, fs), fs)` (RMS is computed on the
        band-pass-filtered signal, matching the Exercise 2 pipeline:
        raw -> band-pass -> RMS)

    Raises `ValueError` for any value that is not a `SignalMode` member,
    so an invalid label from the GUI never propagates as a silent no-op.
    """
    if mode == SignalMode.ORIGINAL:
        return data
    if mode == SignalMode.FILTERED:
        return bandpass(data, fs)
    if mode == SignalMode.RMS:
        return rms(bandpass(data, fs), fs)
    raise ValueError(f"Unknown signal mode: {mode!r}")
