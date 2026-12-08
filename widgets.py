"""Custom animated PyQt widgets and dialogs for the GHFighter desktop GUI."""

from __future__ import annotations

import math
from typing import Callable

from game import GameMode, GameStatus, LetterState, MAX_ATTEMPTS, StatsData, WORD_LENGTH
from qt_compat import (
    AlignCenter,
    AlignHCenter,
    AlignLeft,
    AlignRight,
    AlignVCenter,
    Antialiasing,
    EaseInOutQuad,
    EaseLinear,
    EaseOutCubic,
    FontBold,
    FontDemiBold,
    FontNormal,
    FrameHLine,
    FramePlain,
    NoBrush,
    NoFocus,
    NoPen,
    PointingHandCursor,
    PolicyExpanding,
    PolicyFixed,
    QApplication,
    QBrush,
    QColor,
    QDialog,
    QFont,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPainter,
    QPen,
    QPointF,
    QPushButton,
    QRectF,
    QSize,
    QTimer,
    QVariantAnimation,
    QVBoxLayout,
    QWidget,
    TextAntialiasing,
    TransparentForMouseEvents,
    pyqtSignal,
)
from theme import Theme

UI_FONT_FAMILY = "Segoe UI"
CJK_FONT_FAMILY = "Microsoft YaHei UI"


def make_font(size: int, bold: bool = False, family: str = CJK_FONT_FAMILY) -> QFont:
    font = QFont(family, size)
    font.setWeight(FontBold if bold else FontNormal)
    return font


def _state_color(state: LetterState, theme: Theme) -> str:
    if state == LetterState.CORRECT:
        return theme.correct
    if state == LetterState.PRESENT:
        return theme.present
    if state == LetterState.ABSENT:
        return theme.absent
    return theme.tile_empty_bg


