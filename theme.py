"""Color themes and typography tokens for GHFighter GUI."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    name: str
    bg: str
    surface: str
    surface_alt: str
    divider: str
    text: str
    text_muted: str
    tile_empty_bg: str
    tile_empty_border: str
    tile_active_border: str
    tile_text_unrevealed: str
    tile_text_revealed: str
    correct: str
    present: str
    absent: str
    key_bg: str
    key_hover: str
    key_pressed: str
    key_text: str
    key_revealed_text: str
    toast_bg: str
    toast_text: str
    accent: str
    accent_hover: str
    bar_bg: str
    badge_bg: str
    badge_text: str
    correct_emoji: str
    present_emoji: str
    absent_emoji: str


def get_theme(dark: bool = True, high_contrast: bool = False) -> Theme:
    """Return the active Theme dataclass."""
    if dark:
        correct = "#FF7A2F" if high_contrast else "#2E9E6B"
        present = "#4DA6FF" if high_contrast else "#D49B2A"
        absent = "#363D4C"
        accent = "#FF7A2F" if high_contrast else "#2E9E6B"
        accent_hover = "#FF914F" if high_contrast else "#39B57D"
        return Theme(
            name="dark",
            bg="#11141B",
            surface="#181D27",
            surface_alt="#232A38",
            divider="#31394A",
            text="#F4F6FA",
            text_muted="#95A0B5",
            tile_empty_bg="#11141B",
            tile_empty_border="#31394A",
            tile_active_border="#67748E",
            tile_text_unrevealed="#F4F6FA",
            tile_text_revealed="#FFFFFF",
            correct=correct,
            present=present,
            absent=absent,
            key_bg="#5E697F",
            key_hover="#707D96",
            key_pressed="#4D5668",
            key_text="#FFFFFF",
            key_revealed_text="#FFFFFF",
            toast_bg="#F4F6FA",
            toast_text="#11141B",
            accent=accent,
            accent_hover=accent_hover,
            bar_bg="#363D4C",
            badge_bg="#1F2533",
            badge_text="#D6DDEA",
            correct_emoji="🟧" if high_contrast else "🟩",
            present_emoji="🟦" if high_contrast else "🟨",
            absent_emoji="⬛",
        )

    correct = "#EA6A1F" if high_contrast else "#2A9462"
    present = "#2E8BE8" if high_contrast else "#CA8F1D"
    absent = "#6E7686"
    accent = "#EA6A1F" if high_contrast else "#2A9462"
    accent_hover = "#D45C15" if high_contrast else "#237E53"
    return Theme(
        name="light",
        bg="#F7F8FB",
        surface="#FFFFFF",
        surface_alt="#E9EDF3",
        divider="#CFD6E1",
        text="#181D27",
        text_muted="#667084",
        tile_empty_bg="#FFFFFF",
        tile_empty_border="#CFD6E1",
        tile_active_border="#7B8599",
        tile_text_unrevealed="#181D27",
        tile_text_revealed="#FFFFFF",
        correct=correct,
        present=present,
        absent=absent,
        key_bg="#D4DBE6",
        key_hover="#C2CBD9",
        key_pressed="#B0BACB",
        key_text="#181D27",
        key_revealed_text="#FFFFFF",
        toast_bg="#181D27",
        toast_text="#FFFFFF",
        accent=accent,
        accent_hover=accent_hover,
        bar_bg="#6E7686",
        badge_bg="#E9EDF3",
        badge_text="#2D3545",
        correct_emoji="🟧" if high_contrast else "🟩",
        present_emoji="🟦" if high_contrast else "🟨",
        absent_emoji="⬜",
    )
