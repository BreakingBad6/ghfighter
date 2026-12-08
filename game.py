"""Core GHFighter word-guessing engine, dictionary loading, and persistent stats."""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import random
import sys
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from pathlib import Path
from typing import Iterable, Sequence

from theme import Theme


def resource_base_dir() -> Path:
    """Return directory containing bundled read-only data files."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent


def default_stats_path() -> Path:
    """Return persistent writable path for stats.json."""
    if getattr(sys, "frozen", False):
        appdata = os.environ.get("APPDATA") or os.environ.get("LOCALAPPDATA")
        base = Path(appdata) if appdata else Path.home()
        return base / "GHFighter" / "stats.json"
    return Path(__file__).resolve().parent / "stats.json"

WORD_LENGTH = 5
MAX_ATTEMPTS = 6
DAILY_EPOCH = _dt.date(2026, 1, 1)

PRAISE_BY_ATTEMPT = {
    1: "一击必杀！First Strike!",
    2: "神准破译！Ace Shot!",
    3: "干脆利落！Clean Hit!",
    4: "稳扎稳打！Solid Win!",
    5: "顶住压力！Clutch!",
    6: "绝杀过关！Photo Finish!",
}

MAX_HINTS = 2
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


class LetterState(IntEnum):
    EMPTY = 0
    TYPING = 1
    ABSENT = 2
    PRESENT = 3
    CORRECT = 4


class GameStatus(Enum):
    PLAYING = "playing"
    WON = "won"
    LOST = "lost"
    REVEALED = "revealed"


class GameMode(Enum):
    FREE = "free"
    DAILY = "daily"


@dataclass(frozen=True)
class HintResult:
    ok: bool
    kind: str = ""  # "absent" | "present"
    letter: str = ""
    message: str = ""
    hints_used: int = 0


@dataclass(frozen=True)
class SubmitResult:
    ok: bool
    error: str = ""
    row_index: int = -1
    guess: str = ""
    states: list[LetterState] = field(default_factory=list)
    status: GameStatus = GameStatus.PLAYING
    praise: str = ""


def evaluate_guess(guess: str, target: str) -> list[LetterState]:
    """Evaluate a 5-letter guess against target using standard 5-letter rules.

    Two-pass algorithm ensures duplicate letters are scored strictly against
    remaining unmatched counts in the target word.
    """
    g = guess.upper()
    t = target.upper()
    if len(g) != WORD_LENGTH or len(t) != WORD_LENGTH:
        raise ValueError(f"Expected {WORD_LENGTH}-letter words, got {len(g)} and {len(t)}")

    states = [LetterState.ABSENT] * WORD_LENGTH
    remaining: Counter[str] = Counter()

    # Pass 1: exact positional matches.
    for i, (gc, tc) in enumerate(zip(g, t)):
        if gc == tc:
            states[i] = LetterState.CORRECT
        else:
            remaining[tc] += 1

    # Pass 2: letters present in wrong positions, bounded by remaining count.
    for i, gc in enumerate(g):
        if states[i] == LetterState.CORRECT:
            continue
        if remaining[gc] > 0:
            states[i] = LetterState.PRESENT
            remaining[gc] -= 1

    return states


def validate_hard_mode(
    guess: str,
    history: Sequence[tuple[str, Sequence[LetterState]]],
) -> str | None:
    """Validate guess against Hard Mode constraints from previous evaluations.

    Returns an error message string if violated, or None if valid.
    """
    g = guess.upper()
    fixed_positions: dict[int, str] = {}
    min_required: Counter[str] = Counter()

    for prev_word, prev_states in history:
        row_counts: Counter[str] = Counter()
        for idx, (ch, st) in enumerate(zip(prev_word.upper(), prev_states)):
            if st == LetterState.CORRECT:
                fixed_positions[idx] = ch
                row_counts[ch] += 1
            elif st == LetterState.PRESENT:
                row_counts[ch] += 1
        for ch, cnt in row_counts.items():
            if cnt > min_required[ch]:
                min_required[ch] = cnt

    for idx in sorted(fixed_positions):
        expected = fixed_positions[idx]
        if g[idx] != expected:
            return f"困难模式：第 {idx + 1} 个字母必须是 {expected}"

    guess_counts = Counter(g)
    for ch in sorted(min_required):
        needed = min_required[ch]
        if guess_counts[ch] < needed:
            if needed == 1:
                return f"困难模式：猜测必须包含字母 {ch}"
            return f"困难模式：猜测必须包含至少 {needed} 个 {ch}"

    return None


class WordList:
    """Loads curated GHFighter answers and valid guess words."""

    def __init__(self, data_dir: Path | None = None) -> None:
        base = data_dir or (resource_base_dir() / "data")
        answers_path = base / "answers.txt"
        valid_path = base / "valid_guesses.txt"
        defs_path = base / "definitions.json"

        self.answers: list[str] = self._load_words(answers_path)
        valid = self._load_words(valid_path)
        self.valid_guesses: set[str] = set(valid) | set(self.answers)
        self.definitions: dict[str, dict[str, str]] = self._load_definitions(defs_path)
        # All 26 letters ordered by how many answer words contain them (most common first).
        presence: Counter[str] = Counter(ch for word in self.answers for ch in set(word))
        self.common_letters: str = "".join(sorted(ALPHABET, key=lambda c: (-presence[c], c)))
        if not self.answers:
            raise RuntimeError(f"Answer list is empty: {answers_path}")

    @staticmethod
    def _load_definitions(path: Path) -> dict[str, dict[str, str]]:
        if not path.exists():
            return {}
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
        if not isinstance(raw, dict):
            return {}
        out: dict[str, dict[str, str]] = {}
        for k, v in raw.items():
            if isinstance(k, str) and isinstance(v, dict):
                out[k.upper()] = {
                    "p": str(v.get("p", "")).strip(),
                    "t": str(v.get("t", "")).strip(),
                }
        return out

    def get_definition(self, word: str) -> tuple[str, str]:
        """Return (phonetic, chinese_meaning) for word, or ('', '') if unavailable."""
        entry = self.definitions.get(word.upper())
        if not entry:
            return "", ""
        return entry.get("p", ""), entry.get("t", "")

    @staticmethod
    def _load_words(path: Path) -> list[str]:
        words: list[str] = []
        seen: set[str] = set()
        for raw in path.read_text(encoding="utf-8").splitlines():
            w = raw.strip().upper()
            if len(w) == WORD_LENGTH and w.isascii() and w.isalpha() and w not in seen:
                seen.add(w)
                words.append(w)
        return words

    def is_valid_guess(self, word: str) -> bool:
        return word.upper() in self.valid_guesses

    def pick_random(self, exclude: Iterable[str] = ()) -> str:
        excluded = {w.upper() for w in exclude}
        pool = [w for w in self.answers if w not in excluded]
        if not pool:
            pool = self.answers
        return random.choice(pool)

    def daily_word(self, day: _dt.date | None = None) -> tuple[int, str]:
        """Return (puzzle_number, word) deterministically for a calendar day."""
        target_day = day or _dt.date.today()
        puzzle_number = max(1, (target_day - DAILY_EPOCH).days + 1)
        digest = hashlib.sha256(f"ghfighter-daily-{target_day.isoformat()}".encode("utf-8")).digest()
        idx = int.from_bytes(digest[:8], "big") % len(self.answers)
        return puzzle_number, self.answers[idx]


VALID_RESOLUTIONS = ("compact", "standard", "large", "xlarge")


@dataclass
class UserSettings:
    dark_mode: bool = True
    high_contrast: bool = False
    hard_mode: bool = False
    mode: str = GameMode.FREE.value
    resolution: str = "standard"


@dataclass
class StatsData:
    played: int = 0
    won: int = 0
    current_streak: int = 0
    max_streak: int = 0
    distribution: dict[str, int] = field(
        default_factory=lambda: {str(i): 0 for i in range(1, MAX_ATTEMPTS + 1)}
    )
    settings: UserSettings = field(default_factory=UserSettings)
    daily_date: str = ""
    daily_guesses: list[str] = field(default_factory=list)
    daily_recorded: bool = False
    recent_words: list[str] = field(default_factory=list)

    @property
    def win_rate(self) -> int:
        if self.played <= 0:
            return 0
        return round((self.won / self.played) * 100)


class StatsStore:
    """JSON-backed persistence for user statistics, settings, and daily progress."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or default_stats_path()
        self.data = self.load()

    def load(self) -> StatsData:
        if not self.path.exists():
            return StatsData()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return StatsData()

        dist = {str(i): 0 for i in range(1, MAX_ATTEMPTS + 1)}
        raw_dist = raw.get("distribution", {})
        if isinstance(raw_dist, dict):
            for k in dist:
                val = raw_dist.get(k, 0)
                if isinstance(val, int) and val >= 0:
                    dist[k] = val

        raw_settings = raw.get("settings", {}) if isinstance(raw.get("settings"), dict) else {}
        settings = UserSettings(
            dark_mode=bool(raw_settings.get("dark_mode", True)),
            high_contrast=bool(raw_settings.get("high_contrast", False)),
            hard_mode=bool(raw_settings.get("hard_mode", False)),
            mode=(
                raw_settings.get("mode")
                if raw_settings.get("mode") in {GameMode.FREE.value, GameMode.DAILY.value}
                else GameMode.FREE.value
            ),
            resolution=(
                raw_settings.get("resolution")
                if raw_settings.get("resolution") in VALID_RESOLUTIONS
                else "standard"
            ),
        )

        daily_guesses = [
            str(w).upper()
            for w in raw.get("daily_guesses", [])
            if isinstance(w, str) and len(w) == WORD_LENGTH and w.isascii() and w.isalpha()
        ][:MAX_ATTEMPTS]

        recent_words = [
            str(w).upper()
            for w in raw.get("recent_words", [])
            if isinstance(w, str) and len(w) == WORD_LENGTH
        ][-50:]

        return StatsData(
            played=max(0, int(raw.get("played", 0))),
            won=max(0, int(raw.get("won", 0))),
            current_streak=max(0, int(raw.get("current_streak", 0))),
            max_streak=max(0, int(raw.get("max_streak", 0))),
            distribution=dist,
            settings=settings,
            daily_date=str(raw.get("daily_date", "")),
            daily_guesses=daily_guesses,
            daily_recorded=bool(raw.get("daily_recorded", False)),
            recent_words=recent_words,
        )

    def save(self) -> None:
        payload = {
            "played": self.data.played,
            "won": self.data.won,
            "current_streak": self.data.current_streak,
            "max_streak": self.data.max_streak,
            "distribution": self.data.distribution,
            "settings": {
                "dark_mode": self.data.settings.dark_mode,
                "high_contrast": self.data.settings.high_contrast,
                "hard_mode": self.data.settings.hard_mode,
                "mode": self.data.settings.mode,
                "resolution": self.data.settings.resolution,
            },
            "daily_date": self.data.daily_date,
            "daily_guesses": self.data.daily_guesses,
            "daily_recorded": self.data.daily_recorded,
            "recent_words": self.data.recent_words[-50:],
        }
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass

    def record_game(self, won: bool, attempts: int) -> None:
        self.data.played += 1
        if won:
            self.data.won += 1
            self.data.current_streak += 1
            self.data.max_streak = max(self.data.max_streak, self.data.current_streak)
            key = str(attempts)
            if key in self.data.distribution:
                self.data.distribution[key] += 1
        else:
            self.data.current_streak = 0
        self.save()


