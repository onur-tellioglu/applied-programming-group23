# Final Project Design — EMG TCP Signal Viewer (Group 23)

**Date:** 2026-07-05
**Course:** Applied Programming 2026 (FAU / n-squared LAB)
**Team:** Onur Tellioğlu (WP1), Marc (WP2 or WP3), Uğur (WP2 or WP3)
**Deadline:** 31.07.2026, 24:00 — one email per group with the repository link and group number to daniel.fenzel@fau.de or annika.ritter@fau.de

## 1. Goal

A PySide6 desktop application that connects to the TCP server provided in Exercise 5, streams 32-channel EMG data, visualizes it live with VisPy (single channel or all 32 channels), and opens an offline Matplotlib inspection view once streaming stops. The project is assessed pass/fail against the assignment's pass criteria and is graded on a clean installation.

## 2. Fixed constraints

From the assignment README and the info speech (2026-07-04):

- **Data contract:** 32 channels × 18 samples × float64 = 4608 bytes per packet; sampling rate 2000 Hz (from `recording.pkl`). Handle reception exactly like Exercise 5: non-blocking socket, byte buffer, packet extraction — no receive thread; a `QTimer` drives polling.
- **Server:** the graders run their own server against their own data; our client connects to it. We also keep a copy of the provided `TCP_Server/main.py` for local development, with only the `recording.pkl` path adapted. `recording.pkl` is available in the course repository root and is **not** committed to our repo (it is data, gitignored); the README documents where to obtain it and how to point the server at it.
- **MVVM:** Views never touch TCP data; Models contain no GUI code; responsibilities stay separated. Folder layout follows the exercise structure (`models/`, `viewmodels/`, `views/`).
- **GUI must provide:** port input, connect button, disconnect/stop button, visible connection status; streaming starts automatically after connect.
- **Live plot (VisPy):** one selectable channel (any of the 32), rolling time window, x-axis in seconds, readable/adjustable y-scaling, visible axes and labels; a **Plot All Channels** button showing all 32 channels with vertical offsets, with a way back to single-channel view.
- **Signal modes:** original, RMS, and filtered — switchable in both the live view and the offline view.
- **Offline view (Matplotlib):** appears when streaming stops or the connection drops; supports channel selection and mode switching over the full recorded session.
- **Error handling:** the application never crashes; a status message is sufficient (server down, wrong port, connection lost, no data for offline plot, invalid channel/mode selection).
- **Documentation:** README with group number, member names, per-person responsibilities, setup/run/usage instructions, and RMS/filter parameters with rationale; docstrings and comments on every function/method.
- **Dependencies:** the strongest requirement — the app must run from a clean install using only the declared dependencies. We use uv (`pyproject.toml` + `uv.lock`), Python 3.13, dependencies: numpy, scipy, pyside6, vispy, matplotlib.
- **Scope:** minimum requirements only. "You don't need to do more, but this needs to be present." No extra features.

## 3. Architecture

```text
applied-programming-group23/
├── main.py                      # entry point: builds model → viewmodel → views, starts Qt
├── pyproject.toml               # uv project, Python 3.13, runtime + dev dependencies
├── uv.lock                      # locked dependency versions for reproducible installs
├── README.md                    # setup, usage, group info, responsibilities, parameters
├── server/
│   └── main.py                  # provided TCP server (Exercise 5), path adapted
├── models/
│   ├── tcp_client_model.py      # transport only: socket, byte buffer, packet extraction
│   ├── signal_recorder.py       # full-session store + rolling live window
│   └── signal_processor.py      # pure numpy/scipy functions: bandpass filter, RMS
├── viewmodels/
│   └── main_viewmodel.py        # QTimer polling, app state, Qt signals to the views
├── views/
│   ├── main_view.py             # main window: controls, status, selectors, live plot area
│   ├── live_plot_view.py        # VisPy single-channel widget
│   ├── all_channels_view.py     # VisPy 32-channel offset view
│   └── offline_plot_view.py     # Matplotlib window shown after disconnect
└── tests/
    ├── test_tcp_client_model.py
    ├── test_signal_recorder.py
    └── test_signal_processor.py
```

The `server/` copy is a local-development convenience; `recording.pkl` is not committed (see §2), so the README explains how to place it and launch the server for testing. Graders use their own server and data.

## 4. Components and interfaces

These contracts are frozen on day 1 as importable stubs so all three work packages can proceed in parallel.

### `models/tcp_client_model.py` — `TcpClientModel`

Transport only. Based on the Exercise 5 solution.

- Constants: `CHANNELS = 32`, `SAMPLES_PER_PACKET = 18`, `DTYPE = np.float64`, `PACKET_SIZE_BYTES = 4608`, `SAMPLING_RATE = 2000`.
- `connect(host: str, port: int) -> None` — creates a TCP socket, connects, sets non-blocking mode. Raises `OSError` on failure (caught by the ViewModel).
- `disconnect() -> None` — closes the socket, resets state. Safe to call twice.
- `receive_data() -> list[np.ndarray]` — drains the socket into the byte buffer (loop until `BlockingIOError`), extracts complete packets, returns them as a list of `(32, 18)` float64 arrays. Returns an empty list when no full packet is available. If `recv` returns empty bytes (server closed), disconnects and sets `connection_lost = True` for the ViewModel to detect.
- `is_connected: bool` property.

### `models/signal_recorder.py` — `SignalRecorder`

Owns all received samples for one session.

- `append(packets: list[np.ndarray]) -> None` — concatenates new packets into the session store.
- `rolling_window(seconds: float = 10.0) -> np.ndarray` — newest `seconds * 2000` samples, shape `(32, ≤20000)`, for the live plot.
- `full_recording() -> np.ndarray` — the entire session, shape `(32, N)`, for the offline plot.
- `signal_time_seconds: float` property — `total_samples / sampling_rate` (data-derived, not wall clock).
- `has_data: bool` property, `clear() -> None` — reset at the start of a new connection.

### `models/signal_processor.py` — pure functions

No classes, no Qt, no state. Both live and offline views call the same functions, so parameters cannot drift apart.

- `bandpass(data: np.ndarray, fs: float, low: float = 20.0, high: float = 450.0, order: int = 4) -> np.ndarray` — Butterworth band-pass applied with `scipy.signal.filtfilt` (zero-phase) per channel. Same shape out as in. Accepts `(32, N)` or `(N,)`.
- `rms(data: np.ndarray, fs: float, window_ms: float = 100.0) -> np.ndarray` — moving-window RMS, centered window, same shape out as in (vectorized via cumulative sums, not the O(n·w) reference loop).
- `apply_mode(data, fs, mode: SignalMode) -> np.ndarray` — dispatch for `SignalMode.ORIGINAL / RMS / FILTERED` (a `StrEnum` defined in this module).

### `viewmodels/main_viewmodel.py` — `MainViewModel(QObject)`

Holds application state: port text, connection status, selected channel (0–31), selected mode, all-channels toggle.

Qt signals:
- `plot_updated(object, object)` — x (seconds), y for the selected channel/mode.
- `all_channels_updated(object, object)` — x, Y `(32, N)` processed with the current mode.
- `status_updated(str)` — connection status and error messages.
- `signal_time_updated(float)` — running signal time in seconds.
- `session_ended(object, float)` — full recording `(32, N)` and fs; the offline view opens on this signal.

Slots / methods called by the View: `connect_clicked(port_text: str)`, `disconnect_clicked()`, `set_channel(int)`, `set_mode(str)`, `toggle_all_channels(bool)`.

Internals: a `QTimer` at 10 ms calls `receive_data()`, appends to the recorder, and emits plot data. The all-channels signal is emitted only every 10th tick (~100 ms) to keep 32-channel filtering affordable.

### Views

