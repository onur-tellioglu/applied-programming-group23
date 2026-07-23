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
    QVBoxLayout,
    QWidget,
)

from views.live_plot_view import LivePlotView

CHANNEL_COUNT = 32
DEFAULT_PORT = "12345"


class MainView(QMainWindow):
    """Main window with controls and a single-channel live VisPy plot."""

    def __init__(self, view_model):
        """Build widgets and connect UI events to the provided ViewModel."""
        super().__init__()
        self._view_model = view_model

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

        self.signal_time_label = QLabel("Signal time: 0.00 s")
        controls.addWidget(self.signal_time_label)

        controls.addStretch()

        self.live_plot = LivePlotView(y_scale=self.y_scale_input.value())

        root.addLayout(controls, stretch=0)
        root.addWidget(self.live_plot, stretch=1)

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

        self._view_model.plot_updated.connect(self.live_plot.update_plot)
        self._view_model.status_updated.connect(self.status_label.setText)
        self._view_model.signal_time_updated.connect(self._update_signal_time)

    def _update_signal_time(self, seconds: float) -> None:
        """Render elapsed signal time text from the ViewModel."""
        self.signal_time_label.setText(f"Signal time: {seconds:.2f} s")
