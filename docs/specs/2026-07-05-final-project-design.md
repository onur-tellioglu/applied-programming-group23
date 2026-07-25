# Final Project Design — EMG TCP Signal Viewer (Group 23)

**Date:** 2026-07-05
**Course:** Applied Programming 2026 (FAU / n-squared LAB)
**Team:** Onur Tellioğlu (WP1), Marc (WP2 or WP3), Uğur (WP2 or WP3)
**Deadline:** 31.07.2026, 24:00 — one email per group with the repository link and group number **23** to daniel.fenzel@fau.de or annika.ritter@fau.de
**Assessment:** pass/fail, graded on a clean installation against the pass-criteria checklist.

## 1. Goal

A PySide6 desktop application that connects to the TCP server from Exercise 5, streams 32-channel EMG data in real time, and visualizes it two ways:

- **Live** with VisPy — one selectable channel in a rolling time window, plus a *Plot All Channels* view showing all 32 channels with vertical offsets.
- **Offline** with Matplotlib — the full recorded session, inspectable per channel after streaming stops.

In both views the user can switch between three signal modes: original, RMS, and filtered. The whole application follows an MVVM structure, handles errors without crashing, and installs and runs from the declared dependency file on a machine that has never seen the project.

The design goal is not cleverness — it is to satisfy **every** pass criterion with clear, separated responsibilities, because the project is graded pass/fail on that checklist and any critical error that stops the app makes the remaining criteria uncheckable.

## 2. Fixed constraints

Distilled from the assignment README (`final_project/README_FinalProject_2026_short.md`) and the info speech (2026-07-04). These are non-negotiable; the design serves them.

**Data contract (from Exercise 5).** Each packet is 32 channels × 18 samples of `float64` = 4608 bytes, row-major (`tobytes(order="C")`). Sampling rate is 2000 Hz. Reception is handled exactly as in the exercise: a **non-blocking socket** drained inside a loop that ends on `BlockingIOError`, a `bytearray` byte buffer, and packet extraction once ≥ 4608 bytes are buffered. **No receive thread** — a `QTimer` polls. Annika: "Handle it exactly like in the exercise."

**Server.** The graders run their own server against their own data; our client connects to it over TCP (`localhost`, user-supplied port). We keep a copy of the provided `TCP_Server/main.py` for local development, with only the `recording.pkl` path adapted. `recording.pkl` lives in the course-repo root, is **data** (not our code), and is **gitignored**; the README explains how to obtain it and point the server at it.

**GUI must provide.** A port input field, a Connect button, a Disconnect/Stop button, and a visible connection status. Streaming starts **automatically** on a successful connect (no separate "start" action).

**Live plot (VisPy).** One channel at a time, any of the 32 selectable at runtime; a rolling time window; visible x- and y-axes with labels; **x-axis in seconds** (samples converted to time); y-scaling adjustable to the data range. A **Plot All Channels** button shows all 32 channels at once with a small vertical offset between them, and there is a way back to the single-channel view.

**Signal modes.** Original, RMS, and filtered — switchable in **both** the live view and the offline view.

**Offline plot (Matplotlib).** Appears as soon as streaming stops or the connection drops. Supports channel selection and mode switching over the **full** recorded session (not just the last rolling window).

**MVVM.** Views hold GUI and plotting widgets; ViewModels hold state and connect GUI actions to data logic; Models/services handle TCP, buffering, and processing. **The View never receives TCP data directly. The Model contains no GUI code.** The exercise folder layout (`models/`, `viewmodels/`, `views/`) is followed; deviations are allowed only if responsibilities stay clear.

**Error handling.** The app never crashes. A status message suffices for: server not running, wrong port, connection lost, no data for the offline plot, invalid channel/processing selection.

**Documentation.** A README with group number, member names, per-person responsibilities, and instructions to install / run / connect / use the live plot / open the offline plot / switch channels and modes, plus the RMS and filter parameters used and why. Docstrings and comments on every function and method — especially TCP receiving, buffering, signal processing, and ViewModel communication.

**Dependencies.** The strongest requirement: the app must run from a clean install using only the declared dependencies. We use **uv** (`pyproject.toml` + `uv.lock`), Python ≥ 3.12 (course targets 3.13). Runtime deps: numpy, scipy, PySide6, vispy, matplotlib.

**Scope.** Minimum requirements only — "you don't need to do more, but this needs to be present." No features beyond the checklist.

