"""VisPy widget showing all 32 live channels with vertical offsets.

This view renders preprocessed arrays emitted by the ViewModel. It does
not reach into models or perform signal processing itself.
"""

import numpy as np
from PySide6.QtWidgets import QVBoxLayout, QWidget
from vispy import scene

# Same reason as in live_plot_view: VisPy defaults to white axis text,
# which disappears on this white canvas.
AXIS_STYLE = {
    "text_color": "black",
    "axis_color": "black",
    "tick_color": (0.35, 0.35, 0.35),
}


class AllChannelsView(QWidget):
    """Render all channels as stacked traces inside one VisPy canvas."""

    def __init__(self, channels: int = 32, parent=None):
        """Initialize the canvas, axes, and one line visual per channel."""
        super().__init__(parent)
        self.channels = channels

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.canvas = scene.SceneCanvas(keys="interactive", show=False, bgcolor="white")
        grid = self.canvas.central_widget.add_grid(margin=10)

        # The offset ticks run into five digits, so the caption needs a
        # bigger margin than VisPy's default 35 or it lands on top of them,
        # and the column has to be wide enough to hold both.
        self.y_axis = scene.AxisWidget(
            orientation="left",
            axis_label="Channel Offset",
            axis_label_margin=80,
            **AXIS_STYLE,
        )
        self.x_axis = scene.AxisWidget(
            orientation="bottom", axis_label="Time (s)", **AXIS_STYLE
        )
        self.y_axis.width_max = 120
        self.x_axis.height_max = 60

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
        """Render all channels with adaptive vertical spacing."""
        x = np.asarray(x, dtype=np.float64)
        data = np.asarray(data, dtype=np.float64)

        if x.size < 2 or data.shape != (self.channels, x.size):
            return

        spread = float(np.median(data.max(axis=1) - data.min(axis=1)))
        offset_step = max(spread * 1.5, 1e-9)

        for index, line in enumerate(self.lines):
            line.set_data(pos=np.column_stack((x, data[index] + index * offset_step)))

        self.view.camera.set_range(
            x=(float(x[0]), float(x[-1])),
            y=(-offset_step, self.channels * offset_step),
        )