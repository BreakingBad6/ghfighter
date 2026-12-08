"""Unit and offscreen GUI tests for GHFighter."""

from __future__ import annotations

import datetime as dt
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from game import (
    ALPHABET,
    GHFighterGame,
    GameMode,
    GameStatus,
    LetterState,
    StatsStore,
    WordList,
    evaluate_guess,
    validate_hard_mode,
)
from theme import get_theme


class TestGHFighterEngine(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.stats_path = Path(self.tmp.name) / "stats.json"
        self.word_list = WordList()
        self.stats = StatsStore(self.stats_path)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_evaluate_duplicate_letters(self) -> None:
        # ROBOT vs FLOOR: F(A), L(A), O(P), O(C), R(P)
        self.assertEqual(
            evaluate_guess("FLOOR", "ROBOT"),
            [
                LetterState.ABSENT,
                LetterState.ABSENT,
                LetterState.PRESENT,
                LetterState.CORRECT,
                LetterState.PRESENT,
            ],
        )
        # APPLE vs PAPAL: P(P), A(P), P(C), A(A), L(P)
        self.assertEqual(
            evaluate_guess("PAPAL", "APPLE"),
            [
                LetterState.PRESENT,
                LetterState.PRESENT,
                LetterState.CORRECT,
                LetterState.ABSENT,
                LetterState.PRESENT,
            ],
        )
        # SPEED vs EERIE: E(P), E(P), R(A), I(A), E(A)
        self.assertEqual(
            evaluate_guess("EERIE", "SPEED"),
            [
                LetterState.PRESENT,
                LetterState.PRESENT,
                LetterState.ABSENT,
                LetterState.ABSENT,
                LetterState.ABSENT,
            ],
        )
        # Exact match
        self.assertEqual(
            evaluate_guess("CRANE", "CRANE"),
            [LetterState.CORRECT] * 5,
        )

    def test_hard_mode_validation(self) -> None:
        history = [
            ("CRANE", evaluate_guess("CRANE", "TRACE")),
        ]
        # C(P), R(C), A(C), N(A), E(C)
        self.assertIsNotNone(validate_hard_mode("SLATE", history))  # missing R at pos 2
        self.assertIsNotNone(validate_hard_mode("BRAVE", history))  # missing C
        self.assertIsNone(validate_hard_mode("GRACE", history))     # has R,A,E fixed + C included

        # Duplicate required count in hard mode
        dup_history = [("SPEED", evaluate_guess("SPEED", "GEESE"))]
        # S(P), P(A), E(C), E(P), D(A) -> requires pos 3 == E, at least 2 E's, at least 1 S
        self.assertIsNotNone(validate_hard_mode("STEAL", dup_history))  # only 1 E
        self.assertIsNone(validate_hard_mode("SEEMS", dup_history))     # pos 3 == E, 2 E's, >=1 S

    def test_game_win_loss_and_stats(self) -> None:
        game = GHFighterGame(self.word_list, self.stats)
        game.start_session(GameMode.FREE, forced_target="CRANE")

        # Short word rejected
        for ch in "CRA":
            game.add_letter(ch)
        res = game.submit_guess()
        self.assertFalse(res.ok)

        # Unknown word rejected
        for ch in "ZZ":
            game.add_letter(ch)
        res = game.submit_guess()
        self.assertFalse(res.ok)

        # Backspace and submit valid wrong guess
        for _ in range(5):
            game.backspace()
        for ch in "SLATE":
            game.add_letter(ch)
        res = game.submit_guess()
        self.assertTrue(res.ok)
        self.assertEqual(res.status, GameStatus.PLAYING)

        # Keyboard priority check: A, E are CORRECT; S, L, T are ABSENT
        kb = game.keyboard_states()
        self.assertEqual(kb["A"], LetterState.CORRECT)
        self.assertEqual(kb["E"], LetterState.CORRECT)
        self.assertEqual(kb["S"], LetterState.ABSENT)

        # Win on attempt 2
        for ch in "CRANE":
            game.add_letter(ch)
        res = game.submit_guess()
        self.assertTrue(res.ok)
        self.assertEqual(res.status, GameStatus.WON)
        self.assertEqual(self.stats.data.played, 1)
        self.assertEqual(self.stats.data.won, 1)
        self.assertEqual(self.stats.data.current_streak, 1)
        self.assertEqual(self.stats.data.distribution["2"], 1)

        share = game.build_share_text(get_theme(dark=True, high_contrast=False))
        self.assertIn("GHFighter", share)
        self.assertIn("2/6", share)
        self.assertIn("🟩🟩🟩🟩🟩", share)

    def test_daily_determinism_and_persistence(self) -> None:
        fixed_day = dt.date(2026, 12, 8)
        n1, w1 = self.word_list.daily_word(fixed_day)
        n2, w2 = self.word_list.daily_word(fixed_day)
        self.assertEqual((n1, w1), (n2, w2))

        game = GHFighterGame(self.word_list, self.stats, today_fn=lambda: fixed_day)
        game.start_session(GameMode.DAILY)
        for ch in "SLATE":
            game.add_letter(ch)
        res = game.submit_guess()
        self.assertTrue(res.ok)

        # Reload store and game on same day -> previous guess is restored
        reloaded_stats = StatsStore(self.stats_path)
        reloaded_game = GHFighterGame(self.word_list, reloaded_stats, today_fn=lambda: fixed_day)
        self.assertEqual(reloaded_game.mode, GameMode.DAILY)
        self.assertEqual(reloaded_game.guesses, ["SLATE"])

    def test_all_answers_have_definitions(self) -> None:
        self.assertEqual(len(self.word_list.answers), 1920)
        for w in self.word_list.answers:
            _phon, meaning = self.word_list.get_definition(w)
            self.assertTrue(bool(meaning), f"Missing definition for answer word: {w}")
        phon, meaning = self.word_list.get_definition("CRANE")
        self.assertTrue(bool(phon))
        self.assertIn("鹤", meaning)

    def test_duplicate_letter_examples(self) -> None:
        def marks(guess: str, target: str) -> str:
            symbol = {LetterState.ABSENT: ".", LetterState.PRESENT: "y", LetterState.CORRECT: "g"}
            return "".join(symbol[s] for s in evaluate_guess(guess, target))

        # Answer with a single N not at position 3/4: the first N is yellow, the spare one grey.
        # This is the example quoted in the Help dialog.
        self.assertEqual(marks("SUNNY", "NOISE"), "y.y..")
        # Greens are decided first, so a green N "uses up" the answer's only N.
        self.assertEqual(marks("SUNNY", "CRANE"), "...g.")
        # Two Ns in the answer -> both Ns in the guess light up.
        self.assertEqual(marks("SUNNY", "NYLON"), "..yyy")

        # SHUSH contains two S and two H.
        self.assertEqual(marks("SASSY", "SHUSH"), "g..g.")
        self.assertEqual(marks("ASHES", "SHUSH"), ".yy.y")
        self.assertEqual(marks("SLOSH", "SHUSH"), "g..gg")

    def test_hint_flow_free_mode(self) -> None:
        game = GHFighterGame(self.word_list, self.stats)
        game.start_session(GameMode.FREE, forced_target="CRANE")
        self.assertEqual(game.hints_remaining, 2)

        h1 = game.use_hint()
        self.assertTrue(h1.ok)
        self.assertEqual((h1.kind, h1.hints_used), ("absent", 1))
        self.assertNotIn(h1.letter, game.target)
        self.assertEqual(game.keyboard_states()[h1.letter], LetterState.ABSENT)
        self.assertEqual(game.hints_remaining, 1)

        h2 = game.use_hint()
        self.assertTrue(h2.ok)
        self.assertEqual((h2.kind, h2.hints_used), ("present", 2))
        self.assertIn(h2.letter, game.target)
        self.assertEqual(game.keyboard_states()[h2.letter], LetterState.PRESENT)
        self.assertEqual(game.hints_remaining, 0)

        h3 = game.use_hint()
        self.assertFalse(h3.ok)
        self.assertEqual(game.hints_used, 2)

        # A new round resets the hint budget and the hint-revealed letters.
        game.start_session(GameMode.FREE, forced_target="CRANE")
        self.assertEqual(game.hints_remaining, 2)
        self.assertNotIn(h2.letter, game.keyboard_states())

    def test_hints_skip_letters_already_known(self) -> None:
        game = GHFighterGame(self.word_list, self.stats)
        game.start_session(GameMode.FREE, forced_target="CRANE")
        for ch in "SLATE":
            game.add_letter(ch)
        self.assertTrue(game.submit_guess().ok)  # A, E green; S, L, T grey

        h1 = game.use_hint()
        self.assertEqual(h1.kind, "absent")
        self.assertNotIn(h1.letter, "SLATE" + game.target)
        h2 = game.use_hint()
        self.assertEqual(h2.kind, "present")
        self.assertIn(h2.letter, "CRN")

    def test_hint_not_wasted_when_nothing_new_to_tell(self) -> None:
        game = GHFighterGame(self.word_list, self.stats)
        game.start_session(GameMode.FREE, forced_target="CRANE")

        # Every answer letter already known: the "present" hint has nothing to add.
        game.hints_used = 1
        game.hint_present_letters = set(game.target)
        res = game.use_hint()
        self.assertFalse(res.ok)
        self.assertEqual(game.hints_used, 1)
        self.assertEqual(game.hints_remaining, 1)

        # No absent letter left to rule out: skip to the "present" hint, counted as hint 1.
        game.hints_used = 0
        game.hint_present_letters = set()
        game.hint_absent_letters = set(ALPHABET) - set(game.target)
        res = game.use_hint()
        self.assertTrue(res.ok)
        self.assertEqual((res.kind, res.hints_used), ("present", 1))
        self.assertEqual(game.hints_remaining, 1)

    def test_daily_blocks_hints_and_reveal(self) -> None:
        fixed_day = dt.date(2026, 12, 8)
        game = GHFighterGame(self.word_list, self.stats, today_fn=lambda: fixed_day)
        game.start_session(GameMode.DAILY)

        res = game.use_hint()
        self.assertFalse(res.ok)
        self.assertEqual(game.hints_used, 0)
        self.assertFalse(game.reveal_answer())
        self.assertEqual(game.status, GameStatus.PLAYING)
        self.assertEqual(self.stats.data.played, 0)

    def test_reveal_answer_counts_as_unsolved(self) -> None:
        game = GHFighterGame(self.word_list, self.stats)
        game.start_session(GameMode.FREE, forced_target="CRANE")
        self.stats.data.current_streak = 3

        self.assertTrue(game.reveal_answer())
        self.assertEqual(game.status, GameStatus.REVEALED)
        self.assertEqual((self.stats.data.played, self.stats.data.won), (1, 0))
        self.assertEqual(self.stats.data.current_streak, 0)
        self.assertEqual(self.stats.data.distribution, {str(i): 0 for i in range(1, 7)})

        # The round is over: no second reveal, no more typing, no hints.
        self.assertFalse(game.reveal_answer())
        self.assertFalse(game.add_letter("A")[0])
        self.assertFalse(game.use_hint().ok)

        share = game.build_share_text(get_theme())
        self.assertIn("GHFighter", share)
        self.assertIn("X/6", share)
        self.assertIn("👁", share)


class TestOffscreenGUI(unittest.TestCase):
    def test_gui_flow_and_dialogs(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from main import GHFighterWindow, create_app_icon
        from qt_compat import QApplication
        from widgets import HelpDialog, SettingsDialog, StatsDialog

        app = QApplication.instance() or QApplication([])
        self.assertFalse(create_app_icon().isNull())
        self.assertTrue((ROOT / "ghfighter.ico").exists())

        with tempfile.TemporaryDirectory() as tmp:
            stats = StatsStore(Path(tmp) / "stats.json")
            win = GHFighterWindow(word_list=WordList(), stats_store=stats)
            self.assertEqual(win.windowTitle(), "GHFighter")
            self.assertEqual(win._title_lbl.text(), "GHFIGHTER")

            win.game.start_session(GameMode.FREE, forced_target="CRANE")
            win._sync_board_from_game()
            win.show()
            app.processEvents()

            # Hint button: two hints in free mode, then it is disabled.
            self.assertEqual(win._hint_btn.text(), "提示 (2)")
            self.assertTrue(win._hint_btn.isEnabled())
            win.use_hint()
            self.assertEqual(win.game.hints_used, 1)
            self.assertEqual(win._hint_btn.text(), "提示 (1)")
            win.use_hint()
            self.assertEqual(win.game.hints_used, 2)
            self.assertEqual(win._hint_btn.text(), "提示 (0)")
            self.assertFalse(win._hint_btn.isEnabled())

            # Type SLATE via virtual key handler
            for ch in "SLATE":
                win.handle_virtual_key(ch)
            self.assertEqual(win.game.current_input, "SLATE")

            win.handle_virtual_key("BACKSPACE")
            self.assertEqual(win.game.current_input, "SLAT")
            win.handle_virtual_key("E")
            win.handle_virtual_key("ENTER")
            app.processEvents()
            self.assertEqual(len(win.game.guesses), 1)

            # Toggle themes and resolutions without errors
            win._set_dark_mode(False)
            win._set_high_contrast(True)
            win._set_dark_mode(True)
            win._set_high_contrast(False)
            for res_key in ("compact", "standard", "large", "xlarge"):
                win._set_resolution(res_key)
                self.assertEqual(stats.data.settings.resolution, res_key)
            app.processEvents()

            # Instantiate dialogs to verify layout and painting
            help_dlg = HelpDialog(win.theme, win)
            help_dlg.show()
            stats_dlg = StatsDialog(
                stats=stats.data,
                theme=win.theme,
                game_status=win.game.status,
                target_word=win.game.target,
                last_win_row=win.game.last_win_row,
                share_text=win.game.build_share_text(win.theme),
                mode=win.game.mode,
                parent=win,
            )
            stats_dlg.show()
            settings_dlg = SettingsDialog(
                theme=win.theme,
                dark_mode=True,
                high_contrast=False,
                hard_mode=False,
                can_enable_hard_mode=False,
                current_mode=win.game.mode,
                parent=win,
            )
            settings_dlg.show()
            app.processEvents()

            help_dlg.close()
            stats_dlg.close()
            settings_dlg.close()

            # Daily mode: hint/reveal stay visible but are disabled.
            win._animating = False
            win.switch_mode(GameMode.DAILY.value)
            win._update_status_bar()
            self.assertFalse(win._hint_btn.isHidden())
            self.assertFalse(win._hint_btn.isEnabled())
            self.assertFalse(win._reveal_btn.isEnabled())

            # Revealing the answer ends the round and removes both buttons.
            win.switch_mode(GameMode.FREE.value)
            self.assertTrue(win.game.reveal_answer())
            win._update_status_bar()
            self.assertEqual(win.game.status, GameStatus.REVEALED)
            self.assertTrue(win._hint_btn.isHidden())
            self.assertTrue(win._reveal_btn.isHidden())
            self.assertFalse(win._again_btn.isHidden())
            revealed_dlg = StatsDialog(
                stats=stats.data,
                theme=win.theme,
                game_status=win.game.status,
                target_word=win.game.target,
                last_win_row=win.game.last_win_row,
                share_text=win.game.build_share_text(win.theme),
                mode=win.game.mode,
                parent=win,
            )
            revealed_dlg.show()
            app.processEvents()
            revealed_dlg.close()
            win.close()

    def test_reveal_answer_asks_for_confirmation(self) -> None:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from main import GHFighterWindow
        from qt_compat import QApplication, QTimer
        from widgets import ConfirmDialog, StatsDialog

        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as tmp:
            stats = StatsStore(Path(tmp) / "stats.json")
            win = GHFighterWindow(word_list=WordList(), stats_store=stats)
            win.game.start_session(GameMode.FREE, forced_target="CRANE")
            win.show()

            def decline() -> None:
                dlg = app.activeModalWidget()
                self.assertIsInstance(dlg, ConfirmDialog)
                dlg.cancel_btn.click()

            QTimer.singleShot(80, decline)
            win.reveal_answer()
            self.assertEqual(win.game.status, GameStatus.PLAYING)
            self.assertEqual(stats.data.played, 0)

            def confirm_then_close_stats() -> None:
                dlg = app.activeModalWidget()
                self.assertIsInstance(dlg, ConfirmDialog)
                dlg.confirm_btn.click()
                QTimer.singleShot(80, close_stats)

            def close_stats() -> None:
                dlg = app.activeModalWidget()
                self.assertIsInstance(dlg, StatsDialog)
                dlg.accept()

            QTimer.singleShot(80, confirm_then_close_stats)
            win.reveal_answer()
            self.assertEqual(win.game.status, GameStatus.REVEALED)
            self.assertEqual((stats.data.played, stats.data.won), (1, 0))
            win.close()


if __name__ == "__main__":
    unittest.main()
