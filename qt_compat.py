"""Unified compatibility layer supporting both PyQt6 and PyQt5.

Prefers PyQt6 when available and falls back cleanly to PyQt5, normalizing
enum namespaces and exec/exec_ differences so application code stays clean.
"""

from __future__ import annotations

try:
    from PyQt6 import QtCore, QtGui, QtWidgets
    from PyQt6.QtCore import (
        QEasingCurve,
        QPoint,
        QPointF,
        QPropertyAnimation,
        QRect,
        QRectF,
        QSize,
        Qt,
        QTimer,
        QVariantAnimation,
        pyqtSignal,
    )
    from PyQt6.QtGui import (
        QBrush,
        QColor,
        QFont,
        QFontMetrics,
        QIcon,
        QKeyEvent,
        QLinearGradient,
        QPainter,
        QPainterPath,
        QPen,
        QPixmap,
        QPolygonF,
        QRadialGradient,
    )
    from PyQt6.QtWidgets import (
        QApplication,
        QCheckBox,
        QDialog,
        QFrame,
        QGraphicsOpacityEffect,
        QGridLayout,
        QHBoxLayout,
        QLabel,
        QMainWindow,
        QPushButton,
        QSizePolicy,
        QSpacerItem,
        QVBoxLayout,
        QWidget,
    )

    QT_API = "PyQt6"
except ImportError:
    from PyQt5 import QtCore, QtGui, QtWidgets  # type: ignore[no-redef]
    from PyQt5.QtCore import (  # type: ignore[no-redef]
        QEasingCurve,
        QPoint,
        QPointF,
        QPropertyAnimation,
        QRect,
        QRectF,
        QSize,
        Qt,
        QTimer,
        QVariantAnimation,
        pyqtSignal,
    )
    from PyQt5.QtGui import (  # type: ignore[no-redef]
        QBrush,
        QColor,
        QFont,
        QFontMetrics,
        QIcon,
        QKeyEvent,
        QLinearGradient,
        QPainter,
        QPainterPath,
        QPen,
        QPixmap,
        QPolygonF,
        QRadialGradient,
    )
    from PyQt5.QtWidgets import (  # type: ignore[no-redef]
        QApplication,
        QCheckBox,
        QDialog,
        QFrame,
        QGraphicsOpacityEffect,
        QGridLayout,
        QHBoxLayout,
        QLabel,
        QMainWindow,
        QPushButton,
        QSizePolicy,
        QSpacerItem,
        QVBoxLayout,
        QWidget,
    )

    QT_API = "PyQt5"


if QT_API == "PyQt6":
    AlignCenter = Qt.AlignmentFlag.AlignCenter
    AlignLeft = Qt.AlignmentFlag.AlignLeft
    AlignRight = Qt.AlignmentFlag.AlignRight
    AlignVCenter = Qt.AlignmentFlag.AlignVCenter
    AlignHCenter = Qt.AlignmentFlag.AlignHCenter

    NoFocus = Qt.FocusPolicy.NoFocus
    StrongFocus = Qt.FocusPolicy.StrongFocus
    PointingHandCursor = Qt.CursorShape.PointingHandCursor
    NoPen = Qt.PenStyle.NoPen
    NoBrush = Qt.BrushStyle.NoBrush
    Antialiasing = QPainter.RenderHint.Antialiasing
    TextAntialiasing = QPainter.RenderHint.TextAntialiasing
    SmoothPixmapTransform = QPainter.RenderHint.SmoothPixmapTransform

    Key_Return = Qt.Key.Key_Return
    Key_Enter = Qt.Key.Key_Enter
    Key_Backspace = Qt.Key.Key_Backspace
    Key_Delete = Qt.Key.Key_Delete
    Key_Escape = Qt.Key.Key_Escape
    Key_A = Qt.Key.Key_A
    Key_Z = Qt.Key.Key_Z
    Key_N = Qt.Key.Key_N
    Key_F11 = Qt.Key.Key_F11
    ControlModifier = Qt.KeyboardModifier.ControlModifier
    AltModifier = Qt.KeyboardModifier.AltModifier
    MetaModifier = Qt.KeyboardModifier.MetaModifier

    EaseOutCubic = QEasingCurve.Type.OutCubic
    EaseInOutSine = QEasingCurve.Type.InOutSine
    EaseOutBack = QEasingCurve.Type.OutBack
    EaseInOutQuad = QEasingCurve.Type.InOutQuad
    EaseLinear = QEasingCurve.Type.Linear

    PolicyExpanding = QSizePolicy.Policy.Expanding
    PolicyFixed = QSizePolicy.Policy.Fixed
    PolicyMinimum = QSizePolicy.Policy.Minimum
    PolicyPreferred = QSizePolicy.Policy.Preferred

    FrameHLine = QFrame.Shape.HLine
    FramePlain = QFrame.Shadow.Plain

    FontBold = QFont.Weight.Bold
    FontDemiBold = QFont.Weight.DemiBold
    FontMedium = QFont.Weight.Medium
    FontNormal = QFont.Weight.Normal

    TransparentForMouseEvents = Qt.WidgetAttribute.WA_TransparentForMouseEvents
    TranslucentBackground = Qt.WidgetAttribute.WA_TranslucentBackground
