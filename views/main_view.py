"""Main application window for live streaming controls and plotting.

The view owns widgets and signal wiring only. It forwards user actions
into the ViewModel and renders updates emitted as Qt signals.
"""

from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from views.all_channels_view import AllChannelsView
from views.live_plot_view import LivePlotView
from views.offline_plot_view import OfflinePlotView

CHANNEL_COUNT = 32
DEFAULT_PORT = "12345"


class MainView(QMainWindow):
    """Main window with controls and switchable live VisPy plots."""

    def __init__(self, view_model, offline_view_model):
        """Build widgets and connect UI events to the provided ViewModels.

        The offline ViewModel drives the Matplotlib window that opens when
        streaming ends; the window itself is created lazily on first use.
        """
        super().__init__()
        self._view_model = view_model
        self._offline_view_model = offline_view_model
        self._offline_window = None

        self.setWindowTitle("EMG TCP Viewer - Group 23")
        self.resize(1200, 800)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)

        controls = QVBoxLayout()
        controls.setSpacing(8)

        controls.addWidget(QLabel("TCP Port:"))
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
        self.channel_box.addItems([f"Channel {index + 1}" for index in range(CHANNEL_COUNT)])
        controls.addWidget(self.channel_box)

        controls.addWidget(QLabel("Signal Mode:"))
        self.mode_box = QComboBox()
        self.mode_box.addItems(view_model.MODE_LABELS)
        controls.addWidget(self.mode_box)

        controls.addWidget(QLabel("Y Scale:"))
        self.y_scale_input = QDoubleSpinBox()
        self.y_scale_input.setRange(0.01, 100000.0)
        self.y_scale_input.setSingleStep(50.0)
        self.y_scale_input.setValue(300.0)
        controls.addWidget(self.y_scale_input)

        self.all_channels_button = QPushButton("Plot All Channels")
        self.all_channels_button.setCheckable(True)
        controls.addWidget(self.all_channels_button)

        self.signal_time_label = QLabel("Signal time: 0.00 s")
        controls.addWidget(self.signal_time_label)

        controls.addStretch()

        self.live_plot = LivePlotView(y_scale=self.y_scale_input.value())
        self.all_channels = None

        self._plot_stack = QStackedWidget()
        self._plot_stack.addWidget(self.live_plot)

        root.addLayout(controls, stretch=0)
        root.addWidget(self._plot_stack, stretch=1)

        self._wire_events()

    def _wire_events(self) -> None:
        """Connect widget events and ViewModel signals."""
        self.connect_button.clicked.connect(
            lambda: self._view_model.connect_clicked(self.port_input.text())
        )
        self.disconnect_button.clicked.connect(self._view_model.disconnect_clicked)
        self.channel_box.currentIndexChanged.connect(self._view_model.set_channel)
        self.mode_box.currentTextChanged.connect(self._view_model.set_mode)
        self.y_scale_input.valueChanged.connect(self.live_plot.set_y_scale)
        self.all_channels_button.toggled.connect(self._toggle_all_channels)

        self._view_model.plot_updated.connect(self.live_plot.update_plot)
        self._view_model.all_channels_updated.connect(self._update_all_channels)
        self._view_model.status_updated.connect(self.status_label.setText)
        self._view_model.signal_time_updated.connect(self._update_signal_time)
        self._view_model.session_ended.connect(self._open_offline)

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

    def _toggle_all_channels(self, active: bool) -> None:
        """Switch between single-channel and all-channels live views."""
        if active and self.all_channels is None:
            self.all_channels = AllChannelsView()
            self._plot_stack.addWidget(self.all_channels)

        self._view_model.toggle_all_channels(active)
        if self.all_channels is not None:
            self._plot_stack.setCurrentWidget(self.all_channels if active else self.live_plot)
        self.all_channels_button.setText(
            "Back to Single Channel" if active else "Plot All Channels"
        )

    def _update_all_channels(self, x, data) -> None:
        """Forward all-channel updates only after the view exists."""
        if self.all_channels is None:
            return
        self.all_channels.update_all(x, data)

    def _update_signal_time(self, seconds: float) -> None:
        """Render elapsed signal time text from the ViewModel."""
        self.signal_time_label.setText(f"Signal time: {seconds:.2f} s")
