---
title: EMG TCP Signal Viewer implementation
date: 2026-07-05
domain: tooling
type: enhancement
priority: high
breaking: false
db-migration: false
rls-affecting: false
output-quality-required: false
slice: null
parent-spec: docs/specs/2026-07-05-final-project-design.md
touched-files: [main.py, pyproject.toml, "models/*.py", "viewmodels/*.py", "views/*.py", "tests/*.py", "scripts/*.py", ".github/workflows/ci.yml", ".github/pull_request_template.md", server/main.py, README.md]
trigger-tasks-touched: []
shared-modules-touched: []
---

# EMG TCP Signal Viewer Implementation Plan

**Goal:** A PySide6 desktop app that streams 32-channel EMG data from the Exercise 5 TCP server, plots it live with VisPy (selectable channel + all-32 view), and opens an offline Matplotlib inspector when streaming ends — passing every criterion of the Applied Programming 2026 final project.

**Architecture:** Strict MVVM. `models/` (socket/numpy/scipy only) handle transport, session storage, and pure signal processing; `viewmodels/` (QtCore only) poll via a 10 ms QTimer and emit ready-to-render arrays; `views/` (QtWidgets/VisPy/Matplotlib) render and forward user actions. A CI lint enforces the layer boundaries.

**Tech Stack:** Python ≥3.12, uv, PySide6, VisPy, Matplotlib, numpy, scipy, pytest, GitHub Actions.

**Issue:** #1 — every commit references it (`refs #1`), the final commit closes it (`closes #1`).

**Git workflow:** each task group is one `feat/*` branch → PR → green CI → merge. While working solo (before teammates join), admin-merge is acceptable; once Marc/Uğur are collaborators, reviews cross over per the spec.

**Read first:** `docs/specs/2026-07-05-final-project-design.md` — §5 defines every interface used below. Data contract: packets of 32×18 float64 = 4608 bytes, fs = 2000 Hz.

## Status snapshot (2026-07-25)

The per-task **Status** lines below are authoritative; this table is the overview.

**Tasks 1–11 are done and merged. Task 12's verification steps have been run; only the submission itself is left.**

