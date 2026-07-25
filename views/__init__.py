"""View layer: Qt widgets, VisPy canvases, and the Matplotlib window.

Rendering only. A view never opens a socket, never processes samples,
and never imports from models/ - everything it draws arrives through a
ViewModel signal.
"""
