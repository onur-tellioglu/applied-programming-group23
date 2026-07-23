"""Application entry point.

Builds the MVVM object graph and starts the Qt event loop. VisPy is
pinned to the PySide6 backend BEFORE any canvas exists, so it can never
bind to a stray PyQt installation.
"""
import sys

import vispy
from PySide6.QtWidgets import QApplication

from viewmodels.main_viewmodel import MainViewModel
from viewmodels.offline_viewmodel import OfflineViewModel
from views.main_view import MainView


def main() -> None:
    """Configure the VisPy backend, build the MVVM graph, and run the app.

    The VisPy backend must be selected before the QApplication is created
    so that every canvas binds to PySide6. The ViewModel is constructed
    first and injected into the View, which keeps the View free of any
    model-layer knowledge.
    """
    vispy.use(app="pyside6")
    app = QApplication(sys.argv)
    view_model = MainViewModel()
    offline_view_model = OfflineViewModel()
    window = MainView(view_model, offline_view_model)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
