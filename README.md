# EMG TCP Signal Viewer — Applied Programming 2026 Final Project

**Group 23**

A PySide6 desktop application that connects to the Exercise 5 TCP server, streams
32-channel EMG data, and plots it live with VisPy. When the stream stops it opens
an offline Matplotlib window for inspecting the full recorded session. The app
follows a strict Model–View–ViewModel (MVVM) architecture whose layer boundaries
are enforced in CI.

## Group members and responsibilities

The work was split into three packages, and every change reached `main` through a
reviewed pull request. The table below gives each package's **primary author** —
the person who designed and implemented it. Integration and the final
verification pass then crossed package lines: shared docstring coverage, the
extra `signal_processor` tests, and the axis-visibility fix in the two live
views were done by Onur on top of Marc's and Uğur's code. `git blame` therefore
shows more than one author on several files, which is intentional.

| Member | GitHub | Work package | Responsibilities |
| --- | --- | --- | --- |
| **Onur Tellioğlu** — onur.tellioglu@fau.de | [@onur-tellioglu](https://github.com/onur-tellioglu) | WP1 — Core & integration | Project scaffolding, tooling and CI, the TCP client model, the signal recorder, the main (live) ViewModel, `main.py`, and overall integration. |
| **Marc Teyra Galiano** — marc.teyra@fau.de | [@mteyra](https://github.com/mteyra) | WP2 — Live visualization | The main window (port input, connect/disconnect, status, channel/mode selectors, y-scale, signal-time label), the live VisPy single-channel plot, and the *Plot All Channels* (32-channel) view. |
| **Uğur Taşdan** — flick.tasdan@fau.de | [@Fairlander-Flick](https://github.com/Fairlander-Flick) | WP3 — Processing, offline & docs | The signal-processing functions (`bandpass`, `rms`, mode dispatch) with their tests, the offline ViewModel, the embedded Matplotlib offline window, and this documentation. |

Git history note: commits appear under each member's configured Git identity,
which is not always their full name — Uğur's commits are authored as both
"Ugur Tasdan" and "Fairlander Flick", and one of Marc's as "HAUNTED (Marc)".
The GitHub column above is the authoritative mapping.

## Requirements

- **Python ≥ 3.12** (the project is pinned to 3.12 via `.python-version`).
- **[uv](https://docs.astral.sh/uv/)** — the project and dependency manager.
  Install it from the official guide: <https://docs.astral.sh/uv/getting-started/installation/>.

`uv` provisions the correct Python version and all dependencies (PySide6, VisPy,
Matplotlib, NumPy, SciPy) automatically from the locked `uv.lock`, so a clean
checkout installs reproducibly.

## Installation

```bash
git clone https://github.com/onur-tellioglu/applied-programming-group23.git
cd applied-programming-group23
uv sync
```

`uv sync` creates a virtual environment and installs the exact locked versions.

## Running the local test server

The graders run their own server against their own data; the app only needs a
reachable server on `localhost` at the port you enter. For local testing you can
run the provided copy of the Exercise 5 server:

1. Obtain `recording.pkl` from the **course repository root**
   (`NsquaredLab/Applied-Programming-2026`). It is data, not code, and is
   **gitignored** — it will not be in this repo.
2. Copy `recording.pkl` into this repository's root directory.
3. Start the server:

   ```bash
   uv run python server/main.py
   ```

The server streams the recording over TCP. Note the port it prints (default
`12345`).

## Running the application

```bash
uv run python main.py
```

1. Enter the server **port** in the input field (prefilled with `12345`, the
   server default, but editable).
2. Click **Connect**. Streaming starts **automatically** on a successful
   connection — there is no separate "start" button.
3. The **status label** shows the connection state (connected, disconnected,
   stream ended, or an error message).
4. Click **Disconnect** to stop; the offline window then opens automatically.

## Live plot usage

- **Channel selector** — a combo box listing channels **1–32**; pick which single
  channel is shown in the rolling live view.
- **Mode selector** — a combo box with the three processing modes:
  **Original**, **Filtered** (band-pass), and **RMS** (envelope).
- **Y-scale** — a spin box setting the single-channel plot's vertical range to
  ±*value*. Channel amplitudes differ a lot between recordings and even between
  channels of one recording, so if a trace runs off the top and bottom of the
  plot, raise this value; if it looks flat, lower it. The all-channels view
  scales itself automatically and ignores this setting.
- **Signal-time label** — shows the elapsed signal time in seconds; the x-axis is
  in **seconds** (samples converted to time), and the window scrolls as data
  arrives.
- **Plot All Channels** — a toggle that switches to a view of all 32 channels at
  once, drawn with a small vertical offset between them; toggle again to return to
  the single-channel view.

## Offline inspection

As soon as streaming stops (Disconnect, stream end, or a dropped connection) an
**offline Matplotlib window opens automatically** showing the **full** recorded
session — the x-axis spans the entire recording, not just the last rolling
window. Inside it you can:

- select any channel (1–32), and
- switch between **Original / Filtered / RMS**,

with the plot re-rendered over the complete session each time. If no data was
received before disconnecting, no window opens and the status label says so.

## Signal-processing parameters

All processing lives in `models/signal_processor.py` as pure functions shared by
both the live and offline views (so the two can never drift apart). Parameters
follow Exercise 2:

- **Band-pass filter** — Butterworth, **order 4**, **20–450 Hz**, applied
  zero-phase with `scipy.signal.filtfilt`. This is the standard surface-EMG band.
  Because `filtfilt` needs more samples than its padding length (~28 samples for
  order 4), buffers shorter than that are returned **unchanged**; at stream start
  the Filtered/RMS views therefore briefly show the raw signal until enough
  samples have arrived (documented, not a bug).
- **RMS envelope** — a **centered moving window of 100 ms** (200 samples at
  2000 Hz), computed efficiently with `scipy.ndimage.uniform_filter1d` (O(N) per
  channel). RMS is computed on the **band-pass-filtered** signal, matching the
  Exercise 2 pipeline: **raw → band-pass → RMS**.

**Data contract:** each packet is 32 channels × 18 samples of `float64`
(4608 bytes), sampled at **fs = 2000 Hz**.

## Project structure (MVVM)

```
applied-programming-group23/
├── main.py                      # entry point: builds the MVVM graph, starts Qt
├── models/                      # socket / numpy / scipy only — no GUI code
│   ├── tcp_client_model.py      # transport: socket, byte buffer, packet extraction
│   ├── signal_recorder.py       # full-session store + rolling live window
│   └── signal_processor.py      # pure functions + SignalMode: bandpass, RMS, dispatch
├── viewmodels/                  # PySide6.QtCore only — no widgets, no socket
│   ├── main_viewmodel.py        # QTimer polling loop, live state, Qt signals
│   └── offline_viewmodel.py     # holds the finished recording, serves offline arrays
├── views/                       # Qt widgets / VisPy / Matplotlib — render only
│   ├── main_view.py             # main window: controls, status, selectors, live area
│   ├── live_plot_view.py        # VisPy single-channel widget
│   ├── all_channels_view.py     # VisPy 32-channel offset widget
│   └── offline_plot_view.py     # embedded Matplotlib window (no pyplot.show)
├── server/main.py               # provided Exercise 5 server (local dev only)
├── scripts/check_mvvm_boundaries.py   # CI import-boundary lint
└── tests/                       # model-layer tests (no Qt / no display)
```

**Boundary rules** (enforced in CI by `scripts/check_mvvm_boundaries.py`):

- **Models** import only `socket`, `numpy`, `scipy` — a model never knows a GUI
  exists.
- **ViewModels** import `PySide6.QtCore` only (plus the models) — never
  `QtWidgets`, never a plotting library, never `views/`.
- **Views** render ready-to-render arrays received through Qt signals — a view
  never touches a socket, never calls `signal_processor`, and never reads a model
  directly.

A boundary violation fails the build instead of reaching the submission.

## Error handling

The application never crashes; every failure surfaces as a status message.

| Situation | Behaviour |
| --- | --- |
| Server not running / refused | Status: "Could not connect: …"; no crash. |
| Invalid port (non-numeric or outside 1–65535) | Validated before connecting → status "Enter a valid port (1-65535)."; no connection attempt. |
| Connection lost mid-stream | Streaming stops cleanly; the recorded data so far opens in the offline window. |
| No data before disconnect | Status notes no data was recorded; no offline window opens. |
| Invalid channel / processing selection | Channel index is clamped; an unknown mode is reported in the status and otherwise ignored. |

## Tests

```bash
uv run pytest
```

Tests cover the **model layer only** — the layer that imports no Qt and needs no
display, so CI runs headless (no OpenGL/X server). Coverage:

- **`test_tcp_client_model.py`** — byte-buffer packet reassembly and extraction.
- **`test_signal_recorder.py`** — session storage and the rolling live window.
- **`test_signal_processor.py`** — the band-pass removes content on both sides of
  the 20–450 Hz band, the RMS of a known sinusoid approaches `A/√2`, shapes are
  preserved for `(N,)` and `(C, N)` inputs, the too-short-buffer path returns the
  input unchanged, and each `apply_mode` branch routes to the right pipeline
  (including RMS running on the *filtered* signal) while an unknown mode raises.

Every function in `models/` is covered by these tests.

CI (`.github/workflows/ci.yml`) runs `uv sync`, the import-boundary lint, then
`pytest` on every pull request; a green run **and** one approving review are
required to merge into `main`.
