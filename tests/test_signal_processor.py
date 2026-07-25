"""Tests for the pure signal-processing functions.

All synthetic signals are sampled at 2000 Hz to match the application,
keeping the 450 Hz upper cutoff well below the 1000 Hz Nyquist frequency.
"""
import numpy as np
import pytest

from models.signal_processor import SignalMode, apply_mode, bandpass, rms

FS = 2000.0


def _sine(freq_hz: float, seconds: float = 2.0, amplitude: float = 1.0) -> np.ndarray:
    """Build a single-channel sine of known frequency and amplitude."""
    t = np.arange(int(seconds * FS)) / FS
    return amplitude * np.sin(2 * np.pi * freq_hz * t)


def test_bandpass_keeps_in_band_and_removes_out_of_band():
    """A 100 Hz tone survives while a 2 Hz drift is suppressed."""
    in_band = _sine(100.0)      # inside 20-450 Hz
    drift = _sine(2.0)          # below the 20 Hz low cut
    filtered = bandpass(in_band + drift, FS)
    core = slice(500, -500)     # ignore filter edge transients
    correlation = np.corrcoef(filtered[core], in_band[core])[0, 1]
    assert correlation > 0.99
    residual = np.std(filtered[core] - in_band[core])
    assert residual < 0.1 * np.std(in_band)


def test_bandpass_removes_content_above_the_high_cutoff():
    """A 700 Hz tone is suppressed while the 100 Hz tone survives.

    The mirror image of the low-cut test above: without this, only half
    of the 20-450 Hz band would actually be verified.
    """
    in_band = _sine(100.0)
    above_band = _sine(700.0)   # above the 450 Hz high cut, below Nyquist
    filtered = bandpass(in_band + above_band, FS)
    core = slice(500, -500)     # ignore filter edge transients
    correlation = np.corrcoef(filtered[core], in_band[core])[0, 1]
    assert correlation > 0.99
    residual = np.std(filtered[core] - in_band[core])
    assert residual < 0.1 * np.std(in_band)


def test_bandpass_preserves_multichannel_shape():
    """A (C, N) input comes back as (C, N), filtered per channel."""
    data = np.random.default_rng(0).normal(size=(32, 4000))
    assert bandpass(data, FS).shape == (32, 4000)


def test_bandpass_returns_short_input_unchanged():
    """Buffers below filtfilt's padlen pass through instead of raising.

    This is the documented stream-start behaviour the live view relies on.
    """
    short = np.ones(10)
    np.testing.assert_array_equal(bandpass(short, FS), short)


def test_rms_of_sine_approaches_amplitude_over_sqrt2():
    """The RMS of a sine equals its amplitude divided by sqrt(2)."""
    amplitude = 3.0
    value = rms(_sine(100.0, amplitude=amplitude), FS)
    core = slice(500, -500)
    assert np.allclose(value[core], amplitude / np.sqrt(2), rtol=0.05)


def test_rms_preserves_multichannel_shape_and_is_nonnegative():
    """Shape survives and an envelope can never go below zero."""
    data = np.random.default_rng(1).normal(size=(4, 1000))
    out = rms(data, FS)
    assert out.shape == (4, 1000)
    assert np.all(out >= 0)


def test_apply_mode_original_returns_input_values():
    """Original mode is a pass-through, not a filtered signal."""
    data = _sine(50.0)
    np.testing.assert_allclose(apply_mode(data, FS, SignalMode.ORIGINAL), data)


def test_apply_mode_filtered_delegates_to_bandpass():
    """Filtered mode is exactly `bandpass`, with no extra processing.

    This dispatch branch is the one the GUI's "Filtered" selection uses,
    and it was the only branch of `apply_mode` never exercised.
    """
    data = _sine(100.0) + _sine(2.0)
    np.testing.assert_allclose(
        apply_mode(data, FS, SignalMode.FILTERED), bandpass(data, FS)
    )


def test_apply_mode_rms_runs_on_the_filtered_signal_not_the_raw_one():
    """RMS mode follows Exercise 2's order: raw -> band-pass -> RMS.

    Asserting the shape alone would pass either way, so this compares
    against both candidate pipelines and requires the filtered one.
    """
    data = _sine(100.0) + _sine(2.0)        # the 2 Hz drift is filtered out
    out = apply_mode(data, FS, SignalMode.RMS)
    np.testing.assert_allclose(out, rms(bandpass(data, FS), FS))
    assert not np.allclose(out, rms(data, FS))


def test_apply_mode_accepts_gui_labels():
    """The plain label from a combo box works, not just the enum member."""
    out = apply_mode(_sine(50.0), FS, "RMS")
    assert out.shape == (int(2.0 * FS),)


def test_apply_mode_rejects_unknown_mode():
    """An unknown label raises ValueError for the ViewModel to report."""
    with pytest.raises(ValueError):
        apply_mode(np.ones(100), FS, "Bogus")
