"""Qt 绑定兼容层：优先 PySide6，回退 PyQt5。"""

try:
    from PySide6 import QtCore, QtGui, QtWidgets
    from PySide6.QtCore import QObject, QThread, QTimer, Signal, Slot
    from PySide6.QtWidgets import QTableWidget

    QT_BINDING = "PySide6"
except ImportError:  # pragma: no cover - 仅在没有 PySide6 的环境走这里
    from PyQt5 import QtCore, QtGui, QtWidgets
    from PyQt5.QtCore import QObject, QThread, QTimer, pyqtSignal as Signal
    from PyQt5.QtCore import pyqtSlot as Slot
    from PyQt5.QtWidgets import QTableWidget

    QT_BINDING = "PyQt5"


def exec_app(app):
    """兼容 PySide6 的 exec() 与旧版 PyQt5 的 exec_()。"""
    return app.exec() if hasattr(app, "exec") else app.exec_()