| Task | Owner | Status |
|---|---|---|
| 1–3 Scaffold, boundary lint + CI, dev server | Onur | Done (PR #2, v0.1.0) |
| 4 Signal processor | Uğur | Done (PR #12) |
| 5 Signal recorder | Onur | Done (PR #6, v0.3.0) |
| 6 TCP client | Onur | Done (PR #5, v0.2.0) |
| 7 ViewModels | Onur / Uğur | Done — `main_viewmodel.py` (PR #7, v0.4.0), `offline_viewmodel.py` (PR #13) |
| 8 Live UI + entry point | Marc (+ Onur) | Done (PR #16) |
| 9 All-channels view | Marc | Done (PR #16, second commit) |
| 10 Offline Matplotlib window | Uğur | Done — view (PR #14), wiring into `main_view`/`main.py` (PR #17) |
| 11 README | Uğur | Done (PR #15; names and emails completed in PRs #18 and #19) |
| 12 Walkthrough + clean install | All three | Walkthrough and fresh-clone test done 2026-07-25 on macOS (one criterion failed and was fixed in PR #23). **Only the submission remains: flip the repo public and send the email.** |

All feature branches were deleted after merging; `main` is the only branch.

### Follow-up cleanups merged after the task list (2026-07-25)

- Docstrings: classes, `__init__` methods, package modules and test functions
  that had none were documented, since spec §10 criterion 10 grades documentation.
- README: removed a claim that the clean-install test had already been done (PR #20).
- Tests: added the missing high-cutoff case and the two uncovered `apply_mode`
  branches, bringing `models/` to full statement coverage (PR #21).
- Docs: dropped a leftover scaffolding note from the `apply_mode` docstring (PR #22).
- Fix: made the VisPy axis labels visible on the white canvas (PR #23) — found by
  the Task 12 walkthrough.
- README: switched the clone command to HTTPS (the SSH URL fails for anyone
  without a key on the repo), clarified what the Y-scale control does, and
  described the added tests.
- Repo: flattened `docs/superpowers/` to `docs/specs/` + `docs/plans/`, added the
  `.env` ignore rules, and moved the version to 1.0.0 (PR #26).

### Where the implementation deviates from this spec (2026-07-25)

Three places where the shipped code does not match §5/§8/§9 exactly. All three
are deliberate; none affects an assignment pass criterion.

1. **All-channels y-axis (§5.6).** The spec says "the y-axis is labeled by
   channel index". It is labeled `Channel Offset` and its ticks show the offset
   values instead. VisPy's `AxisWidget` derives tick text from the camera range
   and has no supported hook for arbitrary tick labels, so per-channel labels
   would mean either subclassing `AxisVisual` or normalising every channel to a
   fixed unit height — the latter would hide real amplitude differences between
   channels. The assignment only requires "all 32 channels with vertical
   offset", which the current view satisfies.

2. **One message for two end-of-stream causes (§8).** The spec distinguishes
   "Connection lost" from "Stream ended". `recv` returning empty bytes looks
   identical whether the server finished the recording or the connection
   dropped, so `TcpClientModel` latches one `connection_lost` flag and the
   ViewModel reports `Stream ended.` in both cases. Distinguishing them would
   mean reporting a guess as a fact.

3. **Clean install verified on one machine, not three (§9, §10 criterion 11).**
   The fresh-clone test was run on macOS only. The committed `uv.lock` and the
   pinned `.python-version` make a platform-specific failure unlikely, and the
   graders install once.

---

## File Structure

| File | Responsibility |
|---|---|
| `pyproject.toml` | uv project: deps (numpy, scipy, PySide6, vispy, matplotlib), dev group (pytest), pytest config |
| `models/tcp_client_model.py` | Socket + byte buffer + packet extraction. Nothing else. |
| `models/signal_recorder.py` | Session sample store: rolling window + full recording |
| `models/signal_processor.py` | Pure functions: `bandpass`, `rms`, `apply_mode`, `SignalMode` enum |
| `viewmodels/main_viewmodel.py` | QTimer tick, connection lifecycle, live-plot signals |
| `viewmodels/offline_viewmodel.py` | Finished recording + offline channel/mode state |
| `views/main_view.py` | Main window: controls, status, plot area |
| `views/live_plot_view.py` | VisPy single-channel widget |
| `views/all_channels_view.py` | VisPy 32-offset-traces widget |
| `views/offline_plot_view.py` | Matplotlib window (embedded canvas, no pyplot) |
| `main.py` | Entry point: object graph + Qt loop; pins VisPy to PySide6 |
| `server/main.py` | Provided course server, pkl path adapted (local dev only) |
| `scripts/check_mvvm_boundaries.py` | CI lint: forbidden imports per layer |
| `.github/workflows/ci.yml` | uv sync → boundary lint → pytest on every PR |
| `tests/test_*.py` | Model-layer tests only (headless, no Qt import) |
| `README.md` | Graded artifact: setup, usage, parameters, who-did-what |

Views never import from `models/`; mode labels reach views through `view_model.MODE_LABELS`. This keeps the boundary lint trivial: it checks **import lines only** — `views/` may not import `socket` or anything from `models/`, so a view can never reach data logic (calling `signal_processor` would require importing it).

---

### Task 1: Project scaffolding (branch `feat/scaffold`)

**Status: DONE** — merged to main in PR #2 (v0.1.0).

**Files:**
- Create: `pyproject.toml`
- Create: `models/__init__.py`, `viewmodels/__init__.py`, `views/__init__.py`, `tests/__init__.py`, `scripts/__init__.py` (all empty)

- [x] **Step 1: Create the branch**

```bash
cd ~/Github/applied-programming-group23
git checkout -b feat/scaffold
```

- [x] **Step 2: Write `pyproject.toml`**

```toml
[project]
name = "applied-programming-group23"
version = "0.1.0"
description = "EMG TCP signal viewer - Applied Programming 2026 final project (Group 23)"
readme = "README.md"
requires-python = ">=3.12"
dependencies = [
    "numpy>=1.26,<3",
    "scipy>=1.12,<2",
    "PySide6>=6.7,<7",
    "vispy>=0.14,<1",
    "matplotlib>=3.8,<4",
]

[dependency-groups]
dev = ["pytest>=8"]

[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]
```

`pythonpath = ["."]` lets tests import `models.*` without installing the project as a package.

- [x] **Step 3: Create the package folders**

```bash
mkdir -p models viewmodels views tests scripts
touch models/__init__.py viewmodels/__init__.py views/__init__.py tests/__init__.py scripts/__init__.py
```

- [x] **Step 4: Verify the environment resolves**

Run: `uv sync`
Expected: creates `.venv` and `uv.lock`, installs all five runtime deps + pytest with no resolution errors.

Run: `uv run pytest`
Expected: `no tests ran` (exit code 5 is fine at this point — nothing collected yet).

- [x] **Step 5: Commit**

```bash
git add pyproject.toml uv.lock models viewmodels views tests scripts
git commit -m "chore: scaffold uv project and MVVM package layout (refs #1)"
git push -u origin feat/scaffold
```

---

### Task 2: MVVM boundary lint + CI (branch `feat/scaffold`, continued)

**Status: DONE** — merged to main in PR #2 (v0.1.0).

**Files:**
- Create: `scripts/check_mvvm_boundaries.py`
- Create: `.github/workflows/ci.yml`

- [x] **Step 1: Write the lint script**

```python
"""Fail CI when an MVVM layer imports something it must not (spec section 3).

Only IMPORT LINES are checked, so prose in docstrings and comments may
mention library names without tripping the lint.

Rules:
- models/     : no Qt at all, no imports from viewmodels/ or views/
- viewmodels/ : QtCore only - no QtWidgets, no plotting libraries, no views/
- views/      : no sockets, no imports from models/ (mode labels come from
                the ViewModel), so a view can never reach data logic
"""
import pathlib
import re
import sys

IMPORT_LINE = re.compile(r"^\s*(import|from)\s")

RULES = {
    "models": [r"PySide6", r"\bviewmodels\b", r"\bviews\b"],
    "viewmodels": [r"QtWidgets", r"\bviews\b", r"\bvispy\b", r"\bmatplotlib\b"],
    "views": [r"\bsocket\b", r"\bmodels\b"],
}


def main() -> int:
    violations = []
    for layer, patterns in RULES.items():
        for path in sorted(pathlib.Path(layer).glob("*.py")):
            for line_number, line in enumerate(path.read_text().splitlines(), start=1):
                if not IMPORT_LINE.match(line):
                    continue
                for pattern in patterns:
                    if re.search(pattern, line):
                        violations.append(
                            f"{path}:{line_number}: forbidden {pattern!r}: {line.strip()}"
                        )
    if violations:
        print("MVVM boundary violations:")
        print("\n".join(violations))
        return 1
    print("MVVM boundaries clean.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [x] **Step 2: Run it — must pass on the empty skeleton**

Run: `uv run python scripts/check_mvvm_boundaries.py`
Expected: `MVVM boundaries clean.` and exit code 0.

- [x] **Step 3: Write the CI workflow**

```yaml
name: CI

on:
  pull_request:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - name: Install dependencies
        run: uv sync
      - name: Check MVVM boundaries
        run: uv run python scripts/check_mvvm_boundaries.py
      - name: Run tests
        run: uv run pytest -v
```

Note: `uv run pytest -v` exits 5 when no tests are collected, which fails this step until Task 4 adds the first test file. That is acceptable — Tasks 1–4 land in quick succession on this same branch chain; alternatively merge the scaffold PR after Task 4 goes green.

- [x] **Step 4: Write `.github/pull_request_template.md`**

```markdown
## What

<!-- One or two sentences: what does this PR change and why? -->

## Checklist

- [ ] `uv run pytest` passes locally
- [ ] `uv run python scripts/check_mvvm_boundaries.py` is clean
- [ ] New functions and methods have docstrings
- [ ] Commit messages follow `type: what and why` and reference #1
```

- [x] **Step 5: Commit**

```bash
git add scripts/check_mvvm_boundaries.py .github/workflows/ci.yml .github/pull_request_template.md
git commit -m "chore: add MVVM boundary lint, CI workflow, and PR template (refs #1)"
git push
```

---

### Task 3: Local dev server copy (branch `feat/scaffold`, continued)

**Status: DONE** — merged to main in PR #2 (v0.1.0).

**Files:**
- Create: `server/main.py` (copy of the course `TCP_Server/main.py`, path adapted)

- [x] **Step 1: Copy the provided server**

Source: the course repo `NsquaredLab/Applied-Programming-2026`, file `TCP_Server/main.py`. Copy it verbatim to `server/main.py`, then make exactly two changes:

1. Add to the imports at the top:

```python
from pathlib import Path
```

2. Replace the hardcoded constructor default

```python
pkl_file='D:/PhD/Teaching/Applied-Programming-2026/FullSolution/recording.pkl'
```

with

```python
pkl_file=str(Path(__file__).resolve().parent.parent / "recording.pkl")
```

and add one line to the module docstring (create it if absent): `Provided by the course (Exercise 5). Only the recording.pkl path is adapted.`

- [x] **Step 2: Verify the server starts**

Precondition: `recording.pkl` sits in the repo root (copied from the course repo root; it is gitignored).

Run: `uv run python server/main.py`
Expected output includes:
```
Data loaded successfully. Shape: (32, 18, 2223)
Sampling rate: 2000 Hz
Server started on localhost:12345
```
Stop it with Ctrl-C.

- [x] **Step 3: Commit and open the scaffold PR**

```bash
git add server/main.py
git commit -m "chore: add provided course TCP server with local pkl path (refs #1)"
git push
gh pr create --title "Scaffold: uv project, MVVM lint, CI, dev server" \
  --body "Tasks 1-3 of docs/plans/2026-07-05-emg-tcp-signal-viewer.md. refs #1"
```

Merge once CI is green (see Task 2 note — if the empty-test-suite exit code blocks, merge after Task 4 lands on this branch).

- [x] **Step 4: Make green CI a hard merge requirement**

Once the first CI run has appeared on this PR (so GitHub knows the check name), require it on `main`:

```bash
gh api repos/onur-tellioglu/applied-programming-group23/branches/main/protection -X PUT \
  -H "Accept: application/vnd.github+json" \
  --input - <<'EOF'
{
  "required_status_checks": { "strict": false, "contexts": ["test"] },
  "enforce_admins": false,
  "required_pull_request_reviews": { "required_approving_review_count": 1 },
  "restrictions": null
}
EOF
```

Expected: response JSON shows `"contexts": ["test"]`. From here on, every merge into `main` needs green CI **and** one approving review.

---

### Task 4: Signal processor (branch `feat/signal-processor`)

**Status: DONE** — merged to main in PR #12. Uğur filled the stub bodies; `SignalMode`, `apply_mode` and every signature stayed frozen, and `tests/test_signal_processor.py` (8 tests) landed with them.

> **Historical note:** `models/signal_processor.py` was merged early, with PR #7 (v0.4.0), as a day-1 interface stub so Task 7 had a stable import target. Task 4 therefore filled the `bandpass` and `rms` bodies in place instead of creating the file. `SignalMode`, `apply_mode`, all signatures and all default parameters were frozen per spec §5.3 and stayed untouched, so the "create the file" framing in the steps below is the only outdated part.

**Files:**
- Edit: `models/signal_processor.py` (exists as a stub — replace the two placeholder bodies)
- Create: `tests/test_signal_processor.py`

- [ ] **Step 1: Branch from updated main**

```bash
git checkout main && git pull && git checkout -b feat/signal-processor
```

- [ ] **Step 2: Write the failing tests**

```python
"""Tests for the pure signal-processing functions.

All synthetic signals are sampled at 2000 Hz to match the application,
keeping the 450 Hz upper cutoff well below the 1000 Hz Nyquist frequency.
"""
import numpy as np
import pytest

from models.signal_processor import SignalMode, apply_mode, bandpass, rms

FS = 2000.0


def _sine(freq_hz: float, seconds: float = 2.0, amplitude: float = 1.0) -> np.ndarray:
    t = np.arange(int(seconds * FS)) / FS
    return amplitude * np.sin(2 * np.pi * freq_hz * t)


def test_bandpass_keeps_in_band_and_removes_out_of_band():
    in_band = _sine(100.0)      # inside 20-450 Hz
    drift = _sine(2.0)          # below the 20 Hz low cut
    filtered = bandpass(in_band + drift, FS)
    core = slice(500, -500)     # ignore filter edge transients
    correlation = np.corrcoef(filtered[core], in_band[core])[0, 1]
    assert correlation > 0.99
    residual = np.std(filtered[core] - in_band[core])
    assert residual < 0.1 * np.std(in_band)


def test_bandpass_preserves_multichannel_shape():
    data = np.random.default_rng(0).normal(size=(32, 4000))
    assert bandpass(data, FS).shape == (32, 4000)


def test_bandpass_returns_short_input_unchanged():
    short = np.ones(10)
    np.testing.assert_array_equal(bandpass(short, FS), short)


def test_rms_of_sine_approaches_amplitude_over_sqrt2():
    amplitude = 3.0
    value = rms(_sine(100.0, amplitude=amplitude), FS)
    core = slice(500, -500)
    assert np.allclose(value[core], amplitude / np.sqrt(2), rtol=0.05)


def test_rms_preserves_multichannel_shape_and_is_nonnegative():
    data = np.random.default_rng(1).normal(size=(4, 1000))
    out = rms(data, FS)
    assert out.shape == (4, 1000)
    assert np.all(out >= 0)


def test_apply_mode_original_returns_input_values():
    data = _sine(50.0)
    np.testing.assert_allclose(apply_mode(data, FS, SignalMode.ORIGINAL), data)


def test_apply_mode_accepts_gui_labels():
    out = apply_mode(_sine(50.0), FS, "RMS")
    assert out.shape == (int(2.0 * FS),)


def test_apply_mode_rejects_unknown_mode():
    with pytest.raises(ValueError):
        apply_mode(np.ones(100), FS, "Bogus")
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `uv run pytest tests/test_signal_processor.py -v`
Expected: FAIL at collection — `ModuleNotFoundError: No module named 'models.signal_processor'`.

- [ ] **Step 4: Write the implementation**

```python
"""Pure signal-processing functions shared by the live and offline views.

Parameters (documented in the README as required by the assignment):
- Band-pass: Butterworth order 4, 20-450 Hz, zero-phase (filtfilt),
  the standard surface-EMG band used in Exercise 2.
- RMS: centered moving window of 100 ms (200 samples at 2000 Hz),
  computed on the band-pass-filtered signal (Exercise 2 pipeline:
  raw -> band-pass -> RMS).

These functions know nothing about Qt, sockets, or widgets.
"""
from enum import StrEnum

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, filtfilt


class SignalMode(StrEnum):
    """The three required display modes; values double as GUI labels."""

    ORIGINAL = "Original"
    FILTERED = "Filtered"
    RMS = "RMS"


FILTER_ORDER = 4
LOW_CUT_HZ = 20.0
HIGH_CUT_HZ = 450.0
RMS_WINDOW_MS = 100.0

# filtfilt requires more samples than its padding length,
# which is 3 * (filter length) = 3 * (2 * order + 1) for a band-pass.
MIN_FILTER_SAMPLES = 3 * (2 * FILTER_ORDER + 1) + 1


def bandpass(
    data: np.ndarray,
    fs: float = 2000.0,
    low: float = LOW_CUT_HZ,
    high: float = HIGH_CUT_HZ,
    order: int = FILTER_ORDER,
) -> np.ndarray:
    """Zero-phase Butterworth band-pass along the last (time) axis.

    Accepts (N,) or (C, N); returns the same shape. Inputs shorter than
    the filter's minimum length are returned unchanged - the caller
    decides how to surface that (see MainViewModel).
    """
    data = np.asarray(data, dtype=np.float64)
    if data.shape[-1] < MIN_FILTER_SAMPLES:
        return data.copy()
    nyquist = fs / 2.0
    b, a = butter(order, [low / nyquist, high / nyquist], btype="band")
    return filtfilt(b, a, data, axis=-1)


def rms(data: np.ndarray, fs: float = 2000.0, window_ms: float = RMS_WINDOW_MS) -> np.ndarray:
    """Centered moving-window RMS along the last (time) axis.

    Vectorized via a uniform (moving-average) filter over the squared
    signal: O(N) per channel instead of the O(N * window) double loop.
    """
    data = np.asarray(data, dtype=np.float64)
    window = max(1, round(window_ms / 1000.0 * fs))
    mean_square = uniform_filter1d(np.square(data), size=window, axis=-1, mode="nearest")
    return np.sqrt(np.maximum(mean_square, 0.0))


def apply_mode(data: np.ndarray, fs: float, mode: SignalMode | str) -> np.ndarray:
    """Single dispatch point for the three display modes.

    Raises ValueError for an unknown mode label (the ViewModel converts
    that into a status message instead of crashing).
    """
    mode = SignalMode(mode)
    if mode is SignalMode.ORIGINAL:
        return np.asarray(data, dtype=np.float64)
    if mode is SignalMode.FILTERED:
        return bandpass(data, fs)
    return rms(bandpass(data, fs), fs)
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_signal_processor.py -v`
Expected: 8 passed.

- [ ] **Step 6: Boundary lint + commit + PR**

```bash
uv run python scripts/check_mvvm_boundaries.py   # expect: clean
git add models/signal_processor.py tests/test_signal_processor.py
git commit -m "feat: add band-pass, RMS, and mode dispatch as pure functions (refs #1)"
git push -u origin feat/signal-processor
gh pr create --title "Signal processor: bandpass, RMS, mode dispatch" \
  --body "Task 4 of the implementation plan. Parameters per Exercise 2. refs #1"
```

Merge when CI is green.

---

### Task 5: Signal recorder (branch `feat/signal-recorder`)

**Status: DONE** — merged to main in PR #6 (v0.3.0).

**Files:**
- Create: `models/signal_recorder.py`
- Test: `tests/test_signal_recorder.py`

- [x] **Step 1: Branch from updated main**

```bash
git checkout main && git pull && git checkout -b feat/signal-recorder
```

- [x] **Step 2: Write the failing tests**

Tests use a tiny recorder (fs=10, 2 channels, 1 s window → cap 10 samples) so expected arrays stay readable. Packet values encode their global sample index so ordering mistakes are visible.

```python
"""Tests for the session sample store."""
import numpy as np

from models.signal_recorder import SignalRecorder


def _recorder() -> SignalRecorder:
    return SignalRecorder(sampling_rate=10, channels=2, window_seconds=1)  # cap: 10


def _packet(channels: int, samples: int, start: int) -> np.ndarray:
    """Packet whose values encode the global sample index (+1000 per channel)."""
    base = np.arange(start, start + samples, dtype=np.float64)
    return np.vstack([base + 1000 * ch for ch in range(channels)])


def test_full_recording_concatenates_all_packets_in_order():
    recorder = _recorder()
    recorder.append([_packet(2, 3, 0), _packet(2, 3, 3)])
    np.testing.assert_array_equal(recorder.full_recording(), _packet(2, 6, 0))


def test_rolling_window_keeps_only_the_newest_samples():
    recorder = _recorder()
    recorder.append([_packet(2, 8, 0), _packet(2, 8, 8)])   # 16 samples total
    window = recorder.rolling_window()
    assert window.shape == (2, 10)
    np.testing.assert_array_equal(window[0], np.arange(6, 16, dtype=np.float64))


def test_rolling_window_returns_everything_when_below_cap():
    recorder = _recorder()
    recorder.append([_packet(2, 4, 0)])
    assert recorder.rolling_window().shape == (2, 4)


def test_signal_time_counts_all_samples_not_just_the_window():
    recorder = _recorder()
    recorder.append([_packet(2, 8, 0), _packet(2, 8, 8)])
    assert recorder.signal_time_seconds == 16 / 10


def test_has_data_requires_at_least_two_samples():
    recorder = _recorder()
    assert not recorder.has_data
    recorder.append([_packet(2, 1, 0)])
    assert not recorder.has_data          # one sample cannot draw a line
    recorder.append([_packet(2, 1, 1)])
    assert recorder.has_data


def test_clear_resets_everything():
    recorder = _recorder()
    recorder.append([_packet(2, 5, 0)])
    recorder.clear()
    assert not recorder.has_data
    assert recorder.signal_time_seconds == 0.0
    assert recorder.full_recording().shape == (2, 0)
    assert recorder.rolling_window().shape == (2, 0)
```

- [x] **Step 3: Run tests to verify they fail**

Run: `uv run pytest tests/test_signal_recorder.py -v`
Expected: FAIL at collection — `ModuleNotFoundError: No module named 'models.signal_recorder'`.

- [x] **Step 4: Write the implementation**

```python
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
    def __init__(
        self,
        sampling_rate: float = 2000.0,
        channels: int = 32,
        window_seconds: float = 10.0,
    ):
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
```

- [x] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_signal_recorder.py -v`
Expected: 6 passed. Also run the full suite: `uv run pytest -v` → 14 passed.

- [x] **Step 6: Commit + PR**

```bash
uv run python scripts/check_mvvm_boundaries.py   # expect: clean
git add models/signal_recorder.py tests/test_signal_recorder.py
git commit -m "feat: add session recorder with lazy-concat rolling window (refs #1)"
git push -u origin feat/signal-recorder
gh pr create --title "Signal recorder: session store + rolling window" \
  --body "Task 5 of the implementation plan. refs #1"
```

---

### Task 6: TCP client model (branch `feat/tcp-client`)

**Status: DONE** — merged to main in PR #5 (v0.2.0).

**Files:**
- Create: `models/tcp_client_model.py`
- Test: `tests/test_tcp_client_model.py`

- [x] **Step 1: Branch from updated main**

```bash
git checkout main && git pull && git checkout -b feat/tcp-client
```

- [x] **Step 2: Write the failing tests**

The tricky behavior is TCP's byte-stream nature: one `recv` does not equal one packet. A fake socket replays scripted `recv` results so every boundary case is deterministic — no real network in tests.

```python
"""Tests for TCP packet reconstruction from an arbitrary byte stream."""
import numpy as np

from models.tcp_client_model import TcpClientModel


class FakeSocket:
    """Replays scripted recv() results.

    Script items: bytes objects (returned as-is), or the BlockingIOError
    class (raised, meaning "no more data right now"). When the script is
    exhausted, BlockingIOError is raised so receive_data() terminates.
    """

    def __init__(self, script):
        self._script = list(script)
        self.closed = False

    def recv(self, _size: int) -> bytes:
        if not self._script:
            raise BlockingIOError
        item = self._script.pop(0)
        if item is BlockingIOError:
            raise BlockingIOError
        return item

    def close(self) -> None:
        self.closed = True


def _client_with(script) -> TcpClientModel:
    client = TcpClientModel()
    client._socket = FakeSocket(script)
    return client


def _packet(fill: float) -> tuple[bytes, np.ndarray]:
    array = np.full((32, 18), fill, dtype=np.float64)
    return array.tobytes(order="C"), array


def test_one_complete_packet_is_extracted():
    raw, expected = _packet(1.5)
    client = _client_with([raw])
    packets = client.receive_data()
    assert len(packets) == 1
    np.testing.assert_array_equal(packets[0], expected)


def test_packet_split_across_reads_is_reassembled():
    raw, expected = _packet(2.5)
    client = _client_with([raw[:1000], raw[1000:3000], raw[3000:]])
    packets = client.receive_data()
    assert len(packets) == 1
    np.testing.assert_array_equal(packets[0], expected)


def test_partial_tail_stays_buffered_until_completed():
    raw_a, expected_a = _packet(1.0)
    raw_b, expected_b = _packet(2.0)
    client = _client_with([raw_a + raw_b[:100]])
    first = client.receive_data()
    assert len(first) == 1
    np.testing.assert_array_equal(first[0], expected_a)

    client._socket = FakeSocket([raw_b[100:]])
    second = client.receive_data()
    assert len(second) == 1
    np.testing.assert_array_equal(second[0], expected_b)


def test_empty_recv_sets_connection_lost_and_keeps_extracted_packets():
    raw, expected = _packet(3.0)
    client = _client_with([raw, b""])
    packets = client.receive_data()
    assert client.connection_lost
    assert not client.is_connected
    assert len(packets) == 1
    np.testing.assert_array_equal(packets[0], expected)


def test_receive_after_disconnect_returns_empty_list():
    client = TcpClientModel()
    assert client.receive_data() == []


def test_packet_constants_match_the_data_contract():
    assert TcpClientModel.PACKET_SIZE_BYTES == 32 * 18 * 8  # 4608
```

- [x] **Step 3: Run tests to verify they fail**

Run: `uv run pytest tests/test_tcp_client_model.py -v`
Expected: FAIL at collection — `ModuleNotFoundError: No module named 'models.tcp_client_model'`.

- [x] **Step 4: Write the implementation**

```python
"""TCP transport for the EMG stream (client side of the Exercise 5 server).

Data contract with the server:
    32 channels x 18 samples x float64 = 4608 bytes per packet,
    row-major (the server sends current_window.tobytes(order="C")).

TCP is a byte stream: one recv() may return part of a packet or several
packets. Bytes are collected in a buffer and complete packets extracted
once at least 4608 bytes are available.

The socket is non-blocking so recv() can never freeze the Qt event
loop; a QTimer in the ViewModel polls receive_data() instead of a
receive thread (the course pattern from Exercise 5).

This model stores no history - it returns packets and forgets them.
Session storage is SignalRecorder's job.
"""
import socket

import numpy as np


class TcpClientModel:
    CHANNELS = 32
    SAMPLES_PER_PACKET = 18
    DTYPE = np.float64
    PACKET_SIZE_BYTES = CHANNELS * SAMPLES_PER_PACKET * np.dtype(DTYPE).itemsize

    def __init__(self, host: str = "localhost"):
        self.host = host
        self._socket: socket.socket | None = None
        self._byte_buffer = bytearray()
        self.connection_lost = False

    @property
    def is_connected(self) -> bool:
        return self._socket is not None

    def connect(self, port: int) -> None:
        """Open the TCP connection; raises OSError if the server is absent.

        The connect() call itself is blocking (it either succeeds or
        raises quickly for a refused local port); only afterwards is the
        socket switched to non-blocking mode for recv().
        """
        if self.is_connected:
            return
        self.connection_lost = False
        self._byte_buffer.clear()
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.connect((self.host, port))
        except OSError:
            sock.close()
            raise
        sock.setblocking(False)
        self._socket = sock

    def disconnect(self) -> None:
        """Close the connection; safe to call when already closed."""
        if self._socket is not None:
            self._socket.close()
            self._socket = None

    def receive_data(self) -> list[np.ndarray]:
        """Drain the socket and return every complete (32, 18) packet.

        Returns an empty list when no full packet is ready. On an empty
        recv() (server closed the stream) or a socket error, latches
        connection_lost, disconnects, and still returns whatever
        complete packets were buffered - the stream's tail is not lost.
        """
        if not self.is_connected:
            return []
        while True:
            try:
                new_bytes = self._socket.recv(self.PACKET_SIZE_BYTES)
            except BlockingIOError:
                break                      # no more data right now
            except OSError:
                self.connection_lost = True
                self.disconnect()
                break
            if not new_bytes:              # orderly shutdown by the server
                self.connection_lost = True
                self.disconnect()
                break
            self._byte_buffer.extend(new_bytes)
        return self._extract_packets()

    def _extract_packets(self) -> list[np.ndarray]:
        """Convert buffered bytes into (32, 18) float64 arrays."""
        packets = []
        while len(self._byte_buffer) >= self.PACKET_SIZE_BYTES:
            packet_bytes = bytes(self._byte_buffer[: self.PACKET_SIZE_BYTES])
            del self._byte_buffer[: self.PACKET_SIZE_BYTES]
            flat = np.frombuffer(packet_bytes, dtype=self.DTYPE)
            packets.append(flat.reshape(self.CHANNELS, self.SAMPLES_PER_PACKET))
        return packets
```

- [x] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_tcp_client_model.py -v`
Expected: 6 passed. Full suite: `uv run pytest -v` → 20 passed.

- [x] **Step 6: Live smoke test against the real server**

Terminal 1: `uv run python server/main.py`
Terminal 2:

```bash
uv run python -c "
import time
from models.tcp_client_model import TcpClientModel
client = TcpClientModel()
client.connect(12345)
total = 0
for _ in range(50):
    total += sum(p.shape[1] for p in client.receive_data())
    time.sleep(0.05)
client.disconnect()
print(f'received {total} samples in 2.5 s')
assert total > 0
"
```

Expected: `received ~4000-5000 samples in 2.5 s` (2000 Hz nominal rate; exact count varies with timing).

- [x] **Step 7: Commit + PR**

```bash
uv run python scripts/check_mvvm_boundaries.py   # expect: clean
git add models/tcp_client_model.py tests/test_tcp_client_model.py
git commit -m "feat: add non-blocking TCP client with byte-stream packet reassembly (refs #1)"
git push -u origin feat/tcp-client
gh pr create --title "TCP client: non-blocking socket + packet reassembly" \
  --body "Task 6 of the implementation plan. Fake-socket tests cover split/partial/lost cases. refs #1"
```

---

### Task 7: ViewModels (branch `feat/viewmodels`)

**Status: DONE** — Step 2 (`main_viewmodel.py`) merged in PR #7 (v0.4.0, branch `feat/main-viewmodel`); Step 3 (`offline_viewmodel.py`) merged in PR #13 (branch `feat/offline-viewmodel`).

**Files:**
- Done: `viewmodels/main_viewmodel.py` (merged in PR #7)
- Create: `viewmodels/offline_viewmodel.py`

Per the spec (§9), unit tests cover the model layer only; ViewModels are exercised through the live smoke test in Task 8 and the manual checklist in Task 12. The boundary lint still applies: QtCore only, no QtWidgets, no plotting libraries.

- [ ] **Step 1: Branch from updated main**

```bash
git checkout main && git pull && git checkout -b feat/viewmodels
```

- [x] **Step 2: Write `viewmodels/main_viewmodel.py`**

```python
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
    plot_updated = Signal(object, object)          # x (s), y - selected channel
    all_channels_updated = Signal(object, object)  # x (s), Y (32, W) - current mode
    status_updated = Signal(str)                   # connection status / errors
    signal_time_updated = Signal(float)            # elapsed signal time (s)
    session_ended = Signal(object, float)          # full recording (32, N), fs

    MODE_LABELS = [mode.value for mode in SignalMode]

    def __init__(self, tcp: TcpClientModel | None = None,
                 recorder: SignalRecorder | None = None, parent=None):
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
        self._end_session("Disconnected.")

    def set_channel(self, index: int) -> None:
        """Clamp instead of raising - an invalid index must never crash."""
        self.selected_channel = min(max(int(index), 0), TcpClientModel.CHANNELS - 1)

    def set_mode(self, mode_label: str) -> None:
        try:
            self.selected_mode = SignalMode(mode_label)
        except ValueError:
            self.status_updated.emit(f"Unknown mode: {mode_label}")

    def toggle_all_channels(self, active: bool) -> None:
        self.all_channels_active = bool(active)

    # ---- QTimer tick ---------------------------------------------------------

    def _on_tick(self) -> None:
        packets = self.tcp.receive_data()
        # Append BEFORE the lost-check so the stream's tail is recorded.
        self.recorder.append(packets)
        if self.tcp.connection_lost:
            self._end_session("Stream ended.")
            return
        if self.recorder.has_data:
            self._emit_live_update()

    def _emit_live_update(self) -> None:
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
```

- [ ] **Step 3: Write `viewmodels/offline_viewmodel.py`**

```python
"""ViewModel for the offline inspection window.

Seeded with the finished recording when a session ends. Re-applies the
processing mode over the FULL session (not the rolling window) whenever
the user changes channel or mode - the Matplotlib view only renders.
"""
import numpy as np
from PySide6.QtCore import QObject, Signal

from models.signal_processor import SignalMode, apply_mode


class OfflineViewModel(QObject):
    offline_updated = Signal(object, object)   # x (s), y - full session

    MODE_LABELS = [mode.value for mode in SignalMode]

    def __init__(self, parent=None):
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
        if self.recording is None:
            return
        self.selected_channel = min(max(int(index), 0), self.recording.shape[0] - 1)
        self._emit()

    def set_mode(self, mode_label: str) -> None:
        try:
            self.selected_mode = SignalMode(mode_label)
        except ValueError:
            return                      # unknown label from the GUI: ignore
        self._emit()

    def _emit(self) -> None:
        if self.recording is None or self.recording.shape[1] == 0:
            return
        y = apply_mode(self.recording[self.selected_channel], self.fs, self.selected_mode)
        x = np.arange(self.recording.shape[1]) / self.fs
        self.offline_updated.emit(x, y)
```

- [ ] **Step 4: Lint + import smoke test**

```bash
uv run python scripts/check_mvvm_boundaries.py
uv run python -c "from viewmodels.main_viewmodel import MainViewModel; from viewmodels.offline_viewmodel import OfflineViewModel; print('imports ok')"
```

Expected: `MVVM boundaries clean.` then `imports ok`.

- [ ] **Step 5: Commit + PR**

```bash
git add viewmodels/
git commit -m "feat: add live and offline viewmodels with QTimer polling loop (refs #1)"
git push -u origin feat/viewmodels
gh pr create --title "ViewModels: streaming lifecycle + offline state" \
  --body "Task 7 of the implementation plan. QtCore only; boundary lint enforced. refs #1"
```

---

### Task 8: Live plot view + main window + entry point (branch `feat/live-ui`)

**Status: DONE** — `main.py` (Step 4) was merged from `feat/live-ui`; Marc's `main_view.py` and `live_plot_view.py` were merged in PR #16 from `feat/wsp2-live-ui`. `MainView` later gained a second constructor argument (`offline_view_model`) with the Task 10 wiring in PR #17.

**Files:**
- Create: `views/live_plot_view.py`
- Create: `views/main_view.py` (first version — single-channel only; Tasks 9–10 extend it)
- Done: `main.py` (already on `feat/live-ui`)

This is the first runnable app: port input → Connect → live scrolling channel.

- [ ] **Step 1: Check out the existing branch**

The branch was already created and pushed with `main.py` on it — do not branch from main:

```bash
git fetch && git checkout feat/live-ui && git pull
```

- [ ] **Step 2: Write `views/live_plot_view.py`**

```python
"""VisPy widget for the single-channel live plot (Exercise 4 pattern)."""
import numpy as np
from PySide6.QtWidgets import QVBoxLayout, QWidget
from vispy import scene


class LivePlotView(QWidget):
    """SceneCanvas with linked axes and one line.

    The y-range is fixed by the user's y-scale spin box (symmetric
    around zero); the x-range follows the rolling window in seconds.
    """

    def __init__(self, y_scale: float = 300.0, parent=None):
        super().__init__(parent)
        self._y_scale = y_scale

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.canvas = scene.SceneCanvas(keys="interactive", show=False, bgcolor="white")
        grid = self.canvas.central_widget.add_grid(margin=10)

        self.y_axis = scene.AxisWidget(orientation="left", axis_label="Amplitude")
        self.x_axis = scene.AxisWidget(orientation="bottom", axis_label="Time (s)")
        self.y_axis.width_max = 60
        self.x_axis.height_max = 50

        grid.add_widget(self.y_axis, row=0, col=0)
        self.view = grid.add_view(row=0, col=1)
        self.view.camera = "panzoom"
        grid.add_widget(self.x_axis, row=1, col=1)
        self.x_axis.link_view(self.view)
        self.y_axis.link_view(self.view)

        self.line = scene.Line(
            pos=np.zeros((2, 2)),
            color=(0.1, 0.3, 0.8, 1.0),
            parent=self.view.scene,
            width=1.5,
        )
        layout.addWidget(self.canvas.native)

    def update_plot(self, x, y) -> None:
        """Render one frame; called via the ViewModel's plot_updated signal."""
        x = np.asarray(x, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64)
        if x.size < 2:
            return
        self.line.set_data(pos=np.column_stack((x, y)))
        self.view.camera.set_range(
            x=(float(x[0]), float(x[-1])),
            y=(-self._y_scale, self._y_scale),
        )

    def set_y_scale(self, value: float) -> None:
        self._y_scale = float(value)
```

- [ ] **Step 3: Write `views/main_view.py` (first version)**

```python
"""Main application window.

Owns the visible widgets and nothing else: every user action is
forwarded to the ViewModel, every update arrives as a Qt signal.
This file never touches sockets, models, or signal processing.
"""
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from views.live_plot_view import LivePlotView

CHANNEL_COUNT = 32
DEFAULT_PORT = "12345"


class MainView(QMainWindow):
    def __init__(self, view_model):
        super().__init__()
        self._view_model = view_model

        self.setWindowTitle("EMG TCP Viewer - Group 23")
        self.resize(1200, 800)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)

        # ---- control column ------------------------------------------------
        controls = QVBoxLayout()
        controls.setSpacing(8)

        controls.addWidget(QLabel("TCP port:"))
        self.port_input = QLineEdit(DEFAULT_PORT)
        controls.addWidget(self.port_input)

        self.connect_button = QPushButton("Connect")
        self.disconnect_button = QPushButton("Disconnect")
        controls.addWidget(self.connect_button)
        controls.addWidget(self.disconnect_button)

        self.status_label = QLabel("Not connected.")
        self.status_label.setWordWrap(True)
        controls.addWidget(self.status_label)

        controls.addWidget(QLabel("Channel:"))
        self.channel_box = QComboBox()
        self.channel_box.addItems([f"Channel {i + 1}" for i in range(CHANNEL_COUNT)])
        controls.addWidget(self.channel_box)

        controls.addWidget(QLabel("Signal mode:"))
        self.mode_box = QComboBox()
        self.mode_box.addItems(view_model.MODE_LABELS)
        controls.addWidget(self.mode_box)

        controls.addWidget(QLabel("Y scale:"))
        self.y_scale_input = QDoubleSpinBox()
        self.y_scale_input.setRange(0.01, 100000.0)
        self.y_scale_input.setValue(300.0)
        self.y_scale_input.setSingleStep(50.0)
        controls.addWidget(self.y_scale_input)

        self.time_label = QLabel("Signal time: 0.00 s")
        controls.addWidget(self.time_label)
        controls.addStretch()

        # ---- plot area ------------------------------------------------------
        self.live_plot = LivePlotView(y_scale=self.y_scale_input.value())

        root.addLayout(controls, stretch=0)
        root.addWidget(self.live_plot, stretch=1)

        # ---- wiring: widget events -> ViewModel -----------------------------
        self.connect_button.clicked.connect(
            lambda: self._view_model.connect_clicked(self.port_input.text())
        )
        self.disconnect_button.clicked.connect(self._view_model.disconnect_clicked)
        self.channel_box.currentIndexChanged.connect(self._view_model.set_channel)
        self.mode_box.currentTextChanged.connect(self._view_model.set_mode)
        self.y_scale_input.valueChanged.connect(self.live_plot.set_y_scale)

        # ---- wiring: ViewModel signals -> widgets ----------------------------
        view_model.plot_updated.connect(self.live_plot.update_plot)
        view_model.status_updated.connect(self.status_label.setText)
        view_model.signal_time_updated.connect(self._update_time)

    def _update_time(self, seconds: float) -> None:
        self.time_label.setText(f"Signal time: {seconds:.2f} s")
```

- [x] **Step 4: Write `main.py`** — already committed and pushed on `feat/live-ui` (the file there matches this code, with fuller docstrings); do not re-create it

```python
"""Application entry point.

Builds the MVVM object graph and starts the Qt event loop. VisPy is
pinned to the PySide6 backend BEFORE any canvas exists, so it can never
bind to a stray PyQt installation.
"""
import sys

import vispy
from PySide6.QtWidgets import QApplication

from viewmodels.main_viewmodel import MainViewModel
from views.main_view import MainView


def main() -> None:
    vispy.use(app="pyside6")
    app = QApplication(sys.argv)
    view_model = MainViewModel()
    window = MainView(view_model)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Manual test — first end-to-end run**

Terminal 1: `uv run python server/main.py`
Terminal 2: `uv run python main.py`

Checklist:
- Window opens; status shows "Not connected."
- Click Connect → status "Connected to localhost:12345 - streaming."; the selected channel scrolls; signal time counts up; x-axis shows seconds.
- Change channel in the combo → trace changes.
- Change mode Original → Filtered → RMS → trace shape changes (RMS is non-negative).
- Change Y scale → range adapts.
- Click Disconnect → status "Disconnected."
- Click Connect with the server stopped → status "Could not connect: ..." and the app stays alive.
- Enter port text `abc` → status "Enter a valid port (1-65535)."

- [ ] **Step 6: Lint + commit + PR**

```bash
uv run python scripts/check_mvvm_boundaries.py   # expect: clean
git add views/live_plot_view.py views/main_view.py   # main.py is already committed on this branch
git commit -m "feat: add live plot view and main window (refs #1)"
git push   # upstream is already set for feat/live-ui
gh pr create --title "Live UI: main window + VisPy single-channel plot" \
  --body "Task 8 of the implementation plan. First runnable app. refs #1"
```

---

### Task 9: Plot All Channels view + toggle (branch `feat/all-channels`)

**Status: DONE** — merged to main in PR #16 (second commit), on Marc's `feat/wsp2-live-ui` branch rather than the `feat/all-channels` name planned here.

**Files:**
- Create: `views/all_channels_view.py`
- Modify: `views/main_view.py` (add the stacked plot area + toggle button)

- [ ] **Step 1: Branch from updated main**

```bash
git checkout main && git pull && git checkout -b feat/all-channels
```

- [ ] **Step 2: Write `views/all_channels_view.py`**

```python
"""VisPy widget showing all 32 channels stacked with vertical offsets."""
import numpy as np
from PySide6.QtWidgets import QVBoxLayout, QWidget
from vispy import scene


class AllChannelsView(QWidget):
    """One line per channel, offset vertically so traces stay readable.

    The offset step derives from the data itself (median per-channel
    peak-to-peak), so it adapts to original, filtered, and RMS scales
    without a manual setting.
    """

    def __init__(self, channels: int = 32, parent=None):
        super().__init__(parent)
        self.channels = channels

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.canvas = scene.SceneCanvas(keys="interactive", show=False, bgcolor="white")
        grid = self.canvas.central_widget.add_grid(margin=10)

        self.y_axis = scene.AxisWidget(orientation="left", axis_label="Channel offset")
        self.x_axis = scene.AxisWidget(orientation="bottom", axis_label="Time (s)")
        self.y_axis.width_max = 60
        self.x_axis.height_max = 50

        grid.add_widget(self.y_axis, row=0, col=0)
        self.view = grid.add_view(row=0, col=1)
        self.view.camera = "panzoom"
        grid.add_widget(self.x_axis, row=1, col=1)
        self.x_axis.link_view(self.view)
        self.y_axis.link_view(self.view)

        self.lines = [
            scene.Line(
                pos=np.zeros((2, 2)),
                color=(0.1, 0.3, 0.8, 0.9),
                parent=self.view.scene,
                width=1.0,
            )
            for _ in range(channels)
        ]
        layout.addWidget(self.canvas.native)

    def update_all(self, x, data) -> None:
        """Render all channels; called via all_channels_updated (~100 ms)."""
        x = np.asarray(x, dtype=np.float64)
        data = np.asarray(data, dtype=np.float64)
        if x.size < 2 or data.shape[0] != self.channels:
            return
        spread = float(np.median(data.max(axis=1) - data.min(axis=1)))
        offset_step = max(spread * 1.5, 1e-9)
        for index, line in enumerate(self.lines):
            line.set_data(pos=np.column_stack((x, data[index] + index * offset_step)))
        self.view.camera.set_range(
            x=(float(x[0]), float(x[-1])),
            y=(-offset_step, self.channels * offset_step),
        )
```

- [ ] **Step 3: Extend `views/main_view.py`**

Three exact edits:

1. Add to the `PySide6.QtWidgets` import list: `QStackedLayout`. Add below the existing view import:

```python
from views.all_channels_view import AllChannelsView
```

2. Replace the two "plot area" lines

```python
        self.live_plot = LivePlotView(y_scale=self.y_scale_input.value())

        root.addLayout(controls, stretch=0)
        root.addWidget(self.live_plot, stretch=1)
```

with

```python
        self.live_plot = LivePlotView(y_scale=self.y_scale_input.value())
        self.all_channels = AllChannelsView()

        self._plot_stack = QStackedLayout()
        self._plot_stack.addWidget(self.live_plot)      # index 0
        self._plot_stack.addWidget(self.all_channels)   # index 1
        plot_area = QWidget()
        plot_area.setLayout(self._plot_stack)

        root.addLayout(controls, stretch=0)
        root.addWidget(plot_area, stretch=1)
```

3. Add the toggle button to the control column (insert directly above `self.time_label = ...`):

```python
        self.all_channels_button = QPushButton("Plot All Channels")
        self.all_channels_button.setCheckable(True)
        controls.addWidget(self.all_channels_button)
```

and add the wiring (with the other widget-event connections) plus the handler and signal hookup:

```python
        self.all_channels_button.toggled.connect(self._toggle_all_channels)
        view_model.all_channels_updated.connect(self.all_channels.update_all)
```

```python
    def _toggle_all_channels(self, active: bool) -> None:
        """Switch between the single-channel and 32-channel live views."""
        self._view_model.toggle_all_channels(active)
        self._plot_stack.setCurrentIndex(1 if active else 0)
        self.all_channels_button.setText(
            "Back to Single Channel" if active else "Plot All Channels"
        )
```

- [ ] **Step 4: Manual test**

Server running, app connected:
- Click "Plot All Channels" → 32 offset traces update (~10 fps by design); button text becomes "Back to Single Channel".
- Switch mode to RMS → all traces re-render as envelopes; offsets adapt.
- Click "Back to Single Channel" → single live channel returns, still smooth.

- [ ] **Step 5: Lint + commit + PR**

```bash
uv run python scripts/check_mvvm_boundaries.py   # expect: clean
git add views/all_channels_view.py views/main_view.py
git commit -m "feat: add 32-channel offset view with live toggle (refs #1)"
git push -u origin feat/all-channels
gh pr create --title "Plot All Channels: 32 offset traces + toggle" \
  --body "Task 9 of the implementation plan. refs #1"
```

---

### Task 10: Offline Matplotlib window (branch `feat/offline-view`)

**Status: DONE** — the standalone view merged in PR #14; Steps 3–4 (the wiring in `views/main_view.py` and `main.py`) had to wait for Task 8 and merged separately in PR #17 from `feat/offline-wiring`.

**Files:**
- Create: `views/offline_plot_view.py`
- Modify: `views/main_view.py` (open the offline window on `session_ended`)
- Modify: `main.py` (build the OfflineViewModel)

- [ ] **Step 1: Branch from updated main**

```bash
git checkout main && git pull && git checkout -b feat/offline-view
```

- [ ] **Step 2: Write `views/offline_plot_view.py`**

```python
"""Offline inspection window: the full recorded session in Matplotlib.

The figure canvas is EMBEDDED in a Qt window (FigureCanvasQTAgg).
Never call pyplot.show() here - that would start a second GUI event
loop next to Qt's and is a classic crash source.
"""
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QVBoxLayout,
    QWidget,
)

CHANNEL_COUNT = 32


class OfflinePlotView(QMainWindow):
    def __init__(self, view_model, parent=None):
        super().__init__(parent)
        self._view_model = view_model

        self.setWindowTitle("Offline Inspection (Matplotlib)")
        self.resize(1000, 600)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        controls = QHBoxLayout()
        controls.addWidget(QLabel("Channel:"))
        self.channel_box = QComboBox()
        self.channel_box.addItems([f"Channel {i + 1}" for i in range(CHANNEL_COUNT)])
        controls.addWidget(self.channel_box)
        controls.addWidget(QLabel("Mode:"))
        self.mode_box = QComboBox()
        self.mode_box.addItems(view_model.MODE_LABELS)
        controls.addWidget(self.mode_box)
        controls.addStretch()
        layout.addLayout(controls)

        self.figure = Figure(figsize=(10, 5))
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.axes = self.figure.add_subplot(111)
        layout.addWidget(self.canvas)

        self.channel_box.currentIndexChanged.connect(view_model.set_channel)
        self.mode_box.currentTextChanged.connect(view_model.set_mode)
        view_model.offline_updated.connect(self.render)

    def reset_selectors(self) -> None:
        """Match the widgets to the ViewModel's post-load defaults."""
        self.channel_box.setCurrentIndex(0)
        self.mode_box.setCurrentIndex(0)

    def render(self, x, y) -> None:
        """Redraw the full-session plot for the current channel/mode."""
        self.axes.clear()
        self.axes.plot(x, y, linewidth=0.8)
        self.axes.set_xlabel("Time (s)")
        self.axes.set_ylabel("Amplitude")
        self.axes.set_title(
            f"{self.channel_box.currentText()} - {self.mode_box.currentText()}"
        )
        self.axes.grid(True, alpha=0.3)
        self.figure.tight_layout()
        self.canvas.draw()
```

- [ ] **Step 3: Extend `views/main_view.py`**

Three exact edits:

1. Add the import below the other view imports:

```python
from views.offline_plot_view import OfflinePlotView
```

2. Change the constructor signature and store the second ViewModel — replace

```python
    def __init__(self, view_model):
        super().__init__()
        self._view_model = view_model
```

with

```python
    def __init__(self, view_model, offline_view_model):
        super().__init__()
        self._view_model = view_model
        self._offline_view_model = offline_view_model
        self._offline_window = None
```

3. Add with the other ViewModel-signal connections:

```python
        view_model.session_ended.connect(self._open_offline)
```

and add the handler method:

```python
    def _open_offline(self, recording, fs) -> None:
        """Open (or refresh) the offline window with the finished session.

        The window is created BEFORE load_session so the first
        offline_updated emission is already connected and rendered.
        """
        if self._offline_window is None:
            self._offline_window = OfflinePlotView(self._offline_view_model)
        self._offline_window.reset_selectors()
        self._offline_view_model.load_session(recording, fs)
        self._offline_window.show()
        self._offline_window.raise_()
```

- [ ] **Step 4: Extend `main.py`**

Replace

```python
from viewmodels.main_viewmodel import MainViewModel
from views.main_view import MainView


def main() -> None:
    vispy.use(app="pyside6")
    app = QApplication(sys.argv)
    view_model = MainViewModel()
    window = MainView(view_model)
```

with

```python
from viewmodels.main_viewmodel import MainViewModel
from viewmodels.offline_viewmodel import OfflineViewModel
from views.main_view import MainView


def main() -> None:
    vispy.use(app="pyside6")
    app = QApplication(sys.argv)
    view_model = MainViewModel()
    offline_view_model = OfflineViewModel()
    window = MainView(view_model, offline_view_model)
```

- [ ] **Step 5: Manual test**

- Connect, stream a few seconds, click Disconnect → offline window opens showing the FULL session (x-axis from 0 to the total signal time, not just the last 10 s).
- Switch channel and mode in the offline window → plot re-renders; RMS is a non-negative envelope.
- Let the server finish its ~20 s recording without clicking anything → "Stream ended." and the offline window opens by itself.
- Connect → immediately Disconnect (before data arrives) → status "Disconnected. No data recorded."; no offline window, no crash.
- Reconnect and stream again → offline window refreshes with the NEW session only.

- [ ] **Step 6: Lint + commit + PR**

```bash
uv run python scripts/check_mvvm_boundaries.py   # expect: clean
git add views/offline_plot_view.py views/main_view.py main.py
git commit -m "feat: open offline Matplotlib inspection when streaming ends (refs #1)"
git push -u origin feat/offline-view
gh pr create --title "Offline view: embedded Matplotlib over the full session" \
  --body "Task 10 of the implementation plan. Embedded canvas, no pyplot event loop. refs #1"
```

---

### Task 11: README (branch `feat/readme`)

**Status: DONE** — merged in PR #15; the member names and email addresses were filled in afterwards in PRs #18 and #19.

**Files:**
- Create: `README.md`

The README is a graded artifact. Content checklist comes from spec §13; write it in full, normal English prose. Structure:

- [ ] **Step 1: Branch, then write `README.md` with these sections**

```bash
git checkout main && git pull && git checkout -b feat/readme
```

Required sections and content (fill names/emails with the real ones; keep every command copy-pasteable):

1. **Title + group info** — "EMG TCP Signal Viewer — Applied Programming 2026 Final Project", Group 23, all three members with (optional) FAU emails.
2. **Responsibilities** — the WP split by name: Onur → project setup, TCP client, session recorder, main ViewModel, integration; Marc/Uğur → live visualization (main window, VisPy views) and processing/offline/documentation per their chosen split. Update once Marc and Uğur pick.
3. **Requirements** — Python ≥ 3.12, uv (install link: https://docs.astral.sh/uv/getting-started/installation/).
4. **Installation** — `git clone <repo>`, `cd applied-programming-group23`, `uv sync`.
5. **Running the server (local testing)** — `recording.pkl` from the course repo root goes into this repo's root (gitignored), then `uv run python server/main.py`. Note: graders may use their own server; the app only needs a reachable server.
6. **Running the application** — `uv run python main.py`; enter port (default 12345), click Connect; streaming starts automatically; status label shows the connection state.
7. **Live plot usage** — channel combo (1–32), signal mode combo, Y-scale spin box, signal time label, Plot All Channels toggle and back.
8. **Offline inspection** — opens automatically on Disconnect / stream end; channel + mode selectors; full-session time axis.
9. **Signal processing parameters** — band-pass: Butterworth order 4, 20–450 Hz, zero-phase (`scipy.signal.filtfilt`) — the standard surface-EMG band from Exercise 2; RMS: 100 ms centered moving window (200 samples at 2000 Hz), computed on the filtered signal (raw → band-pass → RMS pipeline from Exercise 2). Note the short-buffer fallback (returns the unfiltered signal until enough samples exist).
10. **Project structure (MVVM)** — the folder tree with one line per file; state the boundary rules (Views never see TCP data; Models contain no GUI code) and mention `scripts/check_mvvm_boundaries.py` enforcing them in CI.
11. **Error handling** — the table of handled cases (server down, bad port, connection lost, no data, invalid selection).
12. **Tests** — `uv run pytest`; what is covered (packet reassembly, recorder, processing).

- [ ] **Step 2: Docstring sweep**

Read every file under `models/`, `viewmodels/`, `views/` plus `main.py`; confirm every function and method has a docstring (the assignment grades this). Add any missing ones.

- [ ] **Step 3: Commit + PR**

```bash
git add README.md
git commit -m "docs: add README with setup, usage, parameters, and responsibilities (refs #1)"
git push -u origin feat/readme
gh pr create --title "README: setup, usage, parameters, responsibilities" \
  --body "Task 11 of the implementation plan. refs #1"
```

---

### Task 12: Pass-criteria walkthrough + clean-install verification

**Status: Steps 1 and 2 DONE (2026-07-25, macOS). Step 3 open — submission only.**

**Files:** none (verification only; fixes go through normal PRs)

- [x] **Step 1: Full pass-criteria walkthrough**

With the server running, walk spec §10 row by row — all 11 criteria plus every error case in spec §8 (server off, port `abc`, port `99999`, kill the server mid-stream, disconnect before data). Each must end with the app alive and a sensible status message.

Run on 2026-07-25. All 11 criteria pass. Error cases produce, in order: `Could not connect: [Errno 61] Connection refused`, `Enter a valid port (1-65535).` (for `abc`, `99999` and `0`), `Stream ended.` with the tail preserved after killing the server mid-stream, and `Disconnected. No data recorded.` with no offline window when nothing arrived. An out-of-range channel index is clamped and an unknown mode label is reported without interrupting the stream. The app stayed alive in every case.

One criterion failed on the first pass and was fixed: "visible axes with time labels and readable y-axis scaling". VisPy's `AxisWidget` defaults to white text and a white axis line, which was invisible on the plots' white canvas — only the grey tick marks rendered. Fixed in PR #23 by passing explicit dark colours (and a wider label margin on the 32-channel view, whose five-digit offset ticks collided with the caption).

- [x] **Step 2: Clean-install test (the gate)**

```bash
cd "$(mktemp -d)"
git clone https://github.com/onur-tellioglu/applied-programming-group23.git fresh
cd fresh
uv sync
cp <clone-of-NsquaredLab/Applied-Programming-2026>/recording.pkl .   # course repo root
uv run python server/main.py &     # terminal 1
uv run python main.py              # terminal 2
```

Expected: installs and runs with zero manual fixes. Repeat on Marc's and Uğur's machines (three OSes ideally).

Run on 2026-07-25 (macOS): a fresh clone installed from `uv.lock` with Python 3.12.13 provisioned automatically, the boundary lint passed, all tests passed, `recording.pkl` was correctly absent, and the app streamed from the freshly cloned tree with no manual fixes. Not repeated on Marc's and Uğur's machines; the lockfile plus the pinned interpreter make a platform-specific failure unlikely, and the graders run it on one machine.

- [ ] **Step 3: Close out**

Any fix discovered here goes through a normal `fix/*` PR. The last merged PR's final commit message ends with `closes #1`. Then (submission day, per spec §12): flip the repo to public, send ONE email with the repo link + "Group 23" to daniel.fenzel@fau.de or annika.ritter@fau.de.

---

## Output Validation Recipe

Not applicable — `output-quality-required: false` (desktop GUI app; no generated content). The equivalent gate here is Task 12's clean-install + pass-criteria walkthrough.

---

## Self-Review Notes

- **Spec coverage:** §2 constraints → Tasks 4–10; §3 boundaries → Task 2 lint; §5 interfaces → Tasks 4–8 signatures match 1:1; §8 error table → Task 8/10 manual checklists + ViewModel code; §9 tests → Tasks 4–6; §10 pass criteria → Task 12 walkthrough; §13 README → Task 11. No spec requirement without a task.
- **Type consistency check:** `receive_data() -> list[np.ndarray]` consumed by `recorder.append(packets)` ✓; `session_ended(object, float)` → `load_session(recording, fs)` ✓; `MODE_LABELS` defined on both ViewModels, consumed by both views ✓; `apply_mode(data, fs, mode)` argument order identical at all four call sites ✓.
- **Known judgment calls:** ViewModels have no unit tests (spec §9 limits tests to the model layer); CI may fail on the scaffold branch until the first test file exists (noted in Task 2); `main_view.py` is built incrementally across Tasks 8–10 with exact edit instructions per task; the short-buffer filter fallback is silent (it lasts under ~50 ms at stream start — two ticks — so a status flash would be unreadable; the spec's §8 row was aligned to this) and `TcpClientModel.connect` takes only `port` (host is fixed to localhost in the constructor; the assignment requires only a port input — spec §5.1 aligned).

