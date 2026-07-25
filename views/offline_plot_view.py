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
    """Window showing one channel of the finished session, in Matplotlib.

    A pure View: it builds the widgets, forwards the user's channel and
    mode choices to the ViewModel, and redraws whatever arrays come
    back over `offline_updated`. It never processes data itself.
    """

    def __init__(self, view_model, parent=None):
        """Build the controls and the embedded canvas, then wire signals.

        `view_model` is an OfflineViewModel; the channel count is
        hardcoded here (spec section 5.6) so the View imports no model.
        """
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
