"""
The theme picker shared by the PimpMySteam apps: presets, a custom accent + background, and a
preview. Same file in Steam Shelf, Steam Curator and Steam Grunge Editor (next to theme.py).

    picker = ThemePicker(lang="es", app_classic=theme.CLASSIC_C, skeleton="shelf")   # or "curator", "grunge"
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
    # Close the dialog the picker sits in first, then quit from the main loop on the next turn:
    # quitting from inside a modal exec() unwinds the dialog half-built (crash on Grunge).
    w = QApplication.activeModalWidget()
    if w is not None:
        w.close()
    QTimer.singleShot(0, QApplication.quit)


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
    """A small, wordless skeleton of the host app in the theme: Steam Shelf's shelf of discs,
    Steam Curator's wishlist or Steam Grunge Editor's editor. skeleton: "shelf" | "curator" | "grunge"."""

    def __init__(self, skeleton: str = "shelf"):
        super().__init__()
        self.skeleton = skeleton if skeleton in ("shelf", "curator", "grunge") else "shelf"
        self.tok = pp.derive("#60a5fa", "#09090b")
        self.setMinimumHeight(230)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_tokens(self, tok: dict):
        self.tok = tok
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(560, 236)

    # ── drawing helpers ───────────────────────────────────────────────────────
    def _box(self, p, r, fill, border=None, radius=4.0, width=1.0):
        p.setBrush(QColor(fill) if fill else Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(border), width) if border else Qt.PenStyle.NoPen)
        p.drawRoundedRect(r, radius, radius)

    def _bar(self, p, x, y, w, h, colour):
        """A line of text, as a rounded bar."""
        self._box(p, QRectF(x, y, w, h), colour, radius=h / 2)

    def _art(self, p, r, i, radius=3.0):
        """Placeholder game art: one of a few muted colours mixed from the theme."""
        t = self.tok
        keys = ("accent", "violet", "cyan", "orange", "pink", "green", "gold")
        top = pp.mix(t["bg"], t[keys[i % len(keys)]], 0.70 if i % len(keys) == 0 else 0.48)
        bot = pp.mix(t["bg"], top, 0.35)
        g = QLinearGradient(r.topLeft(), r.bottomRight())
        g.setColorAt(0, QColor(top))
        g.setColorAt(1, QColor(bot))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawRoundedRect(r, radius, radius)
        # a title / logo smudge across the art
        p.setBrush(QColor(pp.mix(top, t["text"], 0.45)))
        p.drawRoundedRect(QRectF(r.left() + r.width() * 0.18, r.top() + r.height() * 0.62,
                                 r.width() * 0.64, max(2.5, r.height() * 0.07)), 2, 2)

    def _button(self, p, r, label_w=None):
        t = self.tok
        self._box(p, r, t["accent"], radius=r.height() * 0.28)
        lw = label_w or r.width() * 0.6
        self._bar(p, r.center().x() - lw / 2, r.center().y() - 2, lw, 4, t["on_accent"])

    def _slider(self, p, x, y, w, frac):
        t = self.tok
        self._box(p, QRectF(x, y - 1, w, 2), t["border_strong"], radius=1)
        self._box(p, QRectF(x, y - 1, w * frac, 2), t["accent"], radius=1)
        self._box(p, QRectF(x + w * frac - 3.5, y - 3.5, 7, 7), t["accent"], radius=1.5)

    # ── the three apps ────────────────────────────────────────────────────────
    def _shelf(self, p, W, H):
        t = self.tok
        m = 16
        self._bar(p, m, 13, 58, 3, t["text_muted"])                     # PIMPMYSTEAM // EDICIÓN FÍSICA
        self._box(p, QRectF(m, 21, 64, 13), t["text"], radius=2)         # STEAM SHELF
        seg = QRectF(W * 0.28, 14, W * 0.26, 20)                         # Estante | Biblioteca | Arte
        self._box(p, seg, t["surface"], t["border"], radius=6)
        sw = (seg.width() - 6) / 3
        self._box(p, QRectF(seg.left() + 3, seg.top() + 3, sw, seg.height() - 6), t["surface_3"], radius=4)
        for i in range(3):
            self._bar(p, seg.left() + 3 + i * sw + sw * 0.22, seg.center().y() - 2, sw * 0.56, 4,
                      t["text"] if i == 0 else t["text_dim"])
        self._bar(p, W - 158, 22, 50, 4, t["text_2"])                    # Modo juego
        p.setPen(QPen(QColor(t["text_2"]), 1.3))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(W - 94, 24), 4.5, 4.5)                     # settings
        self._button(p, QRectF(W - m - 66, 14, 66, 20))                  # + Nuevo disco

        cw, gap = 66, 10                                                 # disc cards
        n = max(1, int((W - 2 * m + gap) // (cw + gap)))
        x0 = m + (W - 2 * m - (n * cw + (n - 1) * gap)) / 2
        y0, ch = 48, H - 48 - 30
        for i in range(n):
            r = QRectF(x0 + i * (cw + gap), y0, cw, ch)
            self._box(p, r, t["surface"], t["border"], radius=6)
            cover = QRectF(r.left() + 5, r.top() + 5, r.width() - 10, min((r.width() - 10) * 1.5, ch - 44))
            self._art(p, cover, i)
            y = cover.bottom() + 6
            self._bar(p, r.left() + 5, y, 18, 2.5, t["text_muted"])     # STEAM
            self._bar(p, r.left() + 5, y + 6, r.width() * 0.7, 4, t["text"])
            burned = i % 3 != 2
            pill = QRectF(r.left() + 5, y + 15, 26, 9)
            self._box(p, pill, t["green_dim"] if burned else t["surface_3"], radius=4.5)
            self._bar(p, pill.left() + 5, pill.center().y() - 1.25, 16, 2.5,
                      t["green"] if burned else t["text_dim"])
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(t["text_dim"]))
            for k in range(3):
                p.drawEllipse(QPointF(r.right() - 16 + k * 4, pill.center().y()), 1, 1)
        pill = QRectF(m, H - 20, 40, 10)                                 # MODO GRABACIÓN · drive
        self._box(p, pill, t["gold_dim"], radius=2)
        self._bar(p, pill.left() + 5, pill.center().y() - 1.5, 30, 3, t["gold"])
        self._bar(p, pill.right() + 8, pill.center().y() - 1.5, 90, 3, t["text_muted"])

    def _curator(self, p, W, H):
        t = self.tok
        sw = W * 0.19                                                     # sidebar
        p.fillRect(QRectF(0, 0, sw, H), QColor(t["surface"]))
        p.fillRect(QRectF(sw, 0, 1, H), QColor(t["border"]))
        self._box(p, QRectF(12, 13, sw * 0.68, 11), t["text"], radius=2)  # STEAM CURATOR
        self._bar(p, 12, 29, sw * 0.4, 2.5, t["text_muted"])
        self._bar(p, 12, 42, sw * 0.5, 2.5, t["text_muted"])               # COLLECTION
        sel = QRectF(8, 49, sw - 16, 15)
        self._box(p, sel, t["accent_dim"], radius=4)
        self._box(p, QRectF(13, sel.center().y() - 3, 6, 6), None, t["accent"], radius=1.5, width=1.2)
        self._bar(p, 24, sel.center().y() - 2, sw * 0.38, 4, t["text"])
        self._bar(p, 12, 72, sw * 0.42, 2.5, t["text_muted"])              # TOOLS
        for i in range(6):
            y = 84 + i * 14
            self._box(p, QRectF(13, y - 3, 6, 6), None, t["text_dim"], radius=1.5, width=1.0)
            self._bar(p, 24, y - 2, sw * (0.32 + 0.06 * (i % 3)), 4, t["text_dim"])
        p.fillRect(QRectF(8, H - 28, sw - 16, 1), QColor(t["border"]))
        for i, y in enumerate((H - 38, H - 16)):
            self._box(p, QRectF(13, y - 3, 6, 6), None, t["text_dim"], radius=1.5, width=1.0)
            self._bar(p, 24, y - 2, sw * 0.34, 4, t["text_dim"])

        x0 = sw + 16                                                       # header
        self._bar(p, x0, 13, 70, 7, t["text"])                             # Wishlist
        self._bar(p, x0, 25, 48, 3, t["text_dim"])
        self._button(p, QRectF(W - 14 - 54, 12, 54, 18))                   # + Add
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(t["text_2"]))
        for k in range(3):
            p.drawEllipse(QPointF(W - 82 + k * 3.5, 21), 0.9, 0.9)
        rb = QRectF(W - 14 - 54 - 34 - 52, 12, 52, 18)                     # Refresh
        self._box(p, rb, t["surface_2"], t["border"], radius=5)
        self._bar(p, rb.left() + 10, rb.center().y() - 2, 32, 4, t["text_dim"])

        cols, gap = 4, 9                                                   # wishlist cards
        cw = (W - x0 - 14 - (cols - 1) * gap) / cols
        y0 = 42
        ch = (H - y0 - 10 - gap) / 2
        for i in range(cols * 2):
            r = QRectF(x0 + (i % cols) * (cw + gap), y0 + (i // cols) * (ch + gap), cw, ch)
            self._box(p, r, t["surface_2"], t["border"], radius=6)
            cap = QRectF(r.left() + 4, r.top() + 4, r.width() - 8, min((r.width() - 8) / 2.14, ch - 26))
            self._art(p, cap, i + 1)
            y = cap.bottom() + 5
            self._bar(p, r.left() + 5, y, r.width() * (0.55 + 0.1 * (i % 3)), 4, t["text"])
            on_sale = i in (0, 2, 5)
            if on_sale:
                b = QRectF(r.left() + 5, y + 8, 18, 9)
                self._box(p, b, t["green"], radius=2)                      # -40%
                self._bar(p, b.left() + 4, b.center().y() - 1.25, 10, 2.5, t["bg"])
                self._bar(p, b.right() + 4, b.center().y() - 2, 20, 4, t["green"])
            else:
                self._bar(p, r.left() + 5, y + 10.5, 22, 4, t["text_2"])
            if i in (1, 4):                                                # priority star
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(t["gold"]))
                p.drawEllipse(QPointF(r.right() - 8, y + 12.5), 2.2, 2.2)

    def _grunge(self, p, W, H):
        t = self.tok
        p.fillRect(QRectF(0, 0, W, 16), QColor(t["bg_deep"]))              # menubar
        for i, w in enumerate((14, 14, 18, 34, 22, 16, 15)):
            self._bar(p, 10 + sum((14, 14, 18, 34, 22, 16, 15)[:i]) + i * 9, 6.5, w, 3, t["text_2"])
        sb = QRectF(W - 68, 3, 60, 11)                                     # Sync to Steam
        self._box(p, sb, t["green_dim"], t["green"], radius=2)
        self._bar(p, sb.left() + 10, sb.center().y() - 1.5, 40, 3, t["green"])
        p.fillRect(QRectF(0, 16, W, 13), QColor(t["bg"]))                  # tabs
        self._bar(p, 8, 21, 22, 3, t["accent"])
        p.fillRect(QRectF(0, 28, 52, 1.5), QColor(t["accent"]))
        p.fillRect(QRectF(0, 29.5, W, 1), QColor(t["border"]))

        top, bottom = 30.5, H - 15
        lw = W * 0.27                                                      # search panel
        p.fillRect(QRectF(0, top, lw, bottom - top), QColor(t["surface"]))
        p.fillRect(QRectF(lw, top, 1, bottom - top), QColor(t["border"]))
        self._bar(p, 7, top + 7, 46, 5, t["text"])                         # STEAM GRUNGE
        self._box(p, QRectF(lw - 34, top + 7, 20, 5), t["red_dim"], radius=1)
        self._bar(p, lw - 32, top + 8.5, 16, 2, t["red"])
        s = QRectF(7, top + 18, lw * 0.6, 11)
        self._box(p, s, t["surface_2"], t["border"], radius=2)
        self._bar(p, s.left() + 5, s.center().y() - 1.25, 34, 2.5, t["text_muted"])
        self._box(p, QRectF(s.right() + 4, s.top(), lw - s.right() - 11, 11), t["surface_2"], t["border"], radius=2)
        sec = QRectF(7, top + 35, lw - 14, bottom - top - 42)              # ARTWORK
        self._box(p, sec, None, t["border"], radius=2)
        self._bar(p, sec.left() + 6, sec.top() + 6, 30, 2.5, t["text_muted"])
        tw = (sec.width() - 18) / 3
        th = min(tw * 1.45, (sec.height() - 22) / 2 - 4)
        for i in range(6):
            r = QRectF(sec.left() + 6 + (i % 3) * (tw + 3), sec.top() + 15 + (i // 3) * (th + 4), tw, th)
            self._art(p, r, i + 2, radius=1.5)
            if i == 0:
                self._box(p, r, None, t["accent"], radius=1.5, width=1.2)

        rw = W * 0.3                                                       # editor panel
        rx = W - rw
        p.fillRect(QRectF(rx, top, rw, bottom - top), QColor(t["surface"]))
        p.fillRect(QRectF(rx, top, 1, bottom - top), QColor(t["border"]))
        box = QRectF(rx + 7, top + 6, rw - 14, 58)                         # TEMPLATE
        self._box(p, box, None, t["border"], radius=2)
        self._bar(p, box.left() + 6, box.top() + 6, 30, 2.5, t["text_muted"])
        cw = (box.width() - 15) / 2
        for i in range(6):
            r = QRectF(box.left() + 5 + (i % 2) * (cw + 5), box.top() + 14 + (i // 2) * 13.5, cw, 10)
            sel = i == 0
            self._box(p, r, t["accent_dim"] if sel else None, t["accent"] if sel else t["border"], radius=1.5)
            self._bar(p, r.left() + 4, r.center().y() - 1.25, cw * 0.55, 2.5, t["accent"] if sel else t["text_dim"])
        box2 = QRectF(rx + 7, box.bottom() + 6, rw - 14, bottom - box.bottom() - 40)   # CANVAS sliders
        self._box(p, box2, None, t["border"], radius=2)
        self._bar(p, box2.left() + 6, box2.top() + 6, 26, 2.5, t["text_muted"])
        for k, frac in enumerate((0.42, 0.22, 0.65)):
            y = box2.top() + 18 + k * 15
            if y + 8 > box2.bottom():
                break
            self._bar(p, box2.left() + 6, y - 2, 34, 2.5, t["text_2"])
            self._bar(p, box2.right() - 14, y - 2, 8, 2.5, t["accent"])
            self._slider(p, box2.left() + 6, y + 6, box2.width() - 12, frac)
        ab = QRectF(rx + 7, bottom - 28, rw - 14, 13)                      # APPLY TO STEAM
        self._box(p, ab, t["accent_dim"], t["accent"], radius=2)
        self._bar(p, ab.center().x() - 24, ab.center().y() - 1.5, 48, 3, t["accent"])
        self._bar(p, ab.center().x() - 18, bottom - 9, 36, 2.5, t["text_dim"])

        cx0, cx1 = lw + 1, rx                                              # canvas
        p.fillRect(QRectF(cx0, top, cx1 - cx0, bottom - top), QColor(t["bg"]))
        ch = bottom - top - 16
        cvw = ch / 1.5
        cv = QRectF((cx0 + cx1) / 2 - cvw / 2, top + 8, cvw, ch)
        p.fillRect(cv, QColor(t["bg_deep"]))
        self._art(p, cv.adjusted(cvw * 0.12, ch * 0.16, -cvw * 0.04, -ch * 0.06), 0, radius=0)
        p.setPen(QPen(QColor(t["border_strong"]), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(cv)
        dash = QPen(QColor(t["gold"]), 1, Qt.PenStyle.DashLine)            # spine / header guides
        p.setPen(dash)
        p.drawLine(QPointF(cv.left(), cv.top() + ch * 0.1), QPointF(cv.right(), cv.top() + ch * 0.1))
        p.drawLine(QPointF(cv.left() + cvw * 0.08, cv.top() + ch * 0.1), QPointF(cv.left() + cvw * 0.08, cv.bottom()))
        dash.setColor(QColor(t["green"]))
        p.setPen(dash)
        p.drawLine(QPointF(cv.left(), cv.top() + ch * 0.13), QPointF(cv.right(), cv.top() + ch * 0.13))

        p.fillRect(QRectF(0, bottom, W, 1), QColor(t["border"]))           # status bar
        p.fillRect(QRectF(0, bottom + 1, W, H - bottom), QColor(t["bg"]))
        for k in range(3):
            self._box(p, QRectF(6 + k * 13, bottom + 4, 8, 8), None, t["border_strong"], radius=1.5)
        self._bar(p, 48, bottom + 6.5, 20, 3, t["text_dim"])
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(t["red"]))
        p.drawEllipse(QPointF(W * 0.52, bottom + 8), 1.8, 1.8)
        self._bar(p, W * 0.52 + 5, bottom + 6.5, 40, 3, t["text_dim"])
        self._slider(p, W * 0.68, bottom + 8, 40, 0.3)
        self._bar(p, W * 0.68 + 48, bottom + 6.5, 14, 3, t["text_2"])
        self._bar(p, W - 30, bottom + 6.5, 20, 3, t["text_2"])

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
        {"shelf": self._shelf, "curator": self._curator, "grunge": self._grunge}[self.skeleton](p, W, H)
        p.setClipping(False)
        p.setPen(QPen(QColor(t["border_strong"]), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        p.end()


class ThemePicker(QWidget):
    changed = Signal(str)                 # the saved preset id ("classic", "custom", or a preset)

    def __init__(self, lang: str = "en", app_classic: Optional[tuple[str, str]] = None, parent=None,
                 skeleton: str = "shelf"):
        """app_classic: (accent, background) of the app's own colours, for the Classic tile.
        skeleton: which app the preview draws ("shelf", "curator" or "grunge")."""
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
        self.preview = _Preview(skeleton)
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