## 3. MVVM boundary rules

The graders explicitly check this, and Annika stressed it repeatedly. We make the boundaries enforceable, not aspirational:

- **Models** (`models/`) import only `socket`, `numpy`, `scipy`. They import **nothing** from `PySide6` and nothing from `views/`. A model never knows a GUI exists.
- **ViewModels** (`viewmodels/`) import `PySide6.QtCore` only (`QObject`, `QTimer`, `Signal`) and the models. They **never** import `PySide6.QtWidgets` and never import from `views/`. The ViewModel is the *only* layer that touches both a model and Qt.
- **Views** (`views/`) import `PySide6` widgets, VisPy, and Matplotlib. They receive ready-to-render arrays through Qt signals and hand user actions back through ViewModel method calls. A view **never** imports `socket`, **never** calls `signal_processor`, and **never** reads a model or the recorder directly.
- Communication is one-directional per layer: View → (method call) → ViewModel → (method call) → Model, and Model/ViewModel → (Qt signal) → View. No back-references.

A one-line import-lint check in CI enforces the first three rules (grep for forbidden imports per directory), so a boundary violation fails the build instead of slipping into the submission.

## 4. Architecture

```text
applied-programming-group23/
├── main.py                      # entry point: build model → viewmodels → views, start Qt loop
├── pyproject.toml               # uv project, Python >=3.12, runtime + dev dependencies
├── uv.lock                      # locked versions for reproducible clean installs
├── README.md                    # setup, usage, group info, responsibilities, parameters
├── .gitignore                   # venv, caches, *.pkl (data), OS/editor files
├── .github/workflows/ci.yml     # uv sync + pytest + import-boundary lint on every PR
├── docs/
│   ├── specs/                   # this design spec (committed by team decision)
│   └── plans/                   # the task-by-task implementation plan
├── server/
│   └── main.py                  # provided TCP server (Exercise 5), local dev only, pkl path adapted
├── models/
│   ├── __init__.py
│   ├── tcp_client_model.py      # transport only: socket, byte buffer, packet extraction
│   ├── signal_recorder.py       # full-session store + rolling live window (no per-tick O(N^2) concat)
│   └── signal_processor.py      # pure functions + SignalMode enum: bandpass, RMS, mode dispatch
├── viewmodels/
│   ├── __init__.py
│   ├── main_viewmodel.py        # QTimer polling, live state, Qt signals to the live views
│   └── offline_viewmodel.py     # holds the finished recording; serves processed offline arrays
├── views/
│   ├── __init__.py
│   ├── main_view.py             # main window: controls, status, selectors, live plot area
│   ├── live_plot_view.py        # VisPy single-channel widget
│   ├── all_channels_view.py     # VisPy 32-channel offset widget
│   └── offline_plot_view.py     # Matplotlib window (embedded canvas) shown after disconnect
└── tests/
    ├── test_tcp_client_model.py
    ├── test_signal_recorder.py
    └── test_signal_processor.py
```

Two deliberate, sanctioned deviations from the bare exercise structure, both to keep responsibilities clean:

1. **Transport is split from storage.** Exercise 5 kept the rolling buffer inside the TCP model. We separate `tcp_client_model` (bytes ↔ packets) from `signal_recorder` (packets ↔ session/window arrays). Each is independently testable, and the recorder can serve both the live window and the full offline recording from one source of truth.
2. **A dedicated `offline_viewmodel`.** So the offline Matplotlib view can switch channel/mode without the View itself calling `signal_processor` — keeping the View free of processing logic, symmetric with the live side.

## 5. Components and interfaces

These signatures are frozen on day 1 as importable stubs (empty bodies, correct types) and merged first, so all three work packages develop against stable contracts in parallel.

### 5.1 `models/tcp_client_model.py` — `TcpClientModel`

Transport only; a thin, tested version of the Exercise 5 solution.

