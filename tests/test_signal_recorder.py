"""Tests for the session sample store."""
import numpy as np

from models.signal_recorder import SignalRecorder


def _recorder() -> SignalRecorder:
    """Recorder with a tiny window so the rolling cap is easy to assert."""
    return SignalRecorder(sampling_rate=10, channels=2, window_seconds=1)  # cap: 10


def _packet(channels: int, samples: int, start: int) -> np.ndarray:
    """Packet whose values encode the global sample index (+1000 per channel)."""
    base = np.arange(start, start + samples, dtype=np.float64)
    return np.vstack([base + 1000 * ch for ch in range(channels)])


def test_full_recording_concatenates_all_packets_in_order():
    """Packets are joined along time, in arrival order, without gaps."""
    recorder = _recorder()
    recorder.append([_packet(2, 3, 0), _packet(2, 3, 3)])
    np.testing.assert_array_equal(recorder.full_recording(), _packet(2, 6, 0))


def test_rolling_window_keeps_only_the_newest_samples():
    """Past the cap the window holds the tail, and drops the oldest."""
    recorder = _recorder()
    recorder.append([_packet(2, 8, 0), _packet(2, 8, 8)])   # 16 samples total
    window = recorder.rolling_window()
    assert window.shape == (2, 10)
    np.testing.assert_array_equal(window[0], np.arange(6, 16, dtype=np.float64))


def test_rolling_window_returns_everything_when_below_cap():
    """Before the cap is reached nothing is trimmed or padded."""
    recorder = _recorder()
    recorder.append([_packet(2, 4, 0)])
    assert recorder.rolling_window().shape == (2, 4)


def test_signal_time_counts_all_samples_not_just_the_window():
    """Elapsed time tracks everything received, including trimmed samples."""
    recorder = _recorder()
    recorder.append([_packet(2, 8, 0), _packet(2, 8, 8)])
    assert recorder.signal_time_seconds == 16 / 10


def test_has_data_requires_at_least_two_samples():
    """One sample is not plottable, so has_data stays False until two."""
    recorder = _recorder()
    assert not recorder.has_data
    recorder.append([_packet(2, 1, 0)])
    assert not recorder.has_data          # one sample cannot draw a line
    recorder.append([_packet(2, 1, 1)])
    assert recorder.has_data


def test_clear_resets_everything():
    """A reconnect starts from zero: no samples, no time, empty arrays."""
    recorder = _recorder()
    recorder.append([_packet(2, 5, 0)])
    recorder.clear()
    assert not recorder.has_data
    assert recorder.signal_time_seconds == 0.0
    assert recorder.full_recording().shape == (2, 0)
    assert recorder.rolling_window().shape == (2, 0)
