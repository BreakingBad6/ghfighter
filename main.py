"""GHFighter Desktop GUI Application (PyQt6 / PyQt5 compatible)."""

from __future__ import annotations

import sys
from pathlib import Path

from game import GHFighterGame, GameMode, GameStatus, LetterState, StatsStore, WordList
from qt_compat import (
    AlignCenter,
    AlignHCenter,
    AlignVCenter,
    AltModifier,
    Antialiasing,
    ControlModifier,
    FrameHLine,
    FramePlain,
    Key_A,
    Key_Backspace,
    Key_Delete,
    Key_Enter,
    Key_Escape,
    Key_F11,
    Key_N,
    Key_Return,
    Key_Z,
    MetaModifier,
    NoBrush,
    NoFocus,
    NoPen,
    PointingHandCursor,
    QApplication,
    QBrush,
    QColor,
    QFrame,
    QHBoxLayout,
    QIcon,
    QKeyEvent,
    QLabel,
    QLinearGradient,
    QMainWindow,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPointF,
    QPolygonF,
    QPushButton,
    QRadialGradient,
    QRectF,
    QTimer,
    QVBoxLayout,
    QWidget,
    StrongFocus,
    TextAntialiasing,
    enable_high_dpi,
    qt_exec,
)
from theme import Theme, get_theme
from widgets import (
    BoardWidget,
    ConfirmDialog,
    HeaderIconButton,
    HelpDialog,
    RESOLUTION_PRESETS,
    SettingsDialog,
    StatsDialog,
    ToastBanner,
    UI_FONT_FAMILY,
    VirtualKeyboard,
    make_font,
)


def render_app_icon_pixmap(size: int = 64) -> QPixmap:
    """Render the GHFighter geometric badge ('GF' + three status tiles) at any size."""
    pix = QPixmap(size, size)
    pix.fill(QColor(0, 0, 0, 0))
    painter = QPainter(pix)
    painter.setRenderHint(Antialiasing, True)
    painter.scale(size / 100.0, size / 100.0)

    badge_rect = QRectF(4.0, 4.0, 92.0, 92.0)
    badge_path = QPainterPath()
    badge_path.addRoundedRect(badge_rect, 22.0, 22.0)

    bg_grad = QLinearGradient(0.0, 4.0, 0.0, 96.0)
    bg_grad.setColorAt(0.0, QColor("#212C42"))
    bg_grad.setColorAt(1.0, QColor("#0F1522"))
    painter.fillPath(badge_path, QBrush(bg_grad))

    painter.save()
    painter.setClipPath(badge_path)
    glow = QRadialGradient(QPointF(80.0, 18.0), 60.0)
    glow.setColorAt(0.0, QColor(46, 158, 107, 92))
    glow.setColorAt(0.65, QColor(46, 158, 107, 22))
    glow.setColorAt(1.0, QColor(46, 158, 107, 0))
    painter.fillRect(badge_rect, QBrush(glow))

    sheen = QPolygonF([
        QPointF(4.0, 4.0),
        QPointF(62.0, 4.0),
        QPointF(24.0, 96.0),
        QPointF(4.0, 96.0),
    ])
    painter.setPen(NoPen)
    painter.setBrush(QColor(255, 255, 255, 11))
    painter.drawPolygon(sheen)
    painter.restore()

    border_grad = QLinearGradient(0.0, 4.0, 0.0, 96.0)
    border_grad.setColorAt(0.0, QColor("#4A6082"))
    border_grad.setColorAt(1.0, QColor("#243047"))
    painter.setPen(QPen(QBrush(border_grad), 2.4))
    painter.setBrush(NoBrush)
    painter.drawRoundedRect(QRectF(5.2, 5.2, 89.6, 89.6), 20.8, 20.8)

    g_poly = QPolygonF([
        QPointF(21.0, 17.0),
        QPointF(48.0, 17.0),
        QPointF(48.0, 25.8),
        QPointF(24.8, 25.8),
        QPointF(24.8, 52.2),
        QPointF(39.2, 52.2),
        QPointF(39.2, 43.2),
        QPointF(31.5, 43.2),
        QPointF(31.5, 35.2),
        QPointF(48.0, 35.2),
        QPointF(48.0, 56.0),
        QPointF(43.0, 61.0),
        QPointF(21.0, 61.0),
        QPointF(16.0, 56.0),
        QPointF(16.0, 22.0),
    ])
    f_poly = QPolygonF([
        QPointF(60.0, 17.0),
        QPointF(84.0, 17.0),
        QPointF(84.0, 25.8),
        QPointF(63.8, 25.8),
        QPointF(63.8, 35.2),
        QPointF(80.5, 35.2),
        QPointF(77.5, 43.2),
        QPointF(63.8, 43.2),
        QPointF(63.8, 61.0),
        QPointF(55.0, 61.0),
        QPointF(55.0, 22.0),
    ])

    painter.setPen(NoPen)
    painter.save()
    painter.translate(0.0, 2.4)
    painter.setBrush(QColor(0, 0, 0, 125))
    painter.drawPolygon(g_poly)
    painter.drawPolygon(f_poly)
    painter.restore()

    g_grad = QLinearGradient(0.0, 17.0, 0.0, 61.0)
    g_grad.setColorAt(0.0, QColor("#FFFFFF"))
    g_grad.setColorAt(1.0, QColor("#DCE4F0"))
    painter.setBrush(QBrush(g_grad))
    painter.drawPolygon(g_poly)

    f_grad = QLinearGradient(0.0, 17.0, 0.0, 61.0)
    f_grad.setColorAt(0.0, QColor("#4EE69E"))
    f_grad.setColorAt(1.0, QColor("#289E68"))
    painter.setBrush(QBrush(f_grad))
    painter.drawPolygon(f_poly)

    for x, color in ((16.0, "#2E9E6B"), (40.0, "#E5A92E"), (64.0, "#4B5870")):
        painter.setBrush(QColor(color))
        painter.drawRoundedRect(QRectF(x, 70.5, 20.0, 12.0), 3.6, 3.6)

    painter.end()
    return pix