class TileWidget(QWidget):
    """Single letter tile with pop, 3D-like flip, and win-bounce animations."""

    def __init__(
        self,
        theme: Theme,
        tile_size: int = 58,
        pad: int = 4,
        font_size: int = 24,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._theme = theme
        self._base_tile_size = tile_size
        self._base_pad = pad
        self._base_font_size = font_size
        self._tile_size = tile_size
        self._pad = pad
        self._font_size = font_size
        self._ui_scale = 1.0
        self._letter = ""
        self._state = LetterState.EMPTY

        self._scale_x = 1.0
        self._scale_y = 1.0
        self._offset_y = 0.0
        self._generation = 0

        self._anim: QVariantAnimation | None = None
        self.setFixedSize(tile_size + pad * 2, tile_size + pad * 2 + 4)

    def set_ui_scale(self, scale: float) -> None:
        self._ui_scale = scale
        self._tile_size = max(36, round(self._base_tile_size * scale))
        self._pad = max(3, round(self._base_pad * scale))
        self._font_size = max(15, round(self._base_font_size * scale))
        extra_h = max(4, round(4 * scale))
        self.setFixedSize(self._tile_size + self._pad * 2, self._tile_size + self._pad * 2 + extra_h)
        self.update()

    def set_theme(self, theme: Theme) -> None:
        self._theme = theme
        self.update()

    def set_content(self, letter: str, state: LetterState, animate_pop: bool = False) -> None:
        self._stop_anim()
        self._letter = letter.upper()[:1]
        self._state = state
        self._scale_x = 1.0
        self._scale_y = 1.0
        self._offset_y = 0.0
        if animate_pop and self._letter:
            self._run_pop()
        else:
            self.update()

    def reset(self) -> None:
        self._generation += 1
        self._stop_anim()
        self._letter = ""
        self._state = LetterState.EMPTY
        self._scale_x = 1.0
        self._scale_y = 1.0
        self._offset_y = 0.0
        self.update()

    def _stop_anim(self) -> None:
        if self._anim is not None:
            self._anim.stop()
            self._anim.deleteLater()
            self._anim = None

    def _run_pop(self) -> None:
        self._stop_anim()
        anim = QVariantAnimation(self)
        anim.setDuration(115)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(EaseOutCubic)

        def _on_val(val) -> None:
            t = float(val)
            s = 1.0 + 0.11 * math.sin(math.pi * t)
            self._scale_x = s
            self._scale_y = s
            self.update()

        def _on_done() -> None:
            self._scale_x = 1.0
            self._scale_y = 1.0
            self.update()

        anim.valueChanged.connect(_on_val)
        anim.finished.connect(_on_done)
        self._anim = anim
        anim.start()

    def flip_to(
        self,
        target_state: LetterState,
        delay_ms: int = 0,
        on_done: Callable[[], None] | None = None,
    ) -> None:
        gen = self._generation

        def _start() -> None:
            if gen != self._generation:
                return
            self._stop_anim()
            flipped = {"done": False}
            anim = QVariantAnimation(self)
            anim.setDuration(360)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(EaseInOutQuad)

            def _on_val(val) -> None:
                t = float(val)
                if t < 0.5:
                    self._scale_y = max(0.03, 1.0 - 2.0 * t)
                else:
                    if not flipped["done"]:
                        flipped["done"] = True
                        self._state = target_state
                    self._scale_y = max(0.03, (t - 0.5) * 2.0)
                self.update()

            def _on_done() -> None:
                if gen != self._generation:
                    return
                self._state = target_state
                self._scale_y = 1.0
                self.update()
                if on_done is not None:
                    on_done()

            anim.valueChanged.connect(_on_val)
            anim.finished.connect(_on_done)
            self._anim = anim
            anim.start()

        if delay_ms > 0:
            QTimer.singleShot(delay_ms, _start)
        else:
            _start()

    def win_bounce(self, delay_ms: int = 0) -> None:
        gen = self._generation

        def _start() -> None:
            if gen != self._generation:
                return
            self._stop_anim()
            anim = QVariantAnimation(self)
            anim.setDuration(360)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(EaseLinear)

            def _on_val(val) -> None:
                t = float(val)
                self._offset_y = -7.0 * math.sin(math.pi * t)
                self.update()

            def _on_done() -> None:
                self._offset_y = 0.0
                self.update()

            anim.valueChanged.connect(_on_val)
            anim.finished.connect(_on_done)
            self._anim = anim
            anim.start()

        if delay_ms > 0:
            QTimer.singleShot(delay_ms, _start)
        else:
            _start()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(Antialiasing, True)
        painter.setRenderHint(TextAntialiasing, True)

        cx = self.width() / 2.0
        cy = self.height() / 2.0 + 1.0 + self._offset_y

        painter.save()
        painter.translate(cx, cy)
        painter.scale(self._scale_x, self._scale_y)

        half = self._tile_size / 2.0
        rect = QRectF(-half, -half, self._tile_size, self._tile_size)
        radius = max(5.0, 6.0 * self._ui_scale)

        revealed = self._state in (LetterState.ABSENT, LetterState.PRESENT, LetterState.CORRECT)
        if revealed:
            painter.setPen(NoPen)
            painter.setBrush(QBrush(QColor(_state_color(self._state, self._theme))))
            painter.drawRoundedRect(rect, radius, radius)
            text_color = QColor(self._theme.tile_text_revealed)
        else:
            border_hex = (
                self._theme.tile_active_border
                if self._state == LetterState.TYPING and self._letter
                else self._theme.tile_empty_border
            )
            pen_w = max(2.0, 2.0 * self._ui_scale)
            pen = QPen(QColor(border_hex), pen_w)
            painter.setPen(pen)
            painter.setBrush(QBrush(QColor(self._theme.tile_empty_bg)))
            inset = pen_w / 2.0
            painter.drawRoundedRect(rect.adjusted(inset, inset, -inset, -inset), radius, radius)
            text_color = QColor(self._theme.tile_text_unrevealed)

        if self._letter:
            painter.setPen(text_color)
            painter.setFont(make_font(self._font_size, bold=True, family=UI_FONT_FAMILY))
            painter.drawText(rect, AlignCenter, self._letter)

        painter.restore()


class RowWidget(QWidget):
    """One 5-tile row supporting layout-safe horizontal shake animation."""

    def __init__(self, theme: Theme, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._base_margin = 14
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(self._base_margin, 0, self._base_margin, 0)
        self._layout.setSpacing(0)

        self.tiles: list[TileWidget] = []
        for _ in range(WORD_LENGTH):
            tile = TileWidget(theme=theme, parent=self)
            self.tiles.append(tile)
            self._layout.addWidget(tile)

        self._shake_anim: QVariantAnimation | None = None

    def set_theme(self, theme: Theme) -> None:
        for tile in self.tiles:
            tile.set_theme(theme)

    def set_ui_scale(self, scale: float) -> None:
        self._base_margin = max(12, round(14 * scale))
        self._layout.setContentsMargins(self._base_margin, 0, self._base_margin, 0)
        for tile in self.tiles:
            tile.set_ui_scale(scale)

    def reset(self) -> None:
        if self._shake_anim is not None:
            self._shake_anim.stop()
            self._shake_anim.deleteLater()
            self._shake_anim = None
        self._layout.setContentsMargins(self._base_margin, 0, self._base_margin, 0)
        for tile in self.tiles:
            tile.reset()

    def shake(self) -> None:
        if self._shake_anim is not None:
            self._shake_anim.stop()
            self._shake_anim.deleteLater()

        anim = QVariantAnimation(self)
        anim.setDuration(380)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(EaseLinear)

        def _on_val(val) -> None:
            t = float(val)
            # Damped 3-cycle horizontal shake within +/-10px.
            amp = 10.0 * (1.0 - t)
            dx = round(amp * math.sin(t * math.pi * 6.0))
            self._layout.setContentsMargins(
                self._base_margin + dx, 0, self._base_margin - dx, 0
            )

        def _on_done() -> None:
            self._layout.setContentsMargins(self._base_margin, 0, self._base_margin, 0)

        anim.valueChanged.connect(_on_val)
        anim.finished.connect(_on_done)
        self._shake_anim = anim
        anim.start()


class BoardWidget(QWidget):
    """6x5 letter board managing rows, staggered flips, shakes, and win wave."""

    def __init__(self, theme: Theme, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 2, 0, 2)
        self._layout.setSpacing(0)
        self._layout.setAlignment(AlignCenter)

        self.rows: list[RowWidget] = []
        for _ in range(MAX_ATTEMPTS):
            row = RowWidget(theme=theme, parent=self)
            self.rows.append(row)
            self._layout.addWidget(row, 0, AlignHCenter)

    def set_theme(self, theme: Theme) -> None:
        for row in self.rows:
            row.set_theme(theme)

    def set_ui_scale(self, scale: float) -> None:
        for row in self.rows:
            row.set_ui_scale(scale)

    def clear(self) -> None:
        for row in self.rows:
            row.reset()

    def set_tile(self, row: int, col: int, letter: str, state: LetterState, pop: bool = False) -> None:
        if 0 <= row < MAX_ATTEMPTS and 0 <= col < WORD_LENGTH:
            self.rows[row].tiles[col].set_content(letter, state, animate_pop=pop)

    def shake_row(self, row: int) -> None:
        if 0 <= row < MAX_ATTEMPTS:
            self.rows[row].shake()

    def reveal_row(
        self,
        row: int,
        states: list[LetterState],
        on_all_done: Callable[[], None] | None = None,
    ) -> None:
        if not (0 <= row < MAX_ATTEMPTS):
            return
        tiles = self.rows[row].tiles
        for i, (tile, state) in enumerate(zip(tiles, states)):
            cb = on_all_done if i == WORD_LENGTH - 1 else None
            tile.flip_to(state, delay_ms=i * 135, on_done=cb)

    def play_win_wave(self, row: int) -> None:
        if 0 <= row < MAX_ATTEMPTS:
            for i, tile in enumerate(self.rows[row].tiles):
                tile.win_bounce(delay_ms=i * 75)


class KeyButton(QPushButton):
    """Custom-painted virtual keyboard key with crisp states and hover feedback."""

    def __init__(self, key_id: str, label: str, theme: Theme, wide: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.key_id = key_id
        self._label = label
        self._theme = theme
        self._wide = wide
        self._ui_scale = 1.0
        self._state = LetterState.EMPTY
        self._hovered = False
        self._pressed = False

        self.setFocusPolicy(NoFocus)
        self.setCursor(PointingHandCursor)
        self.setFixedSize(68 if wide else 43, 54)

    def set_ui_scale(self, scale: float) -> None:
        self._ui_scale = scale
        w = round((68 if self._wide else 43) * scale)
        h = round(54 * scale)
        self.setFixedSize(max(30, w), max(38, h))
        self.update()

    def set_theme(self, theme: Theme) -> None:
        self._theme = theme
        self.update()

    def set_letter_state(self, state: LetterState) -> None:
        if self._state != state:
            self._state = state
            self.update()

    def enterEvent(self, event) -> None:  # noqa: N802
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hovered = False
        self._pressed = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        self._pressed = True
        self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        self._pressed = False
        self.update()
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(Antialiasing, True)
        painter.setRenderHint(TextAntialiasing, True)

        if self._state in (LetterState.CORRECT, LetterState.PRESENT, LetterState.ABSENT):
            base = QColor(_state_color(self._state, self._theme))
            fg = QColor(self._theme.key_revealed_text)
        else:
            base = QColor(self._theme.key_bg)
            fg = QColor(self._theme.key_text)

        if self._pressed:
            bg = base.darker(118)
        elif self._hovered:
            bg = base.lighter(110) if self._theme.name == "dark" else base.darker(106)
        else:
            bg = base

        rect = QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)
        painter.setPen(NoPen)
        painter.setBrush(QBrush(bg))
        painter.drawRoundedRect(rect, max(5.0, 6.0 * self._ui_scale), max(5.0, 6.0 * self._ui_scale))

        painter.setPen(fg)
        if self.key_id == "BACKSPACE":
            self._draw_backspace_icon(painter, fg)
        else:
            base_font = 11 if self._wide else 14
            font_size = max(9, round(base_font * self._ui_scale))
            painter.setFont(make_font(font_size, bold=True, family=UI_FONT_FAMILY))
            painter.drawText(rect, AlignCenter, self._label)

    def _draw_backspace_icon(self, painter: QPainter, color: QColor) -> None:
        cx = self.width() / 2.0
        cy = self.height() / 2.0
        s = self._ui_scale
        pen = QPen(color, max(1.6, 1.9 * s))
        painter.setPen(pen)
        painter.setBrush(NoBrush)

        # Clean vector backspace key outline + inner X.
        pts = [
            QPointF(cx - 10 * s, cy),
            QPointF(cx - 4 * s, cy - 6.5 * s),
            QPointF(cx + 10 * s, cy - 6.5 * s),
            QPointF(cx + 10 * s, cy + 6.5 * s),
            QPointF(cx - 4 * s, cy + 6.5 * s),
        ]
        for i in range(len(pts)):
            painter.drawLine(pts[i], pts[(i + 1) % len(pts)])

        painter.drawLine(QPointF(cx, cy - 2.7 * s), QPointF(cx + 5.4 * s, cy + 2.7 * s))
        painter.drawLine(QPointF(cx + 5.4 * s, cy - 2.7 * s), QPointF(cx, cy + 2.7 * s))


class VirtualKeyboard(QWidget):
    """Three-row QWERTY on-screen keyboard emitting key actions."""

    key_pressed = pyqtSignal(str)

    ROWS = [
        list("QWERTYUIOP"),
        list("ASDFGHJKL"),
        ["ENTER", *list("ZXCVBNM"), "BACKSPACE"],
    ]

    def __init__(self, theme: Theme, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._buttons: dict[str, KeyButton] = {}
        self._row_layouts: list[QHBoxLayout] = []

        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(0, 4, 0, 0)
        self._root.setSpacing(6)

        for row_keys in self.ROWS:
            row_layout = QHBoxLayout()
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(6)
            row_layout.setAlignment(AlignHCenter)
            self._row_layouts.append(row_layout)

            for k in row_keys:
                wide = k in ("ENTER", "BACKSPACE")
                label = "ENTER" if k == "ENTER" else ("" if k == "BACKSPACE" else k)
                btn = KeyButton(key_id=k, label=label, theme=theme, wide=wide, parent=self)
                btn.clicked.connect(lambda _checked=False, key=k: self.key_pressed.emit(key))
                self._buttons[k] = btn
                row_layout.addWidget(btn)

            self._root.addLayout(row_layout)

    def set_ui_scale(self, scale: float) -> None:
        gap = max(4, round(6 * scale))
        self._root.setSpacing(gap)
        for rl in self._row_layouts:
            rl.setSpacing(gap)
        for btn in self._buttons.values():
            btn.set_ui_scale(scale)

    def set_theme(self, theme: Theme) -> None:
        for btn in self._buttons.values():
            btn.set_theme(theme)

    def update_states(self, states: dict[str, LetterState]) -> None:
        for key_id, btn in self._buttons.items():
            if len(key_id) == 1:
                btn.set_letter_state(states.get(key_id, LetterState.EMPTY))


class ToastBanner(QWidget):
    """Floating notification pill rendered smoothly above the board."""

    def __init__(self, theme: Theme, parent: QWidget) -> None:
        super().__init__(parent)
        self._theme = theme
        self._message = ""
        self._alpha = 0.0
        self.setAttribute(TransparentForMouseEvents, True)
        self.hide()

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._fade_out)

        self._fade_anim: QVariantAnimation | None = None

    def set_theme(self, theme: Theme) -> None:
        self._theme = theme
        self.update()

    def show_message(self, message: str, duration_ms: int = 1700) -> None:
        if self._fade_anim is not None:
            self._fade_anim.stop()
            self._fade_anim.deleteLater()
            self._fade_anim = None
        self._hide_timer.stop()

        self._message = message
        self._alpha = 1.0
        self.reposition()
        self.show()
        self.raise_()
        self.update()
        if duration_ms > 0:
            self._hide_timer.start(duration_ms)

    def reposition(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        font = make_font(11, bold=True)
        fm = self.fontMetrics()
        self.setFont(font)
        fm = self.fontMetrics()
        text_w = fm.horizontalAdvance(self._message) if hasattr(fm, "horizontalAdvance") else fm.width(self._message)
        w = max(140, min(parent.width() - 40, text_w + 36))
        h = 38
        x = (parent.width() - w) // 2
        y = 74
        self.setGeometry(x, y, w, h)

    def _fade_out(self) -> None:
        anim = QVariantAnimation(self)
        anim.setDuration(240)
        anim.setStartValue(1.0)
        anim.setEndValue(0.0)
        anim.setEasingCurve(EaseOutCubic)

        def _on_val(val) -> None:
            self._alpha = float(val)
            self.update()

        def _on_done() -> None:
            self._alpha = 0.0
            self.hide()

        anim.valueChanged.connect(_on_val)
        anim.finished.connect(_on_done)
        self._fade_anim = anim
        anim.start()

    def paintEvent(self, event) -> None:  # noqa: N802
        if self._alpha <= 0.01 or not self._message:
            return
        painter = QPainter(self)
        painter.setRenderHint(Antialiasing, True)
        painter.setRenderHint(TextAntialiasing, True)
        painter.setOpacity(self._alpha)

        bg = QColor(self._theme.toast_bg)
        fg = QColor(self._theme.toast_text)
        rect = QRectF(0, 0, self.width(), self.height())
        painter.setPen(NoPen)
        painter.setBrush(QBrush(bg))
        painter.drawRoundedRect(rect, 8.0, 8.0)

        painter.setPen(fg)
        painter.setFont(make_font(11, bold=True))
        painter.drawText(rect, AlignCenter, self._message)


class ToggleSwitch(QWidget):
    """Smooth custom-painted toggle switch for Settings."""

    toggled = pyqtSignal(bool)

    def __init__(self, checked: bool, theme: Theme, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._checked = checked
        self._theme = theme
        self._enabled = True
        self._knob = 1.0 if checked else 0.0
        self._anim: QVariantAnimation | None = None
        self.setFixedSize(46, 26)
        self.setCursor(PointingHandCursor)

    def is_checked(self) -> bool:
        return self._checked

    def set_theme(self, theme: Theme) -> None:
        self._theme = theme
        self.update()

    def set_checked(self, checked: bool, animate: bool = False) -> None:
        if self._checked == checked:
            return
        self._checked = checked
        if animate:
            self._animate_knob(1.0 if checked else 0.0)
        else:
            self._knob = 1.0 if checked else 0.0
            self.update()

    def _animate_knob(self, target: float) -> None:
        if self._anim is not None:
            self._anim.stop()
            self._anim.deleteLater()
        anim = QVariantAnimation(self)
        anim.setDuration(150)
        anim.setStartValue(self._knob)
        anim.setEndValue(target)
        anim.setEasingCurve(EaseOutCubic)
        anim.valueChanged.connect(self._set_knob)
        self._anim = anim
        anim.start()

    def _set_knob(self, val) -> None:
        self._knob = float(val)
        self.update()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if not self.isEnabled():
            return
        self._checked = not self._checked
        self._animate_knob(1.0 if self._checked else 0.0)
        self.toggled.emit(self._checked)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(Antialiasing, True)
        if not self.isEnabled():
            painter.setOpacity(0.45)

        track_color = QColor(self._theme.accent if self._checked else self._theme.divider)
        painter.setPen(NoPen)
        painter.setBrush(QBrush(track_color))
        painter.drawRoundedRect(QRectF(0, 0, self.width(), self.height()), 13.0, 13.0)

        margin = 3.0
        diameter = self.height() - margin * 2
        x = margin + self._knob * (self.width() - diameter - margin * 2)
        painter.setBrush(QBrush(QColor("#FFFFFF")))
        painter.drawEllipse(QRectF(x, margin, diameter, diameter))


class HeaderIconButton(QPushButton):
    """Minimal rounded vector-icon button used in the top navigation bar."""

    def __init__(self, icon_kind: str, tooltip: str, theme: Theme, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._icon_kind = icon_kind
        self._theme = theme
        self._hovered = False
        self._pressed = False
        self.setToolTip(tooltip)
        self.setFocusPolicy(NoFocus)
        self.setCursor(PointingHandCursor)
        self.setFixedSize(36, 36)

    def set_icon_kind(self, icon_kind: str) -> None:
        self._icon_kind = icon_kind
        self.update()

    def apply_theme(self, theme: Theme) -> None:
        self._theme = theme
        self.update()

    def enterEvent(self, event) -> None:  # noqa: N802
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._hovered = False
        self._pressed = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        self._pressed = True
        self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        self._pressed = False
        self.update()
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(Antialiasing, True)
        painter.setRenderHint(TextAntialiasing, True)

        rect = QRectF(1, 1, self.width() - 2, self.height() - 2)
        if self._pressed:
            painter.setPen(NoPen)
            painter.setBrush(QBrush(QColor(self._theme.divider)))
            painter.drawRoundedRect(rect, 8.0, 8.0)
        elif self._hovered:
            painter.setPen(QPen(QColor(self._theme.divider), 1.0))
            painter.setBrush(QBrush(QColor(self._theme.surface_alt)))
            painter.drawRoundedRect(rect, 8.0, 8.0)

        fg = QColor(self._theme.text)
        cx = self.width() / 2.0
        cy = self.height() / 2.0
        pen = QPen(fg, 1.8)
        painter.setPen(pen)
        painter.setBrush(NoBrush)

        kind = self._icon_kind
        if kind == "help":
            painter.drawEllipse(QRectF(cx - 9, cy - 9, 18, 18))
            painter.setFont(make_font(11, bold=True, family=UI_FONT_FAMILY))
            painter.drawText(QRectF(cx - 9, cy - 9, 18, 18), AlignCenter, "?")
        elif kind == "stats":
            # Three crisp vertical chart bars.
            painter.setPen(NoPen)
            painter.setBrush(QBrush(fg))
            painter.drawRoundedRect(QRectF(cx - 8.5, cy - 1, 4.2, 9.5), 1.5, 1.5)
            painter.drawRoundedRect(QRectF(cx - 2.1, cy - 8.5, 4.2, 17.0), 1.5, 1.5)
            painter.drawRoundedRect(QRectF(cx + 4.3, cy - 4.5, 4.2, 13.0), 1.5, 1.5)
        elif kind == "settings":
            painter.drawEllipse(QRectF(cx - 3.6, cy - 3.6, 7.2, 7.2))
            painter.drawEllipse(QRectF(cx - 7.5, cy - 7.5, 15.0, 15.0))
            for deg in range(0, 360, 45):
                rad = math.radians(deg)
                x1 = cx + 7.2 * math.cos(rad)
                y1 = cy + 7.2 * math.sin(rad)
                x2 = cx + 9.5 * math.cos(rad)
                y2 = cy + 9.5 * math.sin(rad)
                painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))
        elif kind == "restart":
            arc_rect = QRectF(cx - 7.5, cy - 7.5, 15.0, 15.0)
            painter.drawArc(arc_rect, 40 * 16, 290 * 16)
            # Arrowhead at top-right of the arc.
            ax, ay = cx + 6.4, cy - 5.0
            painter.drawLine(QPointF(ax, ay), QPointF(ax - 4.5, ay - 0.5))
            painter.drawLine(QPointF(ax, ay), QPointF(ax + 0.5, ay - 4.5))
        elif kind == "sun":
            painter.drawEllipse(QRectF(cx - 4.2, cy - 4.2, 8.4, 8.4))
            for deg in range(0, 360, 45):
                rad = math.radians(deg)
                x1 = cx + 6.6 * math.cos(rad)
                y1 = cy + 6.6 * math.sin(rad)
                x2 = cx + 9.2 * math.cos(rad)
                y2 = cy + 9.2 * math.sin(rad)
                painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))
        elif kind == "moon":
            # Crisp crescent moon using two intersecting arcs with matched endpoints.
            outer = QRectF(cx - 8.0, cy - 8.0, 16.0, 16.0)
            painter.drawArc(outer, 70 * 16, 235 * 16)
            inner = QRectF(cx - 2.0, cy - 9.0, 13.5, 13.5)
            painter.drawArc(inner, 145 * 16, 135 * 16)


def _apply_dialog_style(dialog: QDialog, theme: Theme) -> None:
    dialog.setStyleSheet(
        f"""
        QDialog {{
            background-color: {theme.surface};
            color: {theme.text};
        }}
        QLabel {{
            color: {theme.text};
            background: transparent;
        }}
        QPushButton#primaryBtn {{
            background-color: {theme.accent};
            color: #FFFFFF;
            border: none;
            border-radius: 8px;
            padding: 9px 18px;
            font-weight: bold;
        }}
        QPushButton#primaryBtn:hover {{
            background-color: {theme.accent_hover};
        }}
        QPushButton#secondaryBtn {{
            background-color: {theme.surface_alt};
            color: {theme.text};
            border: 1px solid {theme.divider};
            border-radius: 8px;
            padding: 9px 16px;
            font-weight: bold;
        }}
        QPushButton#secondaryBtn:hover {{
            border-color: {theme.text_muted};
        }}
        """
    )


class ConfirmDialog(QDialog):
    """Themed Yes/No confirmation modal."""

    def __init__(
        self,
        theme: Theme,
        title: str,
        message: str,
        confirm_text: str = "确定",
        cancel_text: str = "取消",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"{title} · GHFighter")
        self.setFixedWidth(360)
        _apply_dialog_style(self, theme)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(14)

        title_lbl = QLabel(title)
        title_lbl.setFont(make_font(14, bold=True))
        layout.addWidget(title_lbl)

        body = QLabel(message)
        body.setWordWrap(True)
        body.setFont(make_font(10))
        body.setStyleSheet(f"color: {theme.text_muted};")
        layout.addWidget(body)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.cancel_btn = QPushButton(cancel_text)
        self.cancel_btn.setObjectName("secondaryBtn")
        self.cancel_btn.setCursor(PointingHandCursor)
        self.cancel_btn.setFont(make_font(10, bold=True))
        self.cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(self.cancel_btn)

        self.confirm_btn = QPushButton(confirm_text)
        self.confirm_btn.setObjectName("primaryBtn")
        self.confirm_btn.setCursor(PointingHandCursor)
        self.confirm_btn.setFont(make_font(10, bold=True))
        self.confirm_btn.clicked.connect(self.accept)
        btn_row.addWidget(self.confirm_btn)

        layout.addLayout(btn_row)


class HelpDialog(QDialog):
    """Visual 'How to Play' guide with sample colored tiles."""

    def __init__(self, theme: Theme, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("游戏规则 · GHFighter")
        self.setFixedWidth(430)
        _apply_dialog_style(self, theme)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)

        title = QLabel("玩法说明")
        title.setFont(make_font(16, bold=True))
        layout.addWidget(title)

        intro = QLabel(
            "你有 6 次机会猜出一个 5 个字母的英文单词。\n"
            "每次提交有效单词后，方格颜色会提示你的猜测离答案有多近："
        )
        intro.setWordWrap(True)
        intro.setFont(make_font(10))
        intro.setStyleSheet(f"color: {theme.text_muted};")
        layout.addWidget(intro)

        self._add_example(
            layout,
            theme,
            "FIGHT",
            0,
            LetterState.CORRECT,
            "字母 F 在单词中，且位置完全正确。",
        )
        self._add_example(
            layout,
            theme,
            "ARENA",
            1,
            LetterState.PRESENT,
            "字母 R 在单词中，但位置不对。",
        )
        self._add_example(
            layout,
            theme,
            "BLADE",
            3,
            LetterState.ABSENT,
            "字母 D 不在目标单词中。",
        )

        divider = QFrame()
        divider.setFrameShape(FrameHLine)
        divider.setFrameShadow(FramePlain)
        divider.setStyleSheet(f"color: {theme.divider};")
        layout.addWidget(divider)

        tips = QLabel(
            "重复字母：先判定所有绿色，再从左到右判定黄色。答案里某个字母出现几次，"
            "最多就只有几个格子能亮绿/黄，多出来的重复字母显示为灰色。"
            "例如答案是 NOISE（只有一个 N），猜 SUNNY 时第 3 个 N 是黄色、第 4 个 N 是灰色。"
        )
        tips.setWordWrap(True)
        tips.setFont(make_font(9))
        tips.setStyleSheet(f"color: {theme.text_muted};")
        layout.addWidget(tips)

        hint_title = QLabel("提示与查看答案")
        hint_title.setFont(make_font(11, bold=True))
        layout.addWidget(hint_title)

        hint_tips = QLabel(
            "仅自由模式可用，每日一词不能使用。\n"
            "提示（每局 2 次）：第 1 次帮你排除一个答案中不存在的字母；"
            "第 2 次告诉你答案中包含的一个字母，但不显示位置。\n"
            "查看答案：直接揭晓本局答案，该局计为未完成（不计胜场、中断连胜）。"
        )
        hint_tips.setWordWrap(True)
        hint_tips.setFont(make_font(9))
        hint_tips.setStyleSheet(f"color: {theme.text_muted};")
        layout.addWidget(hint_tips)

        keys = QLabel(
            "快捷键：直接敲击键盘 A-Z 输入，Enter 提交，Backspace 删字，Ctrl+N 快速开新局，F11 切换全屏。"
        )
        keys.setWordWrap(True)
        keys.setFont(make_font(9))
        keys.setStyleSheet(f"color: {theme.text_muted};")
        layout.addWidget(keys)

        ok_btn = QPushButton("知道了")
        ok_btn.setObjectName("primaryBtn")
        ok_btn.setCursor(PointingHandCursor)
        ok_btn.setFont(make_font(10, bold=True))
        ok_btn.clicked.connect(self.accept)
        layout.addWidget(ok_btn)

    def _add_example(
        self,
        parent_layout: QVBoxLayout,
        theme: Theme,
        word: str,
        highlight_idx: int,
        highlight_state: LetterState,
        caption: str,
    ) -> None:
        row = QHBoxLayout()
        row.setSpacing(2)
        row.setAlignment(AlignLeft)
        for idx, ch in enumerate(word):
            tile = TileWidget(theme=theme, tile_size=38, pad=2, font_size=15)
            st = highlight_state if idx == highlight_idx else LetterState.TYPING
            tile.set_content(ch, st)
            row.addWidget(tile)
        parent_layout.addLayout(row)

        lbl = QLabel(caption)
        lbl.setFont(make_font(10))
        parent_layout.addWidget(lbl)


class StatsDialog(QDialog):
    """Statistics modal with KPI counters, guess distribution chart, and share."""

    new_game_requested = pyqtSignal()

    def __init__(
        self,
        stats: StatsData,
        theme: Theme,
        game_status: GameStatus,
        target_word: str,
        last_win_row: int | None,
        share_text: str,
        mode: GameMode,
        word_phonetic: str = "",
        word_meaning: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._share_text = share_text
        self._theme = theme
        self.setWindowTitle("战绩统计 · GHFighter")
        self.setFixedWidth(440)
        _apply_dialog_style(self, theme)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)

        header = QLabel("战绩统计")
        header.setFont(make_font(16, bold=True))
        header.setAlignment(AlignCenter)
        layout.addWidget(header)

        if game_status != GameStatus.PLAYING:
            if game_status == GameStatus.WON:
                accent_border, tag_text = theme.correct, "本局猜中"
            elif game_status == GameStatus.LOST:
                accent_border, tag_text = theme.present, "本局答案"
            else:  # GameStatus.REVEALED
                accent_border, tag_text = theme.absent, "已看答案 · 计为未完成"
            card = QFrame()
            card.setStyleSheet(
                f"QFrame {{ background-color: {theme.surface_alt}; "
                f"border: 1px solid {theme.divider}; "
                f"border-left: 4px solid {accent_border}; "
                f"border-radius: 8px; }}"
            )
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(14, 10, 14, 10)
            card_layout.setSpacing(6)

            top_row = QHBoxLayout()
            top_row.setSpacing(8)
            tag_lbl = QLabel(tag_text)
            tag_lbl.setFont(make_font(9, bold=True))
            tag_lbl.setStyleSheet(
                f"background-color: {accent_border}; color: #FFFFFF; "
                f"border: none; border-radius: 4px; padding: 2px 7px;"
            )
            top_row.addWidget(tag_lbl)

            word_lbl = QLabel(target_word)
            word_lbl.setFont(make_font(15, bold=True, family=UI_FONT_FAMILY))
            word_lbl.setStyleSheet(f"color: {theme.text}; border: none; background: transparent;")
            top_row.addWidget(word_lbl)

            if word_phonetic:
                phon_lbl = QLabel(f"/{word_phonetic}/")
                phon_lbl.setFont(make_font(10, family=UI_FONT_FAMILY))
                phon_lbl.setStyleSheet(f"color: {theme.text_muted}; border: none; background: transparent;")
                top_row.addWidget(phon_lbl)

            top_row.addStretch(1)
            card_layout.addLayout(top_row)

            if word_meaning:
                meaning_lbl = QLabel(word_meaning)
                meaning_lbl.setWordWrap(True)
                meaning_lbl.setFont(make_font(10))
                meaning_lbl.setStyleSheet(f"color: {theme.text}; border: none; background: transparent;")
                card_layout.addWidget(meaning_lbl)

            layout.addWidget(card)

        # 4 KPI metrics row
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(8)
        metrics = [
            (str(stats.played), "总场次"),
            (f"{stats.win_rate}%", "胜率"),
            (str(stats.current_streak), "当前连胜"),
            (str(stats.max_streak), "最高连胜"),
        ]
        for value, label in metrics:
            box = QVBoxLayout()
            box.setSpacing(2)
            v_lbl = QLabel(value)
            v_lbl.setFont(make_font(20, bold=True, family=UI_FONT_FAMILY))
            v_lbl.setAlignment(AlignCenter)
            t_lbl = QLabel(label)
            t_lbl.setFont(make_font(9))
            t_lbl.setAlignment(AlignCenter)
            t_lbl.setStyleSheet(f"color: {theme.text_muted};")
            box.addWidget(v_lbl)
            box.addWidget(t_lbl)
            kpi_row.addLayout(box)
        layout.addLayout(kpi_row)

        dist_title = QLabel("猜中次数分布")
        dist_title.setFont(make_font(11, bold=True))
        layout.addWidget(dist_title)

        max_val = max(1, max(stats.distribution.values(), default=0))
        bars_layout = QVBoxLayout()
        bars_layout.setSpacing(6)

        for i in range(1, MAX_ATTEMPTS + 1):
            cnt = stats.distribution.get(str(i), 0)
            row = QHBoxLayout()
            row.setSpacing(8)

            num_lbl = QLabel(str(i))
            num_lbl.setFixedWidth(16)
            num_lbl.setFont(make_font(10, bold=True, family=UI_FONT_FAMILY))
            num_lbl.setAlignment(AlignCenter)
            row.addWidget(num_lbl)

            bar_container = QWidget()
            bar_container.setFixedHeight(24)
            bar_hbox = QHBoxLayout(bar_container)
            bar_hbox.setContentsMargins(0, 0, 0, 0)
            bar_hbox.setSpacing(0)

            ratio = cnt / max_val if cnt > 0 else 0.0
            bar_width = max(28, int(ratio * 310))
            is_highlight = game_status == GameStatus.WON and last_win_row == i
            bar_color = theme.correct if is_highlight else theme.bar_bg

            bar_lbl = QLabel(str(cnt))
            bar_lbl.setFixedSize(bar_width, 24)
            bar_lbl.setAlignment(AlignRight | AlignVCenter)
            bar_lbl.setFont(make_font(10, bold=True, family=UI_FONT_FAMILY))
            bar_lbl.setStyleSheet(
                f"background-color: {bar_color}; color: #FFFFFF; "
                f"border-radius: 4px; padding-right: 8px;"
            )
            bar_hbox.addWidget(bar_lbl)
            bar_hbox.addStretch(1)
            row.addWidget(bar_container)
            bars_layout.addLayout(row)

        layout.addLayout(bars_layout)

        # Action buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        if game_status != GameStatus.PLAYING:
            self._share_btn = QPushButton("复制战绩")
            self._share_btn.setObjectName("secondaryBtn")
            self._share_btn.setCursor(PointingHandCursor)
            self._share_btn.setFont(make_font(10, bold=True))
            self._share_btn.clicked.connect(self._copy_share)
            btn_row.addWidget(self._share_btn)

            if mode == GameMode.FREE:
                again_btn = QPushButton("再来一局")
                again_btn.setObjectName("primaryBtn")
                again_btn.setCursor(PointingHandCursor)
                again_btn.setFont(make_font(10, bold=True))
                again_btn.clicked.connect(self._on_new_game)
                btn_row.addWidget(again_btn)
            else:
                close_btn = QPushButton("完成")
                close_btn.setObjectName("primaryBtn")
                close_btn.setCursor(PointingHandCursor)
                close_btn.setFont(make_font(10, bold=True))
                close_btn.clicked.connect(self.accept)
                btn_row.addWidget(close_btn)
        else:
            close_btn = QPushButton("继续游戏")
            close_btn.setObjectName("primaryBtn")
            close_btn.setCursor(PointingHandCursor)
            close_btn.setFont(make_font(10, bold=True))
            close_btn.clicked.connect(self.accept)
            btn_row.addWidget(close_btn)

        layout.addLayout(btn_row)

    def _copy_share(self) -> None:
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(self._share_text)
        self._share_btn.setText("已复制 ✓")

    def _on_new_game(self) -> None:
        self.accept()
        self.new_game_requested.emit()


RESOLUTION_PRESETS: dict[str, tuple[str, int, int]] = {
    "compact": ("紧凑", 540, 740),
    "standard": ("标准", 680, 860),
    "large": ("大号", 860, 980),
    "xlarge": ("超大", 1280, 960),
}


class SettingsDialog(QDialog):
    """Settings modal for theme, high contrast, hard mode, resolution, and game mode."""

    dark_mode_changed = pyqtSignal(bool)
    high_contrast_changed = pyqtSignal(bool)
    hard_mode_changed = pyqtSignal(bool)
    mode_changed = pyqtSignal(str)
    resolution_changed = pyqtSignal(str)
    fullscreen_requested = pyqtSignal()

    def __init__(
        self,
        theme: Theme,
        dark_mode: bool,
        high_contrast: bool,
        hard_mode: bool,
        can_enable_hard_mode: bool,
        current_mode: GameMode,
        current_resolution: str = "standard",
        is_fullscreen: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._theme = theme
        self._current_resolution = current_resolution
        self.setWindowTitle("设置 · GHFighter")
        self.setFixedWidth(440)
        _apply_dialog_style(self, theme)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(13)

        title = QLabel("偏好设置")
        title.setFont(make_font(16, bold=True))
        layout.addWidget(title)

        self._subtitles: list[QLabel] = []
        self._dividers: list[QFrame] = []

        self.hard_switch = self._add_toggle_row(
            layout,
            "困难模式 (Hard Mode)",
            "已揭示的绿/黄字母提示必须在后续猜测中使用",
            hard_mode,
            enabled=hard_mode or can_enable_hard_mode,
        )
        self.hard_switch.toggled.connect(self.hard_mode_changed.emit)

        self.dark_switch = self._add_toggle_row(
            layout,
            "深色主题 (Dark Theme)",
            "切换深色 / 浅色界面配色",
            dark_mode,
        )
        self.dark_switch.toggled.connect(self.dark_mode_changed.emit)

        self.contrast_switch = self._add_toggle_row(
            layout,
            "高对比度配色",
            "使用橙色与蓝色替代绿色与黄色（色弱友好）",
            high_contrast,
        )
        self.contrast_switch.toggled.connect(self.high_contrast_changed.emit)

        self._add_divider(layout)

        res_header = QHBoxLayout()
        res_title = QLabel("窗口分辨率")
        res_title.setFont(make_font(11, bold=True))
        res_hint = QLabel("也可直接拖拽窗口边缘或按 F11 全屏")
        res_hint.setFont(make_font(9))
        res_hint.setStyleSheet(f"color: {theme.text_muted};")
        self._subtitles.append(res_hint)
        res_header.addWidget(res_title)
        res_header.addStretch(1)
        res_header.addWidget(res_hint)
        layout.addLayout(res_header)

        res_grid = QVBoxLayout()
        res_grid.setSpacing(8)
        self._res_buttons: dict[str, QPushButton] = {}
        preset_keys = list(RESOLUTION_PRESETS.keys())
        for row_keys in (preset_keys[:2], preset_keys[2:]):
            row_h = QHBoxLayout()
            row_h.setSpacing(8)
            for key in row_keys:
                label, w, h = RESOLUTION_PRESETS[key]
                btn = QPushButton(f"{label}  {w}×{h}")
                btn.setCursor(PointingHandCursor)
                btn.setFont(make_font(9, bold=True))
                btn.setObjectName(
                    "primaryBtn" if (not is_fullscreen and current_resolution == key) else "secondaryBtn"
                )
                btn.clicked.connect(lambda _c=False, k=key: self._select_resolution(k))
                self._res_buttons[key] = btn
                row_h.addWidget(btn)
            res_grid.addLayout(row_h)

        self._fullscreen_btn = QPushButton("退出全屏 (F11)" if is_fullscreen else "全屏显示 (F11)")
        self._fullscreen_btn.setCursor(PointingHandCursor)
        self._fullscreen_btn.setFont(make_font(9, bold=True))
        self._fullscreen_btn.setObjectName("primaryBtn" if is_fullscreen else "secondaryBtn")
        self._fullscreen_btn.clicked.connect(self._toggle_fullscreen)
        res_grid.addWidget(self._fullscreen_btn)
        layout.addLayout(res_grid)

        self._add_divider(layout)

        mode_title = QLabel("游戏模式")
        mode_title.setFont(make_font(11, bold=True))
        layout.addWidget(mode_title)

        mode_row = QHBoxLayout()
        mode_row.setSpacing(10)

        self._free_btn = QPushButton("自由模式（无限重开）")
        self._daily_btn = QPushButton("每日一词（Daily）")
        for btn, mode_val in ((self._free_btn, GameMode.FREE), (self._daily_btn, GameMode.DAILY)):
            btn.setCursor(PointingHandCursor)
            btn.setFont(make_font(10, bold=True))
            btn.setObjectName("primaryBtn" if current_mode == mode_val else "secondaryBtn")
            btn.clicked.connect(lambda _c=False, m=mode_val.value: self._select_mode(m))
            mode_row.addWidget(btn)
        layout.addLayout(mode_row)

        close_btn = QPushButton("关闭")
        close_btn.setObjectName("secondaryBtn")
        close_btn.setCursor(PointingHandCursor)
        close_btn.setFont(make_font(10, bold=True))
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)

    def _add_divider(self, parent_layout: QVBoxLayout) -> None:
        divider = QFrame()
        divider.setFrameShape(FrameHLine)
        divider.setFrameShadow(FramePlain)
        divider.setStyleSheet(f"color: {self._theme.divider};")
        self._dividers.append(divider)
        parent_layout.addWidget(divider)

    def _select_resolution(self, key: str) -> None:
        self._current_resolution = key
        for k, btn in self._res_buttons.items():
            btn.setObjectName("primaryBtn" if k == key else "secondaryBtn")
        self._fullscreen_btn.setObjectName("secondaryBtn")
        self._fullscreen_btn.setText("全屏显示 (F11)")
        _apply_dialog_style(self, self._theme)
        self.resolution_changed.emit(key)

    def _toggle_fullscreen(self) -> None:
        self.fullscreen_requested.emit()
        self.accept()

    def _select_mode(self, mode_val: str) -> None:
        self.mode_changed.emit(mode_val)
        self.accept()

    def _add_toggle_row(
        self,
        parent_layout: QVBoxLayout,
        title: str,
        subtitle: str,
        checked: bool,
        enabled: bool = True,
    ) -> ToggleSwitch:
        row = QHBoxLayout()
        row.setSpacing(12)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        t_lbl = QLabel(title)
        t_lbl.setFont(make_font(11, bold=True))
        s_lbl = QLabel(subtitle)
        s_lbl.setFont(make_font(9))
        s_lbl.setWordWrap(True)
        s_lbl.setStyleSheet(f"color: {self._theme.text_muted};")
        self._subtitles.append(s_lbl)
        text_col.addWidget(t_lbl)
        text_col.addWidget(s_lbl)
        row.addLayout(text_col, 1)

        sw = ToggleSwitch(checked=checked, theme=self._theme, parent=self)
        sw.setEnabled(enabled)
        row.addWidget(sw, 0, AlignVCenter)
        parent_layout.addLayout(row)
        return sw

    def refresh_theme(self, theme: Theme) -> None:
        self._theme = theme
        _apply_dialog_style(self, theme)
        for lbl in self._subtitles:
            lbl.setStyleSheet(f"color: {theme.text_muted};")
        for div in self._dividers:
            div.setStyleSheet(f"color: {theme.divider};")
        self.hard_switch.set_theme(theme)
        self.dark_switch.set_theme(theme)
        self.contrast_switch.set_theme(theme)
