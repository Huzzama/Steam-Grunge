"""
The theme picker shared by the PimpMySteam apps: presets, a custom accent + background, and a
preview. Same file in Steam Shelf, Steam Curator and Steam Grunge Editor (next to theme.py).

    picker = ThemePicker(lang="es", app_classic=theme.CLASSIC_C)
    picker.changed.connect(...)          # the choice was saved; a restart applies it everywhere

The app's widgets read their colours once, when they are built, so a new theme shows after a
restart; restart_app() reopens the app the way it was started.
"""
from __future__ import annotations

import os
import sys
from typing import Optional

from PySide6.QtCore import QPointF, QProcess, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QApplication, QColorDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QSizePolicy, QVBoxLayout, QWidget)

from . import palette_presets as pp

_TEXT = {
    "en": {"title": "Theme", "presets": "PRESETS", "classic": "Classic", "custom": "CUSTOM", "accent": "Accent",
           "background": "Background", "preview": "PREVIEW", "apply_note":
           "Saved for Steam Shelf, Steam Curator and Grunge Editor. Restart to see it everywhere.",
           "restart": "Restart now", "pick": "Pick a colour"},
    "es": {"title": "Tema", "presets": "PREDEFINIDOS", "classic": "Clásico", "custom": "PERSONALIZADO", "accent": "Acento",
           "background": "Fondo", "preview": "VISTA PREVIA", "apply_note":
           "Guardado para Steam Shelf, Steam Curator y Grunge Editor. Reinicia para verlo en todas.",
           "restart": "Reiniciar ahora", "pick": "Elige un color"},
}


def title(lang: str = "en") -> str:
    return _TEXT.get((lang or "en")[:2], _TEXT["en"])["title"]


def restart_app() -> None:
    """Start the app again the way it was started (AppImage, frozen build or python), then quit."""
    appimage = os.environ.get("APPIMAGE")
    if appimage:
        QProcess.startDetached(appimage, sys.argv[1:])
    elif getattr(sys, "frozen", False):
        QProcess.startDetached(sys.executable, sys.argv[1:])
    else:
        QProcess.startDetached(sys.executable, sys.argv)
    QApplication.quit()


class _Tile(QWidget):
    """A preset: its background with the accent and surface dots, the name, a check when picked.
    A plain widget (not a button) so the app's button styles can't resize it."""
    clicked = Signal()

    def __init__(self, pid: str, name: str, accent: str, bg: str):
        super().__init__()
        self.pid, self.name, self.accent, self.bg = pid, name, accent, bg
        self.picked = False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(54)
        self.setMinimumWidth(104)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setToolTip(name)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit()
        else:
            super().keyPressEvent(e)

    def set_picked(self, on: bool):
        self.picked = on
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        tok = pp.derive(self.accent, self.bg)
        path = QPainterPath()
        path.addRoundedRect(r, 8, 8)
        p.fillPath(path, QColor(tok["surface"]))
        p.setPen(QPen(QColor(tok["accent"] if self.picked else tok["border_strong"]), 2 if self.picked else 1))
        p.drawPath(path)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(tok["accent"]))
        p.drawEllipse(QPointF(r.left() + 16, r.top() + 15), 6.5, 6.5)
        p.setBrush(QColor(tok["surface_3"] if not pp.is_light(self.bg) else tok["bg"]))
        p.setPen(QPen(QColor(tok["border"]), 1))
        p.drawEllipse(QPointF(r.left() + 33, r.top() + 15), 6.5, 6.5)
        if self.picked:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(tok["accent"]))
            c = QPointF(r.right() - 14, r.top() + 14)
            p.drawEllipse(c, 7, 7)
            p.setPen(QPen(QColor(tok["on_accent"]), 1.8))
            p.drawPolyline([c + QPointF(-3.2, 0.2), c + QPointF(-1, 2.4), c + QPointF(3.2, -2.2)])
        f = QFont(self.font())
        f.setPointSizeF(max(8.0, f.pointSizeF() * 0.92))
        p.setFont(f)
        p.setPen(QColor(tok["text"]))
        p.drawText(QRectF(r.left() + 10, r.top() + 28, r.width() - 14, 20),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.name)
        p.end()


class _Swatch(QPushButton):
    def __init__(self):
        super().__init__()
        self.colour = "#000000"
        self.setFixedSize(34, 34)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_colour(self, c: str):
        self.colour = c
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setPen(QPen(QColor(128, 128, 128, 90), 1))
        p.setBrush(QColor(self.colour))
        p.drawRoundedRect(r, 7, 7)
        p.end()