def create_app_icon() -> QIcon:
    """Create a multi-resolution GHFighter QIcon."""
    icon = QIcon()
    for sz in (16, 24, 32, 48, 64, 128):
        icon.addPixmap(render_app_icon_pixmap(sz))
    return icon


class GHFighterWindow(QMainWindow):
    """Main GHFighter desktop window."""

    def __init__(
        self,
        word_list: WordList | None = None,
        stats_store: StatsStore | None = None,
    ) -> None:
        super().__init__()
        self.word_list = word_list or WordList()
        self.stats_store = stats_store or StatsStore()
        self.game = GHFighterGame(self.word_list, self.stats_store)

        self._dark_mode = self.stats_store.data.settings.dark_mode
        self._high_contrast = self.stats_store.data.settings.high_contrast
        self._resolution_key = self.stats_store.data.settings.resolution
        self._ui_scale = 1.0
        self.theme: Theme = get_theme(self._dark_mode, self._high_contrast)

        self._animating = False
        self._session_gen = 0
        self._active_settings_dialog: SettingsDialog | None = None

        self.setWindowTitle("GHFighter")
        self.setWindowIcon(create_app_icon())
        self.setMinimumSize(460, 640)
        self.setFocusPolicy(StrongFocus)

        self._build_ui()
        self._apply_theme()
        self._apply_resolution(self._resolution_key, center=True, persist=False)
        self._sync_board_from_game()
        self._update_status_bar()

    def _build_ui(self) -> None:
        central = QWidget(self)
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(16, 8, 16, 16)
        root.setSpacing(6)

        # ---- Top Header Bar ----
        header = QHBoxLayout()
        header.setContentsMargins(0, 2, 0, 2)
        header.setSpacing(4)

        left_group = QHBoxLayout()
        left_group.setSpacing(4)
        self._help_btn = HeaderIconButton("help", "玩法说明", self.theme, self)
        self._help_btn.clicked.connect(self.open_help)
        self._restart_btn = HeaderIconButton("restart", "开始新一局 (Ctrl+N)", self.theme, self)
        self._restart_btn.clicked.connect(self.new_free_game)
        left_group.addWidget(self._help_btn)
        left_group.addWidget(self._restart_btn)
        # Symmetry spacer to keep GHFIGHTER dead-center (3 buttons on right vs 2 on left).
        left_spacer = QWidget()
        left_spacer.setFixedWidth(40)
        left_group.addWidget(left_spacer)

        self._title_lbl = QLabel("GHFIGHTER")
        title_font = make_font(18, bold=True, family=UI_FONT_FAMILY)
        title_font.setLetterSpacing(title_font.AbsoluteSpacing if hasattr(title_font, "AbsoluteSpacing") else title_font.SpacingType.AbsoluteSpacing, 2.8)
        self._title_lbl.setFont(title_font)
        self._title_lbl.setAlignment(AlignCenter)

        right_group = QHBoxLayout()
        right_group.setSpacing(4)
        self._theme_btn = HeaderIconButton(
            "sun" if self._dark_mode else "moon", "切换深色/浅色主题", self.theme, self
        )
        self._theme_btn.clicked.connect(self._toggle_theme_quick)
        self._stats_btn = HeaderIconButton("stats", "战绩统计", self.theme, self)
        self._stats_btn.clicked.connect(self.open_stats)
        self._settings_btn = HeaderIconButton("settings", "设置", self.theme, self)
        self._settings_btn.clicked.connect(self.open_settings)
        right_group.addWidget(self._theme_btn)
        right_group.addWidget(self._stats_btn)
        right_group.addWidget(self._settings_btn)

        header.addLayout(left_group)
        header.addStretch(1)
        header.addWidget(self._title_lbl)
        header.addStretch(1)
        header.addLayout(right_group)
        root.addLayout(header)

        # ---- Header Divider ----
        self._divider = QFrame()
        self._divider.setFrameShape(FrameHLine)
        self._divider.setFrameShadow(FramePlain)
        self._divider.setFixedHeight(1)
        root.addWidget(self._divider)

        # ---- Subtle Mode / Status Strip ----
        status_row = QHBoxLayout()
        status_row.setContentsMargins(4, 2, 4, 0)
        status_row.setSpacing(8)

        self._mode_btn = QPushButton()
        self._mode_btn.setFocusPolicy(NoFocus)
        self._mode_btn.setCursor(PointingHandCursor)
        self._mode_btn.setFont(make_font(9, bold=True))
        self._mode_btn.setToolTip("点击切换 自由模式 / 每日一词")
        self._mode_btn.clicked.connect(self._toggle_mode_quick)
        status_row.addWidget(self._mode_btn)

        self._hard_badge = QLabel("困难模式")
        self._hard_badge.setFont(make_font(9, bold=True))
        status_row.addWidget(self._hard_badge)

        status_row.addStretch(1)

        self._hint_btn = QPushButton("提示 (2)")
        self._hint_btn.setFocusPolicy(NoFocus)
        self._hint_btn.setCursor(PointingHandCursor)
        self._hint_btn.setFont(make_font(9, bold=True))
        self._hint_btn.setToolTip("使用提示：第 1 次排除一个字母，第 2 次揭示答案中的一个字母（不显示位置）")
        self._hint_btn.clicked.connect(self.use_hint)
        status_row.addWidget(self._hint_btn)

        self._reveal_btn = QPushButton("查看答案")
        self._reveal_btn.setFocusPolicy(NoFocus)
        self._reveal_btn.setCursor(PointingHandCursor)
        self._reveal_btn.setFont(make_font(9, bold=True))
        self._reveal_btn.setToolTip("直接揭晓答案，本局计为未完成（每日一词不可用）")
        self._reveal_btn.clicked.connect(self.reveal_answer)
        status_row.addWidget(self._reveal_btn)

        self._status_lbl = QLabel("")
        self._status_lbl.setFont(make_font(9))
        status_row.addWidget(self._status_lbl)

        self._again_btn = QPushButton("再来一局")
        self._again_btn.setFocusPolicy(NoFocus)
        self._again_btn.setCursor(PointingHandCursor)
        self._again_btn.setFont(make_font(9, bold=True))
        self._again_btn.clicked.connect(self.new_free_game)
        self._again_btn.hide()
        status_row.addWidget(self._again_btn)

        root.addLayout(status_row)

        # ---- 6x5 Game Board ----
        root.addStretch(1)
        self.board = BoardWidget(theme=self.theme, parent=central)
        root.addWidget(self.board, 0, AlignHCenter)
        root.addStretch(1)

        # ---- On-Screen QWERTY Keyboard ----
        self.keyboard = VirtualKeyboard(theme=self.theme, parent=central)
        self.keyboard.key_pressed.connect(self.handle_virtual_key)
        root.addWidget(self.keyboard, 0, AlignHCenter)

        # ---- Floating Toast Notification ----
        self.toast = ToastBanner(theme=self.theme, parent=central)

    def _apply_theme(self) -> None:
        t = self.theme
        central = self.centralWidget()
        if central is not None:
            central.setStyleSheet(f"QWidget {{ background-color: {t.bg}; color: {t.text}; }}")

        self._title_lbl.setStyleSheet(f"color: {t.text}; background: transparent;")
        self._divider.setStyleSheet(f"background-color: {t.divider}; border: none;")
        self._status_lbl.setStyleSheet(f"color: {t.text_muted}; background: transparent;")

        self._mode_btn.setStyleSheet(
            f"""
            QPushButton {{
                background-color: {t.badge_bg};
                color: {t.badge_text};
                border: 1px solid {t.divider};
                border-radius: 10px;
                padding: 3px 10px;
            }}
            QPushButton:hover {{
                border-color: {t.text_muted};
            }}
            """
        )
        self._hard_badge.setStyleSheet(
            f"background-color: {t.present}; color: #FFFFFF; "
            f"border-radius: 10px; padding: 3px 9px;"
        )
        self._again_btn.setStyleSheet(
            f"""
            QPushButton {{
                background-color: {t.accent};
                color: #FFFFFF;
                border: none;
                border-radius: 10px;
                padding: 3px 12px;
            }}
            QPushButton:hover {{
                background-color: {t.accent_hover};
            }}
            """
        )

        # Hint / Reveal buttons: quiet pill style that fits the status strip.
        pill_style = (
            f"""
            QPushButton {{
                background-color: {t.badge_bg};
                color: {t.badge_text};
                border: 1px solid {t.divider};
                border-radius: 10px;
                padding: 3px 10px;
            }}
            QPushButton:hover {{
                border-color: {t.text_muted};
                background-color: {t.surface_alt};
            }}
            QPushButton:disabled {{
                color: {t.text_muted};
                border-color: {t.divider};
                background-color: transparent;
            }}
            """
        )
        self._hint_btn.setStyleSheet(pill_style)
        self._reveal_btn.setStyleSheet(pill_style)

        self._theme_btn.set_icon_kind("sun" if self._dark_mode else "moon")
        for btn in (self._help_btn, self._restart_btn, self._theme_btn, self._stats_btn, self._settings_btn):
            btn.apply_theme(t)

        self.board.set_theme(t)
        self.keyboard.set_theme(t)
        self.toast.set_theme(t)

    def _update_status_bar(self) -> None:
        if self.game.mode == GameMode.DAILY and self.game.puzzle_number is not None:
            self._mode_btn.setText(f"每日一词 #{self.game.puzzle_number}")
            self._restart_btn.setToolTip("切换到自由模式开始新局 (Ctrl+N)")
        else:
            self._mode_btn.setText("自由模式")
            self._restart_btn.setToolTip("开始新一局 (Ctrl+N)")

        self._hard_badge.setVisible(self.game.hard_mode)

        # Hint and Reveal only apply while a round is in progress. In Daily mode they stay
        # visible but greyed out, so the "no help in Daily" rule is obvious.
        playing = self.game.status == GameStatus.PLAYING
        daily = self.game.mode == GameMode.DAILY
        self._hint_btn.setVisible(playing)
        self._reveal_btn.setVisible(playing)
        self._hint_btn.setEnabled((not daily) and self.game.hints_remaining > 0)
        self._reveal_btn.setEnabled((not daily) and playing)
        if daily:
            self._hint_btn.setText("提示")
            self._hint_btn.setToolTip("每日一词不能使用提示")
            self._reveal_btn.setText("查看答案")
            self._reveal_btn.setToolTip("每日一词不能查看答案")
        else:
            self._hint_btn.setText(f"提示 ({self.game.hints_remaining})")
            self._hint_btn.setToolTip(
                "使用提示：第 1 次排除一个字母，第 2 次揭示答案中的一个字母（不显示位置）"
            )
            self._reveal_btn.setToolTip("直接揭晓答案，本局计为未完成")

        if self.game.status == GameStatus.WON:
            self._status_lbl.setText(self._format_end_status(self.game.target))
            self._again_btn.setVisible(self.game.mode == GameMode.FREE)
        elif self.game.status == GameStatus.LOST:
            self._status_lbl.setText(self._format_end_status(f"答案 {self.game.target}"))
            self._again_btn.setVisible(self.game.mode == GameMode.FREE)
        elif self.game.status == GameStatus.REVEALED:
            self._status_lbl.setText(self._format_end_status(f"已看答案 {self.game.target}"))
            self._again_btn.setVisible(self.game.mode == GameMode.FREE)
        else:
            remaining = 6 - len(self.game.guesses)
            self._status_lbl.setText(f"剩余 {remaining} 次机会")
            self._status_lbl.setToolTip("")
            self._again_btn.hide()

    def _format_end_status(self, prefix: str) -> str:
        phonetic, meaning = self.game.target_definition()
        first_line = meaning.splitlines()[0] if meaning else ""
        if len(first_line) > 18:
            first_line = first_line[:17] + "…"
        full_tip = self.game.target
        if phonetic:
            full_tip += f" /{phonetic}/"
        if meaning:
            full_tip += f"\n{meaning}"
        self._status_lbl.setToolTip(full_tip)
        return f"{prefix} · {first_line}" if first_line else prefix

    def _sync_board_from_game(self) -> None:
        self.board.clear()
        for r, (guess, states) in enumerate(zip(self.game.guesses, self.game.evaluations)):
            for c, (ch, st) in enumerate(zip(guess, states)):
                self.board.set_tile(r, c, ch, st, pop=False)

        if self.game.status == GameStatus.PLAYING:
            row = self.game.current_row
            for c, ch in enumerate(self.game.current_input):
                self.board.set_tile(row, c, ch, LetterState.TYPING, pop=False)

        self.keyboard.update_states(self.game.keyboard_states())

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if hasattr(self, "board"):
            self._update_ui_scale()
        if hasattr(self, "toast"):
            self.toast.reposition()

    def _update_ui_scale(self, force: bool = False) -> None:
        w = max(self.width(), 440)
        h = max(self.height(), 600)
        scale_w = (w - 44) / 484.0
        scale_h = (h - 168) / 594.0
        scale = max(0.74, min(2.20, min(scale_w, scale_h)))
        if not force and abs(scale - self._ui_scale) < 0.015:
            return
        self._ui_scale = scale
        self.board.set_ui_scale(scale)
        self.keyboard.set_ui_scale(scale)
        title_pt = max(15, min(26, round(18 * (0.65 + 0.35 * scale))))
        title_font = make_font(title_pt, bold=True, family=UI_FONT_FAMILY)
        spacing_type = (
            title_font.AbsoluteSpacing
            if hasattr(title_font, "AbsoluteSpacing")
            else title_font.SpacingType.AbsoluteSpacing
        )
        title_font.setLetterSpacing(spacing_type, max(1.8, 2.8 * scale))
        self._title_lbl.setFont(title_font)

    def _apply_resolution(self, key: str, center: bool = True, persist: bool = True) -> None:
        if key not in RESOLUTION_PRESETS:
            key = "standard"
        self._resolution_key = key
        if persist:
            self.stats_store.data.settings.resolution = key
            self.stats_store.save()

        if self.isFullScreen() or self.isMaximized():
            self.showNormal()

        _label, target_w, target_h = RESOLUTION_PRESETS[key]
        screen = self.screen() if hasattr(self, "screen") and self.screen() is not None else QApplication.primaryScreen()
        if screen is not None:
            avail = screen.availableGeometry()
            # Keep window frame comfortably within current monitor work area.
            w = min(target_w, max(460, avail.width() - 24))
            h = min(target_h, max(640, avail.height() - 48))
            self.resize(w, h)
            if center:
                x = avail.x() + max(0, (avail.width() - w) // 2)
                y = avail.y() + max(0, (avail.height() - h) // 2)
                self.move(x, y)
        else:
            self.resize(target_w, target_h)

        self._update_ui_scale(force=True)

    def _set_resolution(self, key: str) -> None:
        self._apply_resolution(key, center=True, persist=True)
        label, w, h = RESOLUTION_PRESETS[self._resolution_key]
        self.toast.show_message(f"分辨率已切换：{label} {w}×{h}", duration_ms=1400)

    def _toggle_fullscreen(self) -> None:
        if self.isFullScreen():
            self.showNormal()
            self._update_ui_scale(force=True)
            self.toast.show_message("已退出全屏", duration_ms=1100)
        else:
            self.showFullScreen()
            self._update_ui_scale(force=True)
            self.toast.show_message("已进入全屏（按 F11 或 Esc 退出）", duration_ms=1600)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        mods = event.modifiers()
        key = event.key()

        if key == Key_F11:
            self._toggle_fullscreen()
            return
        if key == Key_Escape and self.isFullScreen():
            self._toggle_fullscreen()
            return

        if (mods & ControlModifier) and key == Key_N:
            self.new_free_game()
            return

        if mods & (ControlModifier | AltModifier | MetaModifier):
            super().keyPressEvent(event)
            return

        if key in (Key_Return, Key_Enter):
            self.handle_virtual_key("ENTER")
            return
        if key in (Key_Backspace, Key_Delete):
            self.handle_virtual_key("BACKSPACE")
            return
        if Key_A <= key <= Key_Z:
            letter = chr(ord("A") + (key - Key_A))
            self.handle_virtual_key(letter)
            return

        super().keyPressEvent(event)

    def handle_virtual_key(self, key: str) -> None:
        if self._animating:
            return

        if key == "ENTER":
            if self.game.status != GameStatus.PLAYING:
                if self.game.mode == GameMode.FREE:
                    self.new_free_game()
                return
            self._submit_current_guess()
            return

        if key == "BACKSPACE":
            removed, row, col = self.game.backspace()
            if removed:
                self.board.set_tile(row, col, "", LetterState.EMPTY, pop=False)
            return

        if len(key) == 1 and key.isalpha():
            added, row, col = self.game.add_letter(key)
            if added:
                self.board.set_tile(row, col, key.upper(), LetterState.TYPING, pop=True)

    def _submit_current_guess(self) -> None:
        result = self.game.submit_guess()
        if not result.ok:
            self.board.shake_row(self.game.current_row)
            self.toast.show_message(result.error, duration_ms=1500)
            return

        self._animating = True
        gen = self._session_gen

        def _after_reveal() -> None:
            if gen != self._session_gen:
                return
            self._animating = False
            self.keyboard.update_states(self.game.keyboard_states())
            self._update_status_bar()

            if result.status == GameStatus.WON:
                self.board.play_win_wave(result.row_index)
                self.toast.show_message(result.praise, duration_ms=2200)
                QTimer.singleShot(1150, lambda: self._open_stats_if_same(gen))
            elif result.status == GameStatus.LOST:
                self.toast.show_message(f"正确答案：{self.game.target}", duration_ms=3200)
                QTimer.singleShot(1300, lambda: self._open_stats_if_same(gen))

        self.board.reveal_row(result.row_index, result.states, on_all_done=_after_reveal)

    def _open_stats_if_same(self, gen: int) -> None:
        if gen == self._session_gen:
            self.open_stats()

    def new_free_game(self) -> None:
        self._session_gen += 1
        self._animating = False
        self.game.start_session(GameMode.FREE)
        self._sync_board_from_game()
        self._update_status_bar()
        self.toast.show_message("已开始新的一局", duration_ms=1100)

    def switch_mode(self, mode_val: str) -> None:
        target_mode = GameMode(mode_val)
        if target_mode == self.game.mode and self.game.status == GameStatus.PLAYING:
            return
        self._session_gen += 1
        self._animating = False
        self.game.start_session(target_mode)
        self._sync_board_from_game()
        self._update_status_bar()
        label = (
            f"已切换：每日一词 #{self.game.puzzle_number}"
            if target_mode == GameMode.DAILY
            else "已切换：自由模式"
        )
        self.toast.show_message(label, duration_ms=1300)

    def _toggle_mode_quick(self) -> None:
        next_mode = GameMode.DAILY if self.game.mode == GameMode.FREE else GameMode.FREE
        self.switch_mode(next_mode.value)

    def use_hint(self) -> None:
        if self._animating:
            return
        result = self.game.use_hint()
        if not result.ok:
            self.toast.show_message(result.message, duration_ms=1600)
            self._update_status_bar()
            return
        self.keyboard.update_states(self.game.keyboard_states())
        self._update_status_bar()
        self.toast.show_message(result.message, duration_ms=2400)

    def reveal_answer(self) -> None:
        if self._animating:
            return
        if self.game.mode == GameMode.DAILY:
            self.toast.show_message("每日一词不能查看答案", duration_ms=1700)
            return
        if self.game.status != GameStatus.PLAYING:
            return
        # Require a confirmation so nobody reveals the answer by accident.
        dlg = ConfirmDialog(
            theme=self.theme,
            title="查看答案",
            message="确定要直接查看本局答案吗？\n本局将计为未完成（不计入胜场，并会中断连胜）。",
            confirm_text="查看答案",
            cancel_text="继续猜",
            parent=self,
        )
        if not qt_exec(dlg):
            return
        if not self.game.reveal_answer():
            return
        self._session_gen += 1
        self._animating = False
        self._update_status_bar()
        self.toast.show_message(f"正确答案：{self.game.target}", duration_ms=3200)
        self.open_stats()

    def _toggle_theme_quick(self) -> None:
        self._set_dark_mode(not self._dark_mode)

    def _set_dark_mode(self, enabled: bool) -> None:
        self._dark_mode = enabled
        self.stats_store.data.settings.dark_mode = enabled
        self.stats_store.save()
        self.theme = get_theme(self._dark_mode, self._high_contrast)
        self._apply_theme()
        if self._active_settings_dialog is not None:
            self._active_settings_dialog.refresh_theme(self.theme)

    def _set_high_contrast(self, enabled: bool) -> None:
        self._high_contrast = enabled
        self.stats_store.data.settings.high_contrast = enabled
        self.stats_store.save()
        self.theme = get_theme(self._dark_mode, self._high_contrast)
        self._apply_theme()
        if self._active_settings_dialog is not None:
            self._active_settings_dialog.refresh_theme(self.theme)

    def _set_hard_mode(self, enabled: bool) -> None:
        ok, err = self.game.set_hard_mode(enabled)
        if not ok:
            self.toast.show_message(err, duration_ms=1700)
            if self._active_settings_dialog is not None:
                self._active_settings_dialog.hard_switch.set_checked(self.game.hard_mode, animate=True)
            return
        self._update_status_bar()
        self.toast.show_message("已开启困难模式" if enabled else "已关闭困难模式", duration_ms=1200)

    def open_help(self) -> None:
        dlg = HelpDialog(self.theme, self)
        qt_exec(dlg)

    def open_stats(self) -> None:
        share_text = self.game.build_share_text(self.theme)
        phonetic, meaning = self.game.target_definition()
        dlg = StatsDialog(
            stats=self.stats_store.data,
            theme=self.theme,
            game_status=self.game.status,
            target_word=self.game.target,
            last_win_row=self.game.last_win_row,
            share_text=share_text,
            mode=self.game.mode,
            word_phonetic=phonetic,
            word_meaning=meaning,
            parent=self,
        )
        dlg.new_game_requested.connect(self.new_free_game)
        qt_exec(dlg)

    def open_settings(self) -> None:
        dlg = SettingsDialog(
            theme=self.theme,
            dark_mode=self._dark_mode,
            high_contrast=self._high_contrast,
            hard_mode=self.game.hard_mode,
            can_enable_hard_mode=self.game.can_toggle_hard_mode,
            current_mode=self.game.mode,
            current_resolution=self._resolution_key,
            is_fullscreen=self.isFullScreen(),
            parent=self,
        )
        self._active_settings_dialog = dlg
        dlg.dark_mode_changed.connect(self._set_dark_mode)
        dlg.high_contrast_changed.connect(self._set_high_contrast)
        dlg.hard_mode_changed.connect(self._set_hard_mode)
        dlg.mode_changed.connect(self.switch_mode)
        dlg.resolution_changed.connect(self._set_resolution)
        dlg.fullscreen_requested.connect(self._toggle_fullscreen)
        try:
            qt_exec(dlg)
        finally:
            self._active_settings_dialog = None


def main() -> int:
    enable_high_dpi()
    app = QApplication(sys.argv)
    app.setApplicationName("GHFighter")
    app.setWindowIcon(create_app_icon())
    window = GHFighterWindow()
    window.show()
    return qt_exec(app)


if __name__ == "__main__":
    raise SystemExit(main())