else:
    AlignCenter = Qt.AlignCenter  # type: ignore[attr-defined]
    AlignLeft = Qt.AlignLeft  # type: ignore[attr-defined]
    AlignRight = Qt.AlignRight  # type: ignore[attr-defined]
    AlignVCenter = Qt.AlignVCenter  # type: ignore[attr-defined]
    AlignHCenter = Qt.AlignHCenter  # type: ignore[attr-defined]

    NoFocus = Qt.NoFocus  # type: ignore[attr-defined]
    StrongFocus = Qt.StrongFocus  # type: ignore[attr-defined]
    PointingHandCursor = Qt.PointingHandCursor  # type: ignore[attr-defined]
    NoPen = Qt.NoPen  # type: ignore[attr-defined]
    NoBrush = Qt.NoBrush  # type: ignore[attr-defined]
    Antialiasing = QPainter.Antialiasing  # type: ignore[attr-defined]
    TextAntialiasing = QPainter.TextAntialiasing  # type: ignore[attr-defined]
    SmoothPixmapTransform = QPainter.SmoothPixmapTransform  # type: ignore[attr-defined]

    Key_Return = Qt.Key_Return  # type: ignore[attr-defined]
    Key_Enter = Qt.Key_Enter  # type: ignore[attr-defined]
    Key_Backspace = Qt.Key_Backspace  # type: ignore[attr-defined]
    Key_Delete = Qt.Key_Delete  # type: ignore[attr-defined]
    Key_Escape = Qt.Key_Escape  # type: ignore[attr-defined]
    Key_A = Qt.Key_A  # type: ignore[attr-defined]
    Key_Z = Qt.Key_Z  # type: ignore[attr-defined]
    Key_N = Qt.Key_N  # type: ignore[attr-defined]
    Key_F11 = Qt.Key_F11  # type: ignore[attr-defined]
    ControlModifier = Qt.ControlModifier  # type: ignore[attr-defined]
    AltModifier = Qt.AltModifier  # type: ignore[attr-defined]
    MetaModifier = Qt.MetaModifier  # type: ignore[attr-defined]

    EaseOutCubic = QEasingCurve.OutCubic  # type: ignore[attr-defined]
    EaseInOutSine = QEasingCurve.InOutSine  # type: ignore[attr-defined]
    EaseOutBack = QEasingCurve.OutBack  # type: ignore[attr-defined]
    EaseInOutQuad = QEasingCurve.InOutQuad  # type: ignore[attr-defined]
    EaseLinear = QEasingCurve.Linear  # type: ignore[attr-defined]

    PolicyExpanding = QSizePolicy.Expanding  # type: ignore[attr-defined]
    PolicyFixed = QSizePolicy.Fixed  # type: ignore[attr-defined]
    PolicyMinimum = QSizePolicy.Minimum  # type: ignore[attr-defined]
    PolicyPreferred = QSizePolicy.Preferred  # type: ignore[attr-defined]

    FrameHLine = QFrame.HLine  # type: ignore[attr-defined]
    FramePlain = QFrame.Plain  # type: ignore[attr-defined]

    FontBold = QFont.Bold  # type: ignore[attr-defined]
    FontDemiBold = QFont.DemiBold  # type: ignore[attr-defined]
    FontMedium = QFont.Medium  # type: ignore[attr-defined]
    FontNormal = QFont.Normal  # type: ignore[attr-defined]

    TransparentForMouseEvents = Qt.WA_TransparentForMouseEvents  # type: ignore[attr-defined]
    TranslucentBackground = Qt.WA_TranslucentBackground  # type: ignore[attr-defined]


def enable_high_dpi() -> None:
    """Enable crisp high-DPI rendering before creating QApplication."""
    if QT_API == "PyQt5":
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)  # type: ignore[attr-defined]
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)  # type: ignore[attr-defined]


def qt_exec(obj) -> int:
    """Call exec() on PyQt6 or exec_() on PyQt5."""
    return obj.exec() if hasattr(obj, "exec") else obj.exec_()
