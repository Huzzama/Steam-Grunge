"""
Colour themes shared by the PimpMySteam apps (Steam Shelf, Steam Curator, Steam Grunge Editor).
The same file lives in each app; the choice is saved once, in a file all three read:

    Linux    $XDG_CONFIG_HOME/PimpMySteam/theme.json   (~/.config/PimpMySteam/theme.json)
    Windows  %APPDATA%\\PimpMySteam\\theme.json
    macOS    ~/Library/Application Support/PimpMySteam/theme.json

A theme is two colours, an accent and a background; every other token (surfaces, borders,
text, the dimmed accent, the semantic colours' backgrounds) is worked out from them, for dark
and light backgrounds alike. "Classic" keeps each app's own original colours.

    apply_saved(C)        in theme.py, right after C is defined (before anything reads it)
    derive(accent, bg)    the full token set for a pair of colours
    load() / save(…)      the shared choice
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Optional

CLASSIC = "classic"

# (id, name, accent, background)
PRESETS = [
    ("violet-night", "Violet Night", "#a855f7", "#130f1a"),
    ("cyberpunk", "Cyberpunk", "#fde047", "#14130a"),
    ("forest", "Forest", "#22c55e", "#0c140f"),
    ("ocean", "Ocean", "#3b82f6", "#0b111c"),
    ("midnight-cyan", "Midnight Cyan", "#22d3ee", "#091316"),
    ("sakura", "Sakura", "#f9a8d4", "#1a1216"),
    ("rose", "Rose", "#f43f5e", "#1a0f12"),
    ("ember", "Ember", "#f97316", "#1a120c"),
    ("copper", "Copper", "#e0915a", "#17120e"),
    ("noir", "Noir", "#ffffff", "#0a0a0a"),
    ("daylight", "Daylight", "#2563eb", "#f1eee6"),
    ("snowfall", "Snowfall", "#0891b2", "#edf2f7"),
    ("paper", "Paper", "#7c3aed", "#f3e8ff"),
    ("meadow", "Meadow", "#16a34a", "#e9efe2"),
    ("blossom", "Blossom", "#e11d48", "#ffe4e6"),
]


# ── colour maths ───────────────────────────────────────────────────────────────

def _rgb(h: str) -> tuple[int, int, int]:
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _hex(c) -> str:
    return "#{:02x}{:02x}{:02x}".format(*(max(0, min(255, round(v))) for v in c))


def valid_hex(h: str) -> bool:
    h = (h or "").strip().lstrip("#")
    return len(h) in (3, 6) and all(c in "0123456789abcdefABCDEF" for c in h)


def mix(a: str, b: str, t: float) -> str:
    """t = 0 → a, t = 1 → b."""
    ra, rb = _rgb(a), _rgb(b)
    return _hex(tuple(x + (y - x) * t for x, y in zip(ra, rb)))


def luminance(h: str) -> float:
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = _rgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def is_light(bg: str) -> bool:
    return luminance(bg) > 0.4


def _readable(fg: str, bg: str, toward: str, need: float) -> str:
    """Move fg toward `toward` until it reads on bg."""
    t = 0.0
    out = fg
    while contrast(out, bg) < need and t < 1:
        t += 0.05
        out = mix(fg, toward, t)
    return out


def derive(accent: str, bg: str) -> dict[str, str]:
    """Every token the apps use, from an accent and a background."""
    accent, bg = _hex(_rgb(accent)), _hex(_rgb(bg))
    if not is_light(bg):
        white, black = "#ffffff", "#000000"
        acc = _readable(accent, bg, white, 3.0)
        sem = {"green": "#4ade80", "gold": "#fbbf24", "red": "#f87171", "pink": "#f472b6",
               "violet": "#a78bfa", "cyan": "#22d3ee", "orange": "#fb923c"}
        t = {
            "bg": bg,
            "bg_deep": mix(bg, black, 0.35),
            "surface": mix(bg, white, 0.025),
            "surface_2": mix(bg, white, 0.045),
            "surface_3": mix(bg, white, 0.07),
            "hover": mix(bg, white, 0.08),
            "border": mix(bg, white, 0.10),
            "border_strong": mix(bg, white, 0.16),
            "text": mix(white, bg, 0.04),
            "text_2": mix(white, bg, 0.22),
            "text_dim": mix(white, bg, 0.45),
            "text_muted": mix(white, bg, 0.62),
            "accent": acc,
            "accent_soft": mix(acc, black, 0.45),
            "accent_bright": mix(acc, white, 0.3),
            "accent_dim": mix(bg, acc, 0.16),
            "on_accent": "#0b0b0e" if luminance(acc) > 0.3 else "#ffffff",
        }
    else:
        ink, white, black = "#18181b", "#ffffff", "#000000"
        acc = _readable(accent, bg, black, 3.0)
        sem = {"green": "#15803d", "gold": "#b45309", "red": "#dc2626", "pink": "#db2777",
               "violet": "#7c3aed", "cyan": "#0e7490", "orange": "#c2410c"}
        t = {
            "bg": bg,
            "bg_deep": mix(bg, black, 0.05),
            "surface": mix(bg, white, 0.55),
            "surface_2": mix(bg, black, 0.03),
            "surface_3": mix(bg, black, 0.06),
            "hover": mix(bg, black, 0.05),
            "border": mix(bg, black, 0.12),
            "border_strong": mix(bg, black, 0.22),
            "text": ink,
            "text_2": mix(ink, bg, 0.25),
            "text_dim": mix(ink, bg, 0.45),
            "text_muted": mix(ink, bg, 0.6),
            "accent": acc,
            "accent_soft": mix(acc, black, 0.2),
            "accent_bright": mix(acc, white, 0.2),
            "accent_dim": mix(bg, acc, 0.14),
            "on_accent": "#ffffff" if luminance(acc) < 0.45 else ink,
        }
    t.update(sem)
    for k in ("green", "gold", "red"):
        t[f"{k}_dim"] = mix(bg, sem[k], 0.15)
    return t


# ── the shared choice ──────────────────────────────────────────────────────────

def config_file() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home())
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "PimpMySteam" / "theme.json"


def load() -> dict:
    """{"preset": id | "classic" | "custom", "accent": "#…", "background": "#…"}"""
    try:
        d = json.loads(config_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"preset": CLASSIC}
    if not isinstance(d, dict):
        return {"preset": CLASSIC}
    if d.get("preset") != CLASSIC and not (valid_hex(d.get("accent", "")) and valid_hex(d.get("background", ""))):
        return {"preset": CLASSIC}
    return d


def save(preset: str, accent: Optional[str] = None, background: Optional[str] = None) -> None:
    f = config_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    data = {"preset": preset}
    if preset != CLASSIC:
        data.update(accent=_hex(_rgb(accent)), background=_hex(_rgb(background)))
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    tmp.replace(f)


def apply_saved(C: dict) -> bool:
    """Overwrite the app's colour tokens in place with the saved theme. True if a theme was
    applied (False: classic, the app keeps its own colours)."""
    d = load()
    if d.get("preset") == CLASSIC:
        return False
    tokens = derive(d["accent"], d["background"])
    for k in list(C):
        if k in tokens:
            C[k] = tokens[k]
    return True
