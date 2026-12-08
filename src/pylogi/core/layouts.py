# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 pyLogi contributors
"""Keyboard layouts for typed text (Linux, where pyLogi injects raw evdev key codes).

``keys(ch, layout)`` answers which physical key presses produce a character on a layout: a list of steps
``(evdev code, shift, altgr)`` (more than one for characters made with a dead key, like ``á`` on Spanish).
The layouts are written as the differences from a US keyboard.  ``detect()`` finds the active layout.
NOT verified on every desktop: the tables follow the XKB layouts ``es``, ``gb``, ``de`` and ``fr``.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess

Step = tuple[int, int, int]                      # evdev code, shift, altgr

_US_LETTERS = dict(zip("QWERTYUIOP", range(16, 26))) | dict(zip("ASDFGHJKL", range(30, 39))) | \
    dict(zip("ZXCVBNM", range(44, 51)))
_SPACE, _ENTER, _TAB = 57, 28, 15


def _rows(*rows: tuple[int, str, str, str]) -> dict[str, Step]:
    """(evdev code, base, shift, altgr) rows -> {char: (code, shift, altgr)}; a blank means no character."""
    out: dict[str, Step] = {}
    for code, base, shift, altgr in rows:
        for ch, mods in ((base, (0, 0)), (shift, (1, 0)), (altgr, (0, 1))):
            if ch.strip():
                out[ch] = (code, *mods)
    return out


_US_ROWS = _rows(
    (2, "1", "!", ""), (3, "2", "@", ""), (4, "3", "#", ""), (5, "4", "$", ""), (6, "5", "%", ""),
    (7, "6", "^", ""), (8, "7", "&", ""), (9, "8", "*", ""), (10, "9", "(", ""), (11, "0", ")", ""),
    (12, "-", "_", ""), (13, "=", "+", ""), (26, "[", "{", ""), (27, "]", "}", ""), (39, ";", ":", ""),
    (40, "'", '"', ""), (41, "`", "~", ""), (43, "\\", "|", ""), (51, ",", "<", ""), (52, ".", ">", ""),
    (53, "/", "?", ""))

# dead keys: the step that starts the accent; the character is then typed by pressing the base letter
_ES = _rows(
    (2, "1", "!", "|"), (3, "2", '"', "@"), (4, "3", "·", "#"), (5, "4", "$", "~"), (6, "5", "%", "€"),
    (7, "6", "&", "¬"), (8, "7", "/", ""), (9, "8", "(", ""), (10, "9", ")", ""), (11, "0", "=", ""),
    (12, "'", "?", "\\"), (13, "¡", "¿", ""), (26, "", "", "["), (27, "+", "*", "]"), (39, "ñ", "Ñ", ""),
    (40, "", "", "{"), (41, "º", "ª", "\\"), (43, "ç", "Ç", "}"), (51, ",", ";", ""), (52, ".", ":", ""),
    (53, "-", "_", ""), (86, "<", ">", ""))
_ES_DEAD = {"`": (26, 0, 0), "^": (26, 1, 0), "´": (40, 0, 0), "¨": (40, 1, 0)}

_GB_OWN = _rows(
    (3, "2", '"', ""), (4, "3", "£", ""), (5, "4", "$", "€"), (40, "'", "@", ""), (41, "`", "¬", ""),
    (43, "#", "~", ""), (86, "\\", "|", ""))
_GB = {ch: step for ch, step in _US_ROWS.items() if step[0] not in {v[0] for v in _GB_OWN.values()}} | _GB_OWN

_DE = _rows(
    (2, "1", "!", ""), (3, "2", '"', "²"), (4, "3", "§", "³"), (5, "4", "$", ""), (6, "5", "%", ""),
    (7, "6", "&", ""), (8, "7", "/", "{"), (9, "8", "(", "["), (10, "9", ")", "]"), (11, "0", "=", "}"),
    (12, "ß", "?", "\\"), (16, "q", "Q", "@"), (18, "e", "E", "€"), (26, "ü", "Ü", ""), (27, "+", "*", "~"),
    (39, "ö", "Ö", ""), (40, "ä", "Ä", ""), (43, "#", "'", ""), (51, ",", ";", ""), (52, ".", ":", ""),
    (53, "-", "_", ""), (86, "<", ">", "|"))
_DE_DEAD = {"´": (13, 0, 0), "`": (13, 1, 0), "^": (41, 0, 0)}

_FR = _rows(
    (2, "&", "1", ""), (3, "é", "2", "~"), (4, '"', "3", "#"), (5, "'", "4", "{"), (6, "(", "5", "["),
    (7, "-", "6", "|"), (8, "è", "7", "`"), (9, "_", "8", "\\"), (10, "ç", "9", "^"), (11, "à", "0", "@"),
    (12, ")", "°", "]"), (13, "=", "+", "}"), (18, "e", "E", "€"), (27, "$", "£", "¤"), (39, "m", "M", ""),
    (40, "ù", "%", ""), (41, "²", "", ""), (43, "*", "µ", ""), (50, ",", "?", ""), (51, ";", ".", ""),
    (52, ":", "/", ""), (53, "!", "§", ""), (86, "<", ">", ""))
_FR_DEAD = {"¨": (26, 1, 0)}

# letters that sit on another key than on a US keyboard: letter -> evdev code
_LETTER_MOVES = {"de": {"Y": 44, "Z": 21}, "fr": {"A": 16, "Q": 30, "Z": 17, "W": 44, "M": 39}}
# vowels that take an accent from a dead key: dead character -> {accent: letters}
_ACCENTED = {
    "es": {"´": "áéíóúÁÉÍÓÚ", "¨": "üÜ"},
    "de": {"´": "áéíóúÁÉÍÓÚ", "`": "àèìòùÀÈÌÒÙ"},
}
_BASE = {c: base for accented, base in (("áàäâ", "a"), ("éèëê", "e"), ("íìïî", "i"), ("óòöô", "o"), ("úùüû", "u"))
         for c in accented}
SUPPORTED = ("us", "es", "gb", "de", "fr")
NAMES = {"us": "US", "es": "Español", "gb": "English (UK)", "de": "Deutsch", "fr": "Français"}


def _table(layout: str) -> dict[str, Step]:
    if layout == "es":
        return _ES
    if layout == "de":
        return _DE
    if layout == "fr":
        return _FR
    if layout == "gb":
        return _GB
    return _US_ROWS


def keys(ch: str, layout: str = "us") -> list[Step] | None:
    """Key presses that type ``ch`` on the layout, or None when it cannot be typed."""
    if ch == " ":
        return [(_SPACE, 0, 0)]
    if ch in ("\n", "\r"):
        return [(_ENTER, 0, 0)]
    if ch == "\t":
        return [(_TAB, 0, 0)]
    layout = layout if layout in SUPPORTED else "us"
    table = _table(layout)
    if ch in table:
        return [table[ch]]
    dead = {"es": _ES_DEAD, "de": _DE_DEAD, "fr": _FR_DEAD}.get(layout, {})
    if ch in dead:                                           # a dead key then space writes the accent itself
        return [dead[ch], (_SPACE, 0, 0)]
    if ch.isascii() and ch.isalpha():
        code = _LETTER_MOVES.get(layout, {}).get(ch.upper(), _US_LETTERS[ch.upper()])
        return [(code, int(ch.isupper()), 0)]
    if ch.isdigit() and ch.isascii():
        return [table[ch]] if ch in table else None
    for accent, letters in _ACCENTED.get(layout, {}).items():
        if ch in letters:
            base = _BASE.get(ch.lower(), ch.lower())
            first = keys(accent, layout)
            second = keys(base.upper() if ch.isupper() else base, layout)
            if first and second:
                return first[:1] + second
    return None


def _from_name(name: str) -> str | None:
    name = (name or "").strip().lower().replace("_", "-")
    if not name:
        return None
    primary = re.split(r"[+(,:\s-]", name)[0]
    if name.startswith(("en-gb", "gb")) or primary == "uk":
        return "gb"
    return primary if primary in SUPPORTED else None


def _run(cmd: list[str]) -> str:
    if not shutil.which(cmd[0]):
        return ""
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def detect() -> str:
    """The active layout id (``us`` when unknown); ``PYLOGI_LAYOUT`` overrides the detection."""
    forced = _from_name(os.environ.get("PYLOGI_LAYOUT", ""))
    if forced:
        return forced
    if os.name == "nt":
        return _detect_windows()
    out = _run(["gsettings", "get", "org.gnome.desktop.input-sources", "mru-sources"]) or \
        _run(["gsettings", "get", "org.gnome.desktop.input-sources", "sources"])
    m = re.search(r"'xkb',\s*'([^']+)'", out)
    if m:
        return _from_name(m.group(1)) or "us"
    m = re.search(r"^layout:\s*(\S+)", _run(["setxkbmap", "-query"]), re.M)
    if m:
        return _from_name(m.group(1).split(",")[0]) or "us"
    m = re.search(r"X11 Layout:\s*(\S+)", _run(["localectl", "status"]))
    if m:
        return _from_name(m.group(1).split(",")[0]) or "us"
    return "us"


def _detect_windows() -> str:                                # pragma: no cover - needs Windows
    return "us"          # Windows is typed with Unicode key events: the layout does not matter