- `main_view.py` — window with port `QLineEdit`, Connect / Disconnect buttons, status `QLabel`, channel `QComboBox` (1–32), mode `QComboBox`, y-scale `QDoubleSpinBox`, signal-time label, Plot All Channels toggle button, and the live plot area. Wires ViewModel signals to widgets; contains no data logic.
- `live_plot_view.py` — VisPy `SceneCanvas` with linked axis widgets and a `Line` visual (Exercise 4 pattern); `update_plot(x, y)` and `set_y_scale(value)`.
- `all_channels_view.py` — VisPy view drawing 32 `Line` visuals with a fixed vertical offset per channel; channel labels on the y-axis.
- `offline_plot_view.py` — Matplotlib `FigureCanvasQTAgg` in a Qt window with its own channel and mode selectors; re-renders the full recording on selection change.

## 5. Data flow

1. `QTimer` fires every 10 ms → `MainViewModel.on_tick()`.
2. `TcpClientModel.receive_data()` returns 0+ `(32, 18)` packets.
3. `SignalRecorder.append(packets)` stores them in the full session and updates the rolling window.
4. ViewModel takes the rolling window, extracts the selected channel, applies the selected mode via `signal_processor`, and emits `plot_updated(x, y)` with `x` in seconds. `signal_time_updated` is emitted every tick.
5. Every 10th tick, if the all-channels view is active, the full 32-channel rolling window is processed and `all_channels_updated` is emitted.
6. On disconnect (user action or `connection_lost`): the timer stops, the socket closes, and `session_ended(full_recording, fs)` opens the offline Matplotlib view. The recorder is cleared on the next connect.

The View layer only reacts to signals and renders; it never reads from the socket or the recorder directly.

## 6. Performance guardrails

- Single-channel live: `filtfilt` on one channel of ≤20000 samples per frame is cheap.
- All-channels live: filtering 32 channels every frame is not — refresh that view at ~100 ms (every 10th tick) instead of 10 ms.
- `filtfilt` needs a minimum signal length (`padlen`). When the buffer is shorter than the filter's minimum, the filtered/RMS modes fall back to the original signal and note it in the status line, rather than raising.

## 7. Error handling

Every case surfaces as a status message; the app keeps running.

| Case | Behavior |
|---|---|
| Server not running / wrong host | `connect()` raises `OSError` → "Could not connect: {error}"; no timer started |
| Invalid port text | Validate 1–65535 before connecting; "Enter a valid port (1–65535)"; no connection attempt |
| Connection lost mid-stream | `recv` returns empty → model disconnects, ViewModel detects `connection_lost`, stops timer, opens offline view if data exists |
| No data for offline plot | `has_data` is False → "No data recorded yet"; offline window does not open |
| Invalid channel/mode selection | Channel clamped to 0–31, mode validated against the enum; status note |
| Filter on too-short buffer | Fall back to original signal, status note (see §6) |

## 8. Testing

Model layer only, so tests run headless without a Qt display (clean CI).

- `test_signal_processor.py` — a known sinusoid: band-pass attenuates out-of-band frequencies; RMS of a constant-amplitude signal approximates its true RMS; output shape equals input shape; short-input fallback path.
- `test_signal_recorder.py` — `append` grows the full recording; `rolling_window` caps at 20000 samples and keeps the newest; `signal_time_seconds` matches sample count / fs; `clear` resets.
- `test_tcp_client_model.py` — feed synthetic bytes split across arbitrary chunk boundaries into the extraction logic; assert correct `(32, 18)` packets and that leftover partial bytes stay buffered (the core TCP-stream reconstruction).

CI: GitHub Actions on every pull request runs `uv sync` then `pytest`. A green check plus one approving review is required before merge into `main`.

Manual verification before submission: run the provided server + the app against the pass-criteria checklist; each teammate performs a fresh `uv sync` + launch on their own machine.

## 9. Work packages

Equal in size; the integration-critical pieces are on WP1 (Onur) so a blocker never sits with someone else.

**WP1 — Onur — skeleton, transport, integration**
- Repository setup: private repo, protected `main`, uv project + lock, folder skeleton, GitHub Actions, PR template, `.gitignore`.
- Day-1 merge of all interface stubs (empty but importable classes and signatures) so WP2/WP3 start immediately.
- `TcpClientModel`, `SignalRecorder`, and their tests.
- `MainViewModel` core: QTimer, connection state, signal wiring, error handling.
- Integration, the bulk of PR reviews, and the submission email.

