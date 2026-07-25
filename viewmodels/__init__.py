"""ViewModel layer: state and orchestration between models and views.

Imports PySide6.QtCore only. Views receive ready-to-render arrays over
Qt signals from here, and models are never reached by a view directly.
"""
