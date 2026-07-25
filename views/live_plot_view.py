"""VisPy widget for the single-channel live EMG plot.

This widget only renders arrays emitted by the ViewModel.
It owns no networking, processing, or model-layer logic.
"""

import numpy as np
from PySide6.QtWidgets import QVBoxLayout, QWidget
from vispy import scene

# VisPy's axis defaults are white text on a white axis line, which is
# invisible on this canvas's white background - only the light grey tick
# marks would show. Dark values are passed explicitly so the tick numbers
# and the axis captions are actually readable.
AXIS_STYLE = {
    "text_color": "black",
    "axis_color": "black",
    "tick_color": (0.35, 0.35, 0.35),
}


class LivePlotView(QWidget):
    """SceneCanvas with linked axes and one line visual.

    The x-axis is in seconds. The y-range is symmetric around zero and
    controlled by the Y-scale spin box in the main window.
    """

    def __init__(self, y_scale: float = 300.0, parent=None):
        """Initialize the canvas, axes, and line visual."""
        super().__init__(parent)
        self._y_scale = float(y_scale)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.canvas = scene.SceneCanvas(keys="interactive", show=False, bgcolor="white")
        grid = self.canvas.central_widget.add_grid(margin=10)

        self.y_axis = scene.AxisWidget(
            orientation="left", axis_label="Amplitude", **AXIS_STYLE
        )
        self.x_axis = scene.AxisWidget(
            orientation="bottom", axis_label="Time (s)", **AXIS_STYLE
        )
        self.y_axis.width_max = 80
        self.x_axis.height_max = 60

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
        """Render one frame from x/y arrays emitted by the ViewModel."""
        x = np.asarray(x, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64)

        if x.size < 2 or y.size < 2:
            return

        self.line.set_data(pos=np.column_stack((x, y)))
        self.view.camera.set_range(
            x=(float(x[0]), float(x[-1])),
            y=(-self._y_scale, self._y_scale),
        )

    def set_y_scale(self, value: float) -> None:
        """Update the symmetric y-range used on subsequent renders."""
        self._y_scale = float(value)
