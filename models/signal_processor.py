"""Pure signal-processing functions and the `SignalMode` enum (spec §5.3).

Day-1 §5.3 interface stub -- Task 4 replaces the `bandpass`/`rms` bodies
with the real Butterworth band-pass / windowed RMS DSP. This module exists
now only so `main_viewmodel` (Task 7) has a stable import target; the
placeholder bodies below are not the final signal processing.

No classes with state, no Qt, no I/O: both the live and offline
viewmodels call the same free functions here, so the two views can
never drift to different parameters.
"""
from enum import StrEnum

import numpy as np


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
    """Band-pass filter a signal (Day-1 §5.3 interface stub).

    Placeholder body: returns `data` unchanged, preserving shape and
    dtype, so callers depending on this contract work today. Task 4
    replaces this with a real `scipy.signal.butter` + `filtfilt`
    Butterworth band-pass (zero-phase), applied per channel.
    """
    return data


def rms(data: np.ndarray, fs: float = 2000, window_ms: float = 100.0) -> np.ndarray:
    """Compute a moving-window RMS envelope (Day-1 §5.3 interface stub).

    Placeholder body: returns `np.abs(data)`, which is non-negative and
    shape-preserving like the real RMS output, so callers depending on
    this contract work today. Task 4 replaces this with the real
    centered moving-window RMS (vectorized via `uniform_filter1d`).
    """
    return np.abs(data)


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