class GHFighterGame:
    """Stateful GHFighter game session supporting Free Play and Daily Challenge."""

    def __init__(
        self,
        word_list: WordList,
        stats: StatsStore,
        today_fn=None,
    ) -> None:
        self.word_list = word_list
        self.stats = stats
        self._today_fn = today_fn or _dt.date.today

        self.mode: GameMode = GameMode(stats.data.settings.mode)
        self.hard_mode: bool = stats.data.settings.hard_mode
        self.puzzle_number: int | None = None
        self.target: str = ""
        self.guesses: list[str] = []
        self.evaluations: list[list[LetterState]] = []
        self.current_input: str = ""
        self.status: GameStatus = GameStatus.PLAYING
        self.last_win_row: int | None = None
        self.hints_used: int = 0
        self.hint_absent_letters: set[str] = set()
        self.hint_present_letters: set[str] = set()
        self.hint_revealed_answer: bool = False

        self.start_session(self.mode)

    def start_session(self, mode: GameMode, forced_target: str | None = None) -> None:
        self.mode = mode
        self.stats.data.settings.mode = mode.value
        self.guesses = []
        self.evaluations = []
        self.current_input = ""
        self.status = GameStatus.PLAYING
        self.last_win_row = None
        self.hints_used = 0
        self.hint_absent_letters = set()
        self.hint_present_letters = set()
        self.hint_revealed_answer = False

        if mode == GameMode.DAILY:
            today = self._today_fn()
            today_str = today.isoformat()
            puzzle_no, daily_target = self.word_list.daily_word(today)
            self.puzzle_number = puzzle_no
            self.target = forced_target.upper() if forced_target else daily_target

            if self.stats.data.daily_date == today_str and not forced_target:
                for g in self.stats.data.daily_guesses:
                    states = evaluate_guess(g, self.target)
                    self.guesses.append(g)
                    self.evaluations.append(states)
                    if all(st == LetterState.CORRECT for st in states):
                        self.status = GameStatus.WON
                        self.last_win_row = len(self.guesses)
                        break
                if self.status == GameStatus.PLAYING and len(self.guesses) >= MAX_ATTEMPTS:
                    self.status = GameStatus.LOST
            else:
                self.stats.data.daily_date = today_str
                self.stats.data.daily_guesses = []
                self.stats.data.daily_recorded = False
            self.stats.save()
        else:
            self.puzzle_number = None
            if forced_target:
                self.target = forced_target.upper()
            else:
                self.target = self.word_list.pick_random(exclude=self.stats.data.recent_words)
            if self.target not in self.stats.data.recent_words:
                self.stats.data.recent_words.append(self.target)
                self.stats.data.recent_words = self.stats.data.recent_words[-50:]
            self.stats.save()

    @property
    def current_row(self) -> int:
        return len(self.guesses)

    @property
    def can_toggle_hard_mode(self) -> bool:
        """Hard mode can be enabled only at start of a round, or turned off anytime."""
        return len(self.guesses) == 0 or self.status != GameStatus.PLAYING

    def set_hard_mode(self, enabled: bool) -> tuple[bool, str]:
        if enabled and not self.can_toggle_hard_mode:
            return False, "困难模式只能在每局开始前开启"
        self.hard_mode = enabled
        self.stats.data.settings.hard_mode = enabled
        self.stats.save()
        return True, ""

    def add_letter(self, ch: str) -> tuple[bool, int, int]:
        """Append a letter to the current input. Returns (added, row, col)."""
        if self.status != GameStatus.PLAYING:
            return False, -1, -1
        c = ch.upper()
        if len(c) != 1 or not (c.isascii() and c.isalpha()):
            return False, -1, -1
        if len(self.current_input) >= WORD_LENGTH:
            return False, -1, -1
        col = len(self.current_input)
        self.current_input += c
        return True, self.current_row, col

    def backspace(self) -> tuple[bool, int, int]:
        """Delete last character of current input. Returns (removed, row, col)."""
        if self.status != GameStatus.PLAYING or not self.current_input:
            return False, -1, -1
        self.current_input = self.current_input[:-1]
        return True, self.current_row, len(self.current_input)

    def submit_guess(self) -> SubmitResult:
        if self.status != GameStatus.PLAYING:
            return SubmitResult(ok=False, error="本局已结束")

        if len(self.current_input) < WORD_LENGTH:
            return SubmitResult(ok=False, error="字母不足 5 个")

        guess = self.current_input.upper()
        if not self.word_list.is_valid_guess(guess):
            return SubmitResult(ok=False, error="词库中未找到该单词")

        if self.hard_mode and self.guesses:
            err = validate_hard_mode(guess, list(zip(self.guesses, self.evaluations)))
            if err:
                return SubmitResult(ok=False, error=err)

        row_idx = self.current_row
        states = evaluate_guess(guess, self.target)
        self.guesses.append(guess)
        self.evaluations.append(states)
        self.current_input = ""

        praise = ""
        if all(st == LetterState.CORRECT for st in states):
            self.status = GameStatus.WON
            self.last_win_row = len(self.guesses)
            praise = PRAISE_BY_ATTEMPT.get(len(self.guesses), "漂亮！")
            self._finish_and_record(won=True)
        elif len(self.guesses) >= MAX_ATTEMPTS:
            self.status = GameStatus.LOST
            self._finish_and_record(won=False)
        else:
            if self.mode == GameMode.DAILY:
                self.stats.data.daily_guesses = list(self.guesses)
                self.stats.save()

        return SubmitResult(
            ok=True,
            row_index=row_idx,
            guess=guess,
            states=states,
            status=self.status,
            praise=praise,
        )

    def _finish_and_record(self, won: bool) -> None:
        if self.mode == GameMode.DAILY:
            self.stats.data.daily_guesses = list(self.guesses)
            if not self.stats.data.daily_recorded:
                self.stats.data.daily_recorded = True
                self.stats.record_game(won=won, attempts=len(self.guesses))
            else:
                self.stats.save()
        else:
            self.stats.record_game(won=won, attempts=len(self.guesses))

    def keyboard_states(self) -> dict[str, LetterState]:
        """Compute highest-priority state for each guessed letter."""
        states: dict[str, LetterState] = {}
        for guess, eval_row in zip(self.guesses, self.evaluations):
            for ch, st in zip(guess, eval_row):
                prev = states.get(ch, LetterState.EMPTY)
                if st > prev:
                    states[ch] = st
        for ch in self.hint_absent_letters:
            states[ch] = LetterState.ABSENT
        for ch in self.hint_present_letters:
            if states.get(ch, LetterState.EMPTY) < LetterState.PRESENT:
                states[ch] = LetterState.PRESENT
        return states

    @property
    def hints_remaining(self) -> int:
        if self.mode == GameMode.DAILY or self.status != GameStatus.PLAYING:
            return 0
        return MAX_HINTS - self.hints_used

    def use_hint(self) -> HintResult:
        """Use one of two hints: 1st excludes an absent letter, 2nd reveals a present letter.

        A hint is only consumed when it actually tells the player something new.
        """
        if self.mode == GameMode.DAILY:
            return HintResult(ok=False, message="每日一词不能使用提示")
        if self.status != GameStatus.PLAYING:
            return HintResult(ok=False, message="本局已结束")
        if self.hints_used >= MAX_HINTS:
            return HintResult(ok=False, message="本局提示已用完")

        step = self.hints_used + 1
        known = self.keyboard_states()

        if self.hints_used == 0:
            # Hint 1: rule out a letter the answer does not contain. Prefer the most common
            # unguessed letters, since eliminating those narrows the word list the most.
            candidates = [
                ch
                for ch in self.word_list.common_letters
                if ch not in self.target and ch not in known
            ]
            if candidates:
                letter = random.choice(candidates[:3])
                self.hint_absent_letters.add(letter)
                self.hints_used = 1
                return HintResult(
                    ok=True,
                    kind="absent",
                    letter=letter,
                    message=f"提示 1/{MAX_HINTS}：答案中不含字母 {letter}",
                    hints_used=1,
                )
            # No unknown letter can be ruled out: skip straight to hint 2 with this use.

        # Hint 2: reveal a letter the answer does contain, without revealing its position.
        # Letters the player has already found (green/yellow) give nothing away, so skip them.
        candidates = [ch for ch in self.target if ch not in known]
        if not candidates:
            return HintResult(ok=False, message="答案中的字母都已被你锁定，无需提示")
        letter = random.choice(candidates)
        self.hint_present_letters.add(letter)
        self.hints_used = step
        return HintResult(
            ok=True,
            kind="present",
            letter=letter,
            message=f"提示 {step}/{MAX_HINTS}：答案中包含字母 {letter}（位置未知）",
            hints_used=step,
        )

    def reveal_answer(self) -> bool:
        """Give up and reveal the answer. Counts as a loss (not a win). Free mode only."""
        if self.mode == GameMode.DAILY:
            return False
        if self.status != GameStatus.PLAYING:
            return False
        self.status = GameStatus.REVEALED
        self.hint_revealed_answer = True
        self._finish_and_record(won=False)
        return True

    def target_definition(self) -> tuple[str, str]:
        """Return (phonetic, chinese_meaning) for the current round's target word."""
        return self.word_list.get_definition(self.target)

    def build_share_text(self, theme: Theme) -> str:
        """Build classic emoji grid summary for copying/sharing."""
        attempts_str = str(len(self.guesses)) if self.status == GameStatus.WON else "X"
        marks = ""
        if self.hard_mode:
            marks += "*"
        if self.hints_used > 0:
            marks += f" 💡{self.hints_used}"
        if self.hint_revealed_answer:
            marks += " 👁"
        if self.mode == GameMode.DAILY and self.puzzle_number is not None:
            header = f"GHFighter #{self.puzzle_number} {attempts_str}/{MAX_ATTEMPTS}{marks}"
        else:
            header = f"GHFighter Free {attempts_str}/{MAX_ATTEMPTS}{marks}"

        lines = [header, ""]
        for eval_row in self.evaluations:
            line = "".join(
                theme.correct_emoji
                if st == LetterState.CORRECT
                else theme.present_emoji
                if st == LetterState.PRESENT
                else theme.absent_emoji
                for st in eval_row
            )
            lines.append(line)
        return "\n".join(lines)