- Class constants: `CHANNELS = 32`, `SAMPLES_PER_PACKET = 18`, `DTYPE = np.float64`, `PACKET_SIZE_BYTES = 4608`.
- `connect(port: int) -> None` — create a TCP socket, connect, set non-blocking. Lets `OSError` propagate (the ViewModel catches it). The host is fixed to `"localhost"` in the constructor — the assignment requires only a port input, and the course server always runs locally.
- `disconnect() -> None` — close the socket and reset state; idempotent (safe to call when already disconnected).
- `receive_data() -> list[np.ndarray]` — drain the socket into the byte buffer until `BlockingIOError`, then extract every complete packet and return them as a list of `(32, 18)` `float64` arrays (empty list if none ready). If `recv` returns empty bytes, the server closed the stream: set `connection_lost = True`, disconnect, and return whatever was extracted.
- Properties: `is_connected: bool`, `connection_lost: bool` (latched flag the ViewModel polls to distinguish a natural stream-end/drop from a user disconnect).

`receive_data` does **not** store history — it returns packets and forgets them. Storage is the recorder's job.

### 5.2 `models/signal_recorder.py` — `SignalRecorder`

Owns all samples for one session and the derived live window. Constructed with `sampling_rate=2000`, `channels=32`, `window_seconds=10`.

- `append(packets: list[np.ndarray]) -> None` — store new packets. **Implementation note:** packets are appended to a Python `list`; they are *not* `np.concatenate`d on every call. Per-tick concatenation onto a growing array is O(N²) over a session and is the kind of avoidable slowdown that hurts a live view. Concatenation happens lazily, only when a window/recording is requested.
- `rolling_window() -> np.ndarray` — the newest `window_seconds * sampling_rate` (= 20 000) samples, shape `(32, ≤20000)`, for the live plot. Built by walking the packet list from the end until enough samples are collected, so its cost is bounded by the window size, not the session length.
- `full_recording() -> np.ndarray` — the entire session concatenated once, shape `(32, N)`, for the offline plot.
- `signal_time_seconds: float` — `total_samples / sampling_rate` (derived from data, not a wall clock, so it matches the exercise and is deterministic).
- `has_data: bool`; `clear() -> None` — reset at the start of each new connection.

### 5.3 `models/signal_processor.py` — pure functions + `SignalMode`

No classes with state, no Qt, no I/O. Both the live and offline sides call these same functions, so the two views can never drift to different parameters — the pass criterion "original, RMS, and filtered modes" is satisfied identically in both places by construction.

- `class SignalMode(StrEnum): ORIGINAL = "Original"; FILTERED = "Filtered"; RMS = "RMS"` — the enum values double as the human-readable labels shown in the mode selector.
- `bandpass(data, fs=2000, low=20.0, high=450.0, order=4) -> np.ndarray` — Butterworth band-pass via `scipy.signal.butter` + `filtfilt` (zero-phase), applied per channel. Accepts `(C, N)` or `(N,)`; returns the same shape. If `N` is below `filtfilt`'s minimum length (`padlen ≈ 3·max(len(a),len(b))`, ~27 for order 4), it returns the input unchanged (the caller decides how to surface that).
- `rms(data, fs=2000, window_ms=100.0) -> np.ndarray` — moving-window RMS with a centered window of `round(window_ms/1000 * fs)` samples (= 200). Vectorized as `sqrt(uniform_filter1d(data**2, size=window, mode="nearest"))` — numerically stable and O(N) per channel, unlike the reference's O(N·window) double loop. Same shape in and out.
- `apply_mode(data, fs, mode: SignalMode) -> np.ndarray` — the single dispatch point used by every view:
  - `ORIGINAL` → `data`
  - `FILTERED` → `bandpass(data, fs)`
  - `RMS` → `rms(bandpass(data, fs), fs)`

  RMS is computed on the **filtered** signal, matching the Exercise 2 pipeline (raw → band-pass → RMS). This ordering is documented in the README as a design decision.

### 5.4 `viewmodels/main_viewmodel.py` — `MainViewModel(QObject)`

Drives the live side. Holds: `port` text, connection status, `selected_channel` (0–31), `selected_mode: SignalMode`, `all_channels_active: bool`, and a tick counter.

Qt signals (View connects to these):
- `plot_updated(object, object)` — `x` (seconds) and `y` for the selected channel under the selected mode.
- `all_channels_updated(object, object)` — `x` and `Y` `(32, W)` processed with the current mode (offsets are added in the view, not here).
- `status_updated(str)` — human-readable connection status and error text.
- `signal_time_updated(float)` — running signal time in seconds.
- `session_ended(object, float)` — the full recording `(32, N)` and `fs`; emitted on any stream end so the offline view can open.

Methods the View calls: `connect_clicked(port_text: str)`, `disconnect_clicked()`, `set_channel(index: int)`, `set_mode(mode: str)`, `toggle_all_channels(active: bool)`.