class _Preview(QWidget):
    """A small window in the theme: sidebar, cards with the accent, a player bar."""

    def __init__(self):
        super().__init__()
        self.tok = pp.derive("#60a5fa", "#09090b")
        self.setMinimumHeight(190)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_tokens(self, tok: dict):
        self.tok = tok
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(520, 200)

    def paintEvent(self, _e):
        t = self.tok
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = self.width(), self.height()
        win = QRectF(0.5, 0.5, W - 1, H - 1)
        path = QPainterPath()
        path.addRoundedRect(win, 8, 8)
        p.setClipPath(path)
        p.fillRect(win, QColor(t["bg"]))
        p.fillRect(QRectF(0, 0, W, 12), QColor(t.get("bg_deep", t["bg"])))
        for i in range(3):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(t["text_muted"]))
            p.drawEllipse(QPointF(8 + i * 7, 6), 2, 2)
        side = QRectF(0, 12, W * 0.14, H - 50)
        p.fillRect(side, QColor(t["surface"]))
        p.setBrush(QColor(t["accent"]))
        p.drawRoundedRect(QRectF(side.left() + 9, side.top() + 10, 18, 18), 4, 4)
        p.drawRoundedRect(QRectF(side.left() + 9, side.top() + 38, side.width() - 18, 5), 2, 2)
        p.setBrush(QColor(t["border_strong"]))
        for i in range(2):
            p.drawRoundedRect(QRectF(side.left() + 9, side.top() + 50 + i * 12, side.width() - 22, 4), 2, 2)
        p.setBrush(QColor(t["border"]))
        for i in range(4):
            p.drawRoundedRect(QRectF(side.left() + 9, side.top() + 84 + i * 12, side.width() - 22, 4), 2, 2)
        x0 = side.right() + 12
        p.setBrush(QColor(t["surface_3"]))
        p.drawEllipse(QPointF(x0 + 6, 24), 5, 5)
        p.drawEllipse(QPointF(x0 + 21, 24), 5, 5)
        p.drawRoundedRect(QRectF(x0 + 34, 19, W * 0.22, 10), 5, 5)
        p.setBrush(QColor(t["accent"]))
        p.drawEllipse(QPointF(W - 18, 24), 6, 6)
        p.setBrush(QColor(t["text_2"]))
        p.drawRoundedRect(QRectF(x0, 38, W * 0.15, 7), 3, 3)
        cw = (W - x0 - 12 - 3 * 8) / 4
        for i in range(4):
            cr = QRectF(x0 + i * (cw + 8), 54, cw, H - 54 - 50)
            p.setBrush(QColor(t["surface_2"]))
            p.setPen(QPen(QColor(t["border"]), 1))
            p.drawRoundedRect(cr, 5, 5)
            g = QLinearGradient(cr.topLeft(), cr.bottomRight())
            g.setColorAt(0, QColor(t["accent"]))
            g.setColorAt(1, QColor(t["accent_soft"]))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(g)
            p.drawRoundedRect(QRectF(cr.left() + 7, cr.top() + 7, cr.width() - 14, cr.height() * 0.55), 4, 4)
            p.setBrush(QColor(t["border_strong"]))
            p.drawRoundedRect(QRectF(cr.left() + 7, cr.bottom() - 14, cr.width() * 0.55, 4), 2, 2)
        bar = QRectF(0, H - 38, W, 38)
        p.fillRect(bar, QColor(t["surface"]))
        p.fillRect(QRectF(0, H - 38, W, 2), QColor(t["border"]))
        p.fillRect(QRectF(0, H - 38, W * 0.35, 2), QColor(t["accent"]))
        g = QLinearGradient(QPointF(12, H - 31), QPointF(36, H - 7))
        g.setColorAt(0, QColor(t["accent"]))
        g.setColorAt(1, QColor(t["accent_soft"]))
        p.setBrush(g)
        p.drawRoundedRect(QRectF(12, H - 31, 24, 24), 4, 4)
        p.setBrush(QColor(t["text_2"]))
        p.drawRoundedRect(QRectF(44, H - 25, 50, 4), 2, 2)
        p.setBrush(QColor(t["text_muted"]))
        p.drawRoundedRect(QRectF(44, H - 16, 32, 4), 2, 2)
        p.setBrush(QColor(t["text_dim"]))
        p.drawEllipse(QPointF(W / 2 - 22, H - 19), 3.5, 3.5)
        p.drawEllipse(QPointF(W / 2 + 22, H - 19), 3.5, 3.5)
        p.setBrush(QColor(t["accent"]))
        p.drawEllipse(QPointF(W / 2, H - 19), 9, 9)
        p.setBrush(QColor(t["border_strong"]))
        p.drawRoundedRect(QRectF(W - 64, H - 21, 50, 4), 2, 2)
        p.setClipping(False)
        p.setPen(QPen(QColor(t["border_strong"]), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        p.end()


class ThemePicker(QWidget):
    changed = Signal(str)                 # the saved preset id ("classic", "custom", or a preset)

    def __init__(self, lang: str = "en", app_classic: Optional[tuple[str, str]] = None, parent=None):
        """app_classic: (accent, background) of the app's own colours, for the Classic tile."""
        super().__init__(parent)
        self.tx = _TEXT.get((lang or "en")[:2], _TEXT["en"])
        self.classic = app_classic or ("#60a5fa", "#09090b")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        lay.addWidget(self._eyebrow(self.tx["presets"]))
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(8)
        self.tiles: list[_Tile] = []
        items = [(pp.CLASSIC, self.tx["classic"], *self.classic)] + list(pp.PRESETS)
        for i, (pid, name, acc, bg) in enumerate(items):
            tile = _Tile(pid, name, acc, bg)
            tile.clicked.connect(lambda _=False, t=tile: self._pick(t))
            grid.addWidget(tile, i // 4, i % 4)
            self.tiles.append(tile)
        lay.addLayout(grid)

        lay.addSpacing(6)
        lay.addWidget(self._eyebrow(self.tx["custom"]))
        self.sw_acc, self.ed_acc = self._colour_row(lay, self.tx["accent"])
        self.sw_bg, self.ed_bg = self._colour_row(lay, self.tx["background"])

        lay.addSpacing(6)
        lay.addWidget(self._eyebrow(self.tx["preview"]))
        self.preview = _Preview()
        lay.addWidget(self.preview)

        row = QHBoxLayout()
        self.note = QLabel(self.tx["apply_note"])
        self.note.setWordWrap(True)
        self.note.setProperty("role", "muted")
        self.note.setVisible(False)
        row.addWidget(self.note, 1)
        self.btn_restart = QPushButton(self.tx["restart"])
        self.btn_restart.setProperty("variant", "primary")
        self.btn_restart.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_restart.clicked.connect(restart_app)
        self.btn_restart.setVisible(False)
        row.addWidget(self.btn_restart)
        lay.addLayout(row)

        self._save_timer = QTimer(self, singleShot=True, interval=350, timeout=self._save)
        d = pp.load()
        self.current = d.get("preset", pp.CLASSIC)
        acc, bg = (d.get("accent"), d.get("background")) if self.current != pp.CLASSIC else self.classic
        self._show(acc, bg)
        self._mark()

    # building blocks
    def _eyebrow(self, text: str) -> QLabel:
        l = QLabel(text)
        l.setProperty("role", "eyebrow")
        return l

    def _colour_row(self, lay, name: str):
        row = QHBoxLayout()
        row.setSpacing(10)
        l = QLabel(name)
        l.setMinimumWidth(96)
        row.addWidget(l)
        sw = _Swatch()
        row.addWidget(sw)
        ed = QLineEdit()
        ed.setMaxLength(7)
        ed.setFixedWidth(110)
        ed.editingFinished.connect(self._typed)
        sw.clicked.connect(lambda: self._dialog(sw, ed))
        row.addWidget(ed)
        row.addStretch(1)
        lay.addLayout(row)
        return sw, ed

    # state
    def _show(self, acc: str, bg: str):
        self.acc, self.bg = acc, bg
        self.sw_acc.set_colour(acc)
        self.sw_bg.set_colour(bg)
        self.ed_acc.setText(acc.upper())
        self.ed_bg.setText(bg.upper())
        self.preview.set_tokens(pp.derive(acc, bg))

    def _mark(self):
        for t in self.tiles:
            t.set_picked(t.pid == self.current)

    def _pick(self, tile: _Tile):
        self.current = tile.pid
        self._show(tile.accent, tile.bg)
        self._mark()
        self._save_timer.start()

    def _typed(self):
        a, b = self.ed_acc.text().strip(), self.ed_bg.text().strip()
        if not (pp.valid_hex(a) and pp.valid_hex(b)):
            self._show(self.acc, self.bg)
            return
        a, b = "#" + a.lstrip("#").lower(), "#" + b.lstrip("#").lower()
        if (a, b) == (self.acc, self.bg):
            return
        self.current = next((t.pid for t in self.tiles if (t.accent, t.bg) == (a, b)), "custom")
        self._show(a, b)
        self._mark()
        self._save_timer.start()

    def _dialog(self, sw: _Swatch, ed: QLineEdit):
        c = QColorDialog.getColor(QColor(sw.colour), self, self.tx["pick"])
        if c.isValid():
            ed.setText(c.name())
            self._typed()

    def _save(self):
        if self.current == pp.CLASSIC:
            pp.save(pp.CLASSIC)
        else:
            pp.save(self.current, self.acc, self.bg)
        self.note.setVisible(True)
        self.btn_restart.setVisible(True)
        self.changed.emit(self.current)