**WP2 — Marc or Uğur — live visualization**
- `main_view`: port input, connect/disconnect, status, channel + mode selectors, y-scale, signal-time label.
- `live_plot_view`: VisPy single channel, seconds x-axis, adjustable y-scale.
- `all_channels_view`: 32 offset traces plus return to single-channel.

**WP3 — the other of Marc/Uğur — processing, offline, documentation**
- `signal_processor`: band-pass + RMS + tests.
- `offline_plot_view`: Matplotlib, channel/mode selection, opens on disconnect.
- README (setup/usage/parameters/who-did-what), docstring sweep, clean-install and error-scenario manual tests.

Marc and Uğur pick WP2/WP3 between themselves; the README records the split by name.

## 10. Git workflow

- `main` is protected; no direct pushes.
- Each task on a `feat/<short-kebab>` branch → pull request → one approving review + green CI → merge.
- Reviews cross over: WP2 ↔ WP3 review each other; either reviews WP1.
- Atomic commits, meaningful English messages in `type: what and why` form (`feat: add rolling buffer to recorder`). Commit early and often — the graders inspect history.
- Repository visibility: private during development; switched to public on the submission day so graders can access it and other groups cannot copy it beforehand. (No instructor directive on this exists; default choice.)

## 11. Timeline

Today is 2026-07-05; deadline 2026-07-31 24:00. The detailed assignment README is published Monday 2026-07-07; groups are finalized that Friday.

| Window | Target |
|---|---|
| Jul 07–13 | Skeleton + stubs merged; TCP client streams from the provided server; WP2 static UI; WP3 processor functions with tests |
| Jul 14–20 | Single-channel live streaming end to end; all-channels view; first offline plot |
| Jul 21–27 | All three modes in both views; error scenarios; README; polish |
| Jul 28–30 | Jul 28 = feature freeze. Clean-install test on all three machines, fixes; Jul 30 repo made public + submission email sent |

Jul 31 is a buffer day; no work is left to the last day. Friday Q&A sessions (Jul 10 / 17 / 24) are used for blockers.

## 12. Out of scope (YAGNI)

- No authentication, persistence to disk, or configuration files beyond the dependency file.
- No receive thread — the QTimer + non-blocking socket pattern is what the course teaches and what the graders expect.
- No features beyond the minimum requirements.
- No packaging/installer; running via `uv run python main.py` from a clean checkout is the delivery.

## 5. Data flow

1. User enters a port and clicks Connect. The ViewModel validates the input, calls `tcp_client.connect()`, clears the recorder, starts the 10 ms timer, and emits a status update. Streaming starts automatically — no separate start button.
2. On every timer tick the ViewModel calls `receive_data()`; new `(32, 18)` packets go into the `SignalRecorder`.
3. The ViewModel takes the rolling window, applies the selected mode to the selected channel via `signal_processor`, builds the x-axis in seconds, and emits `plot_updated`. Every 10th tick it processes all 32 channels and emits `all_channels_updated`.
4. The views only render what they receive through signals.
5. On Disconnect (or a lost connection) the timer stops, the socket closes, and `session_ended` fires with the full recording — the offline Matplotlib window opens. A new Connect starts a fresh session.

## 6. Signal processing parameters

Documented here and in the README, as required:

- **Band-pass filter:** Butterworth, order 4, 20–450 Hz, applied with `filtfilt` (zero-phase). Standard surface-EMG band; taken from the Exercise 2 reference solution. 450 Hz is safely below the 1000 Hz Nyquist limit at fs = 2000 Hz.
- **RMS:** centered moving window of 100 ms (200 samples at 2000 Hz), the Exercise 2 default; a common envelope window for EMG.

## 7. Error handling

Never crash; every failure becomes a status message.

| Scenario | Behavior |
|---|---|
| Server not running / wrong port | `connect()` raises `OSError` → status "Could not connect: …"; app stays idle |
| Invalid port input (non-numeric, out of 1–65535) | Validation before connect → status message; no conn