Internals — the `QTimer` tick (`interval = 10 ms`):
1. `packets = tcp.receive_data()`.
2. `recorder.append(packets)` — **before** checking `connection_lost`, so the packets extracted on the very last read (the stream's tail) are recorded rather than dropped.
3. If `tcp.connection_lost` → run the disconnect path (below) and return.
4. If `recorder.has_data`: take `rolling_window()`, build the seconds axis, and emit `plot_updated` for the selected channel/mode; emit `signal_time_updated`.
5. Every 10th tick, if `all_channels_active`, process the full 32-channel window and emit `all_channels_updated` (see §7 for why this is throttled).

Disconnect path (user-initiated or stream-end): stop the timer, `tcp.disconnect()`, and if `recorder.has_data` emit `session_ended(full_recording, fs)`; then set status. A fresh `connect_clicked` calls `recorder.clear()` before connecting.

### 5.5 `viewmodels/offline_viewmodel.py` — `OfflineViewModel(QObject)`

Created (or reset) when a session ends, seeded with the full recording `(32, N)` and `fs`. Keeps the offline Matplotlib view free of processing.

- State: `recording`, `fs`, `selected_channel`, `selected_mode`.
- `offline_updated(object, object)` signal — `x` (seconds) and `y` for the current channel/mode over the full recording.
- Methods: `set_channel(index)`, `set_mode(mode)` — each re-applies `signal_processor.apply_mode` to the chosen channel and emits `offline_updated`.

### 5.6 Views

- **`main_view.py`** (`QMainWindow`) — port `QLineEdit` (prefilled `12345`, the server default, but user-editable as required), Connect and Disconnect/Stop `QPushButton`s, a status `QLabel`, a channel `QComboBox` (labeled 1–32, emitting 0-based indices), a mode `QComboBox` (populated from `SignalMode`), a y-scale `QDoubleSpinBox`, a signal-time `QLabel`, a *Plot All Channels* toggle `QPushButton`, and the live plot area (single-channel widget, swapped with the all-channels widget on toggle). Wires ViewModel signals to widgets and widget events to ViewModel methods. No data logic.
- **`live_plot_view.py`** — VisPy `SceneCanvas` with linked left/bottom `AxisWidget`s and one `Line` (Exercise 4 pattern). `update_plot(x, y)` sets the line; `set_y_scale(value)` fixes the y-range; the x-range follows the rolling window in seconds.
- **`all_channels_view.py`** — VisPy view with 32 `Line` visuals. Vertical offset per channel is derived from the data spread (e.g. a fixed multiple of the median per-channel peak-to-peak) so traces are readable without overlap; the y-axis is labeled by channel index. `update_all(x, Y)` updates all lines.
- **`offline_plot_view.py`** — a `QDialog`/`QMainWindow` embedding a Matplotlib `FigureCanvasQTAgg` (backend `QtAgg`) with its own channel and mode `QComboBox`es. It renders `offline_updated(x, y)` and forwards selector changes to the `OfflineViewModel`. **It embeds the canvas rather than calling `pyplot.show()`**, so there is no second GUI event loop to collide with Qt (a classic crash source — directly relevant to the "must not crash" criterion).

## 6. Data flow

**Live (per 10 ms tick):**

```text
QTimer → MainViewModel.on_tick()
  → TcpClientModel.receive_data()        # 0+ packets of (32,18), or connection_lost
  → SignalRecorder.append(packets)       # stored as a list, no concat yet
  → rolling_window() → (32, W)           # newest ≤20000 samples
  → single channel: apply_mode(row, fs, mode) → y ; x = arange(W)/fs (+ time offset)
  → emit plot_updated(x, y), signal_time_updated(t)
  → every 10th tick & all-channels active: apply_mode((32,W)) → emit all_channels_updated
Views render. Nothing below the ViewModel ever imports Qt; the View never reads a socket.
```

The seconds axis uses **absolute signal time**: the window's right edge sits at `signal_time_seconds`, its left edge `W/fs` earlier, so the axis scrolls and shows the true elapsed time of the recording (satisfying "in seconds, not samples" and "display the range").

**Offline (on stream end):**

```text
MainViewModel disconnect path → session_ended(full_recording (32,N), fs)
  → OfflineViewModel seeded with the recording
  → offline_plot_view opens, requests channel 0 / Original
  → OfflineViewModel.apply_mode over the full recording → offline_updated(x, y)
  → user changes channel/mode → re-render (full session, not the rolling window)
```

"Stream end" is one path with three triggers, all handled identically: the user clicks Disconnect, the connection drops, or the server finishes sending its recording (the common case — `recv` returns empty). All three stop the timer and open the offline view if any data was captured.

## 7. Performance guardrails

- **Single-channel live** re-runs `filtfilt`/RMS on one channel of ≤ 20 000 samples each frame — cheap, comfortably within a 10 ms budget.
- **All-channels live** would run the filter on all 32 channels each frame. That is 32× the work and needless at 100 fps, so the all-channels view is refreshed **every 10th tick (~100 ms)** — smooth to the eye, one-tenth the CPU.
- **Recorder growth** is O(1) amortized per packet (list append), and `full_recording()` concatenates once on demand. This avoids the O(N²) per-tick concatenation the naive Exercise-5 buffer would incur over a long session.
- **Zero-phase filtering on a live window** re-filters the whole visible window every frame; edge transients appear at the newest edge. This is acceptable for a teaching viewer and identical to the offline path; it is noted in the README rather than worked around.

## 8. Error handling

Every failure surfaces as a status message and the application keeps running. This directly serves the pass criterion that a crash makes later criteria uncheckable.

| Case | Trigger | Behavior |
|---|---|---|
| Server not running / wrong host | `connect()` raises `OSError` | Catch → status "Could not connect: {error}"; no timer starts |
| Invalid port | Non-numeric or out of 1–65535 | Validate before connecting → status "Enter a valid port (1–65535)"; no connect attempt |
| Connection lost mid-stream | `recv` returns empty / socket error | Model latches `connection_lost` → ViewModel stops timer, opens offline view if data exists → status "Connection lost" |
| Server finished sending | `recv` returns empty at end of recording | Same path as above → status "Stream ended" → offline view opens |
| No data for offline plot | Disconnect before any packet | `has_data` is False → status "No data recorded"; offline window does not open |
| Invalid channel / mode | Out-of-range index or unknown mode | Channel clamped to 0–31; mode validated against `SignalMode` → ignored with a status note |
| Filter on too-short buffer | Window shorter than `filtfilt` `padlen` (28 samples) | `bandpass` returns input unchanged; filtered/RMS briefly show the original. Silent by design: the condition lasts under ~50 ms at stream start (two ticks), too short for a status message to be readable. Documented in the README. |

All socket and processing calls that can fail are wrapped at the ViewModel boundary; models raise, the ViewModel translates to `status_updated`. No bare `except:` — specific exceptions only (`OSError`, `ValueError`).

## 9. Testing and CI

Tests cover the **model layer only**, which imports no Qt and needs no display — so CI is a plain headless `pytest`, no OpenGL/X server required (VisPy and Matplotlib are never imported by tests).

- `test_signal_processor.py` — a synthetic 2 kHz-sampled signal (matching the app's fs, keeping the 450 Hz cutoff well under the 1000 Hz Nyquist) made of a low- and a high-frequency sinusoid: `bandpass` attenuates the out-of-band component; `rms` of a known-amplitude sinusoid is within tolerance of `A/√2`; output shape equals input shape for both `(N,)` and `(C, N)`; the too-short-input path returns the input unchanged.
- `test_signal_recorder.py` — `append` then `full_recording` returns exactly the concatenated samples; `rolling_window` caps at 20 000 and keeps the newest; `signal_time_seconds` equals `total_samples / fs`; `clear` empties everything.
- `test_tcp_client_model.py` — the extraction logic fed synthetic bytes **split across arbitrary chunk boundaries** (e.g. 1000 + 2000 + 1608) yields the correct `(32, 18)` packets, and a trailing partial packet stays buffered until completed. This is the one genuinely tricky TCP behavior, so it gets the most tests.

CI (`.github/workflows/ci.yml`) on every pull request: `uv sync`, then the import-boundary lint (§3), then `pytest`. A green run **and** one approving review are required to merge into `main`. This makes the "runs on a clean install" requirement a per-PR check rather than a deadline-day surprise.

Manual verification before submission (the graders grade manually): run the provided server + the app through the pass-criteria checklist (§10), and have **each** teammate do a fresh `uv sync` + launch on their own machine — the assignment's "test on a clean environment" tip, done three times on three machines.

## 10. Pass-criteria → design → owner → verification

The project is graded against this checklist, so the design is mapped to it explicitly. Every row has a home and a way to confirm it. This table is the backbone of the implementation plan.

| # | Pass criterion | Satisfied by | Owner | Verified by |
|---|---|---|---|---|
| 1 | Working TCP connection & correct data handling | `tcp_client_model` (non-blocking socket, byte buffer, 4608-byte packet extraction) | WP1 | `test_tcp_client_model` + live run against server |
| 2 | Real-time VisPy visualization | `live_plot_view` + 10 ms `QTimer` in `main_viewmodel` | WP2 | Manual: connect, watch the channel scroll |
| 3 | Channel selection (any of 32) | channel `QComboBox` → `set_channel` → `rolling_window` row | WP2 | Manual: switch channels, plot follows |
| 4 | Original / RMS / filtered modes | `signal_processor.apply_mode` used by both viewmodels | WP3 (functions), WP2/WP1 (wiring) | `test_signal_processor` + manual mode switch in both views |
| 5 | Plot All Channels (32 with offsets) | `all_channels_view` + `all_channels_updated`, return to single view | WP2 | Manual: toggle, see 32 offset traces, toggle back |
| 6 | Offline Matplotlib inspection | `offline_viewmodel` + `offline_plot_view` (embedded canvas) on stream end | WP3 | Manual: disconnect, inspect full session per channel/mode |
| 7 | MVVM structure | Layer split + boundary rules (§3) + import-lint | WP1 | CI import-lint + review |
| 8 | Usable, understandable GUI | `main_view` layout, labels, status | WP2 | Manual walkthrough |
| 9 | Basic error handling | ViewModel try/except → `status_updated` (§8) | WP1 | Manual: connect with server off, bad port, mid-stream kill |
| 10 | README + code documentation | README (§13) + docstrings on every function/method | WP3 (README), all (docstrings) | Review checklist |
| 11 | Complete repo with all required files | Repo layout (§4), `pyproject.toml` + `uv.lock` | WP1 | Fresh `uv sync` + launch on 3 machines |
| — | Runs on clean install (gate for all above) | uv lockfile, no undeclared imports, no `pyplot.show()` loop clash | all | The three-machine fresh-install test |

## 11. Work packages

Equal in size; the integration-critical, blocker-prone pieces sit with WP1 (Onur) by request, so no one else can be the bottleneck. Each package has a definition of done (DoD).

**WP1 — Onur — skeleton, transport, integration**
- Repo setup: private repo, protected `main`, uv project + `uv.lock`, folder skeleton, `.gitignore`, CI (import-lint + pytest), PR template.
- Day-1 merge of all interface stubs from §5 so WP2/WP3 start immediately.
- `tcp_client_model`, `signal_recorder`, `main_viewmodel` (timer, state, error translation, `session_ended`).
- `main.py` wiring; integration of all pieces; the bulk of reviews; the submission email.
- **DoD:** clean checkout runs `uv sync && uv run python main.py`; connects to the server and streams; models are green in CI; import-lint passes.

**WP2 — Marc or Uğur — live visualization**
- `main_view`: port input, Connect/Disconnect, status, channel + mode selectors, y-scale, signal-time label, all-channels toggle.
- `live_plot_view` (VisPy single channel, seconds axis, y-scale) and `all_channels_view` (32 offset traces + return).
- **DoD:** with WP1's viewmodel, a live channel scrolls in seconds; channel and mode switch live; all-channels toggles both ways; VisPy uses the PySide6 backend explicitly.

**WP3 — the other of Marc/Uğur — processing, offline, documentation**
- `signal_processor` (bandpass, RMS, `apply_mode`, `SignalMode`) + `test_signal_processor`.
- `offline_viewmodel` + `offline_plot_view` (embedded Matplotlib, channel/mode selectors, opens on stream end).
- README (§13), docstring/comment sweep across the codebase, and the clean-install + error-scenario manual test runs.
- **DoD:** processor tests green; after disconnect the offline view inspects the full session per channel/mode without a crash; README lets a stranger install, run, and connect.

Marc and Uğur choose WP2/WP3 between themselves; the README records the split by name, as the assignment requires.

## 12. Git workflow

- `main` is protected — no direct pushes; merges require one approving review **and** green CI.
- One task per `feat/<short-kebab>` branch → pull request → review → squash/merge.
- Reviews cross over: WP2 ↔ WP3 review each other; either reviews WP1, so no PR is self-approved.
- Atomic commits with meaningful **English** messages in `type: what and why` form (`feat: add rolling window to recorder`, `fix: keep partial packet buffered`). Commit early and often — the graders inspect history and Annika said so explicitly.
- Visibility: **private** during development (so other groups can't copy it — the graders cross-check for duplicates), flipped to **public** on submission day so the emailed link is accessible at and after the deadline. No instructor directive exists on visibility; this is our default choice.

## 13. README requirements (WP3 checklist)

The README is a graded artifact, not an afterthought. It must contain, at minimum:

- Group number **23** and all three members' names (optionally emails).
- Per-person responsibilities (the WP split by name).
- Install: `uv sync` (and how to install uv); Python version.
- Run the app: `uv run python main.py`.
- Run the server locally for testing: where to get `recording.pkl`, where to put it, `uv run python server/main.py`.
- How to connect (enter port, click Connect; streaming starts automatically).
- How to use the live plot: select a channel, change the y-scale, switch modes, Plot All Channels and back.
- How to open and use the offline plot (disconnect → it appears; select channel/mode).
- **RMS and filter parameters with rationale:** band-pass 20–450 Hz, Butterworth order 4, zero-phase `filtfilt`; RMS centered moving window 100 ms; RMS computed on the filtered signal (raw → band-pass → RMS, per Exercise 2). Note where these values come from.
- Project structure and how it maps to MVVM.

## 14. Timeline

Today is 2026-07-05; deadline 2026-07-31 24:00. Groups were finalized on Fri 2026-07-04; the detailed assignment README publishes Mon 2026-07-07 — validating this spec against it is the first task of week 1.

| Window | Target |
|---|---|
| Jul 07–13 | Spec re-validated against the full README (Jul 7); skeleton + stubs merged; TCP client streams from the provided server; WP2 static UI; WP3 processor + tests |
| Jul 14–20 | Single-channel live end to end; all-channels view; first offline plot |
| Jul 21–27 | All three modes in both views; error scenarios; README; polish |
| Jul 28–30 | **Jul 28 = feature freeze.** Three-machine clean-install test, fixes; Jul 30 repo made public + submission email sent |

Jul 31 is a buffer; nothing is left for the last day. Friday Q&A sessions (Jul 10 / 17 / 24) are for blockers — bring code.

## 15. Risks and mitigations

- **Spec based on the short README** — the detailed assignment README publishes Mon 2026-07-07 and may add or change requirements. *Mitigation:* first task of week 1 is a line-by-line diff of this spec against the full README; any delta becomes an issue before feature work continues.
- **`recording.pkl` availability** — the server needs it and it isn't committed to *our* repo. It ships in the course repository root (~5.9 MB; `biosignal` is (38, 18, 2223) float32 — the server takes the first 32 channels and casts to float64; ~20 s of signal at 2000 Hz), so every member already has it from cloning the course repo. *Mitigation:* README points to it; the client itself needs no pkl (only a running server), so UI work is never blocked on it. Note the ~20 s recording means the server ends the stream naturally — exactly the "stream ended → offline view opens" path (§6).
- **VisPy grabs the wrong Qt binding** — if PyQt is also present, VisPy may bind to it and clash with PySide6. *Mitigation:* set the VisPy backend to PySide6 explicitly at startup; lock deps with uv so no stray Qt binding is installed.
- **Two GUI event loops** — a Matplotlib `pyplot.show()` alongside Qt can crash. *Mitigation:* embed the figure via `FigureCanvasQTAgg`, never `pyplot.show()` (§5.6).
- **All-channels live lag** — 32-channel filtering per frame. *Mitigation:* throttle to ~100 ms (§7).
- **Merge friction from parallel work** — three people, one app. *Mitigation:* day-1 frozen interface stubs (§5) so packages touch mostly disjoint files; protected main + small PRs.

## 16. Out of scope (YAGNI)

- No authentication, on-disk persistence, or config files beyond the dependency file.
- No receive thread — the QTimer + non-blocking socket is what the course teaches and the graders expect.
- No packaging/installer; delivery is `uv run python main.py` from a clean checkout.
- No features beyond the minimum requirements; nothing added "to be safe."
