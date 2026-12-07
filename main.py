import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

from PyQt5.QtCore import (
    Qt, QTimer, QRect, QRectF, QPoint, QPointF, QSize, QEasingCurve, QPropertyAnimation,
    QObject, QLocale, QBuffer, QIODevice, pyqtSignal, pyqtProperty,
)
from PyQt5.QtGui import (
    QColor, QCursor, QFont, QFontMetrics, QGuiApplication, QIcon, QPainter, QPainterPath,
    QPen, QPixmap, QPolygonF,
)
from PyQt5.QtWidgets import (
    QAbstractButton, QAction, QApplication, QButtonGroup, QDialog, QFileDialog, QFrame,
    QGraphicsOpacityEffect, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMenu, QPushButton,
    QScrollArea, QSystemTrayIcon, QTextEdit, QVBoxLayout, QWidget,
)

try:
    from pynput import keyboard
    HAVE_PYNPUT = True
except Exception:
    keyboard = None
    HAVE_PYNPUT = False

APP = "AveScreen"
VERSION = "1.0"
DATA_DIR = Path.home() / ".avescreen"
SETTINGS_FILE = DATA_DIR / "settings.json"


def _default_lang():
    return "ru" if QLocale.system().name().lower().startswith(("ru", "uk", "be")) else "en"


def default_settings():
    return {
        "first_run_done": False,
        "hotkey": "<ctrl>+<shift>+a",
        "language": _default_lang(),
        "theme": "system",
        "save_dir": str(Path.home() / "Pictures" / "AveScreen"),
        "autocopy": True,
        "notify": True,
        "to_tray": True,
        "start_hidden": False,
    }


def load_settings():
    s = default_settings()
    try:
        s.update(json.loads(SETTINGS_FILE.read_text(encoding="utf-8")))
    except Exception:
        pass
    return s


def save_settings(s):
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        SETTINGS_FILE.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


LANG = {
    "ru": {
        "capture": "Сделать скриншот",
        "sec_hotkey": "ГОРЯЧИЕ КЛАВИШИ", "hotkey": "Начать скриншот",
        "hotkey_hint": "Нажмите на кнопку и введите сочетание или одну клавишу",
        "press_keys": "Нажмите клавишу…", "saved": "Сохранено",
        "hk_dup": "Это сочетание уже занято", "hk_err": "Не удалось назначить клавишу",
        "no_pynput": "Для горячих клавиш установите pynput",
        "sec_appearance": "ВНЕШНИЙ ВИД", "theme": "Тема", "theme_system": "Системная",
        "theme_light": "Светлая", "theme_dark": "Тёмная", "language": "Язык",
        "sec_save": "СОХРАНЕНИЕ", "folder": "Папка", "change": "Изменить",
        "autocopy": "Копировать при сохранении", "notify": "Уведомления",
        "sec_behavior": "ПОВЕДЕНИЕ", "to_tray": "Сворачивать в трей при закрытии",
        "start_hidden": "Запускать в трее",
        "first_title": "Добро пожаловать", "first_hint": "Настройте AveScreen за минуту",
        "first_go": "Начать", "exit": "Выход",
        "tray_open": "Открыть", "tray_capture": "Сделать скриншот",
        "tray_quit": "Выход",
        "ov_hint": "Выделите область  ·  Esc — отмена",
        "tool_cursor": "Выбор и перемещение", "tool_pen": "Карандаш", "tool_arrow": "Стрелка",
        "tool_rect": "Рамка", "tool_marker": "Маркер", "tool_blur": "Размытие", "tool_text": "Текст",
        "undo": "Отменить  (Ctrl+Z)", "copy": "Копировать  (Enter)",
        "save": "Сохранить  (Ctrl+S)", "close": "Закрыть  (Esc)",
        "copied": "Скопировано в буфер обмена", "saved_to": "Сохранено: {p}",
        "save_err": "Не удалось сохранить файл",
    },
    "en": {
        "capture": "Take screenshot",
        "sec_hotkey": "HOTKEYS", "hotkey": "Start capture",
        "hotkey_hint": "Click the button and press a combination or a single key",
        "press_keys": "Press a key…", "saved": "Saved",
        "hk_dup": "Already used for another action", "hk_err": "Could not set this hotkey",
        "no_pynput": "Install pynput to use hotkeys",
        "sec_appearance": "APPEARANCE", "theme": "Theme", "theme_system": "System",
        "theme_light": "Light", "theme_dark": "Dark", "language": "Language",
        "sec_save": "SAVING", "folder": "Folder", "change": "Change",
        "autocopy": "Copy when saving", "notify": "Notifications",
        "sec_behavior": "BEHAVIOR", "to_tray": "Minimize to tray on close",
        "start_hidden": "Start in tray",
        "first_title": "Welcome", "first_hint": "Set up AveScreen in a minute",
        "first_go": "Get started", "exit": "Quit",
        "tray_open": "Open", "tray_capture": "Take screenshot",
        "tray_quit": "Quit",
        "ov_hint": "Select an area  ·  Esc to cancel",
        "tool_cursor": "Select and move", "tool_pen": "Pen", "tool_arrow": "Arrow",
        "tool_rect": "Rectangle", "tool_marker": "Highlighter", "tool_blur": "Blur", "tool_text": "Text",
        "undo": "Undo  (Ctrl+Z)", "copy": "Copy  (Enter)",
        "save": "Save  (Ctrl+S)", "close": "Close  (Esc)",
        "copied": "Copied to clipboard", "saved_to": "Saved: {p}",
        "save_err": "Could not save the file",
    },
}

THEMES = {
    "dark": {
        "bg": "#0C0C0D", "surface": "#151517", "surface2": "#1F1F22", "border": "#2A2A2E",
        "fg": "#ECECEE", "fg2": "#85858C",
        "ok": "#4ADE80", "warn": "#FBBF24", "err": "#F87171", "cmd": "#8AB4F8",
    },
    "light": {
        "bg": "#FFFFFF", "surface": "#F5F5F6", "surface2": "#EAEAEC", "border": "#DEDEE1",
        "fg": "#111113", "fg2": "#76767E",
        "ok": "#16A34A", "warn": "#B45309", "err": "#DC2626", "cmd": "#2563EB",
    },
}
CURRENT = dict(THEMES["dark"])

QSS = """
* { font-family: "Inter", "Segoe UI Variable", "Segoe UI", "SF Pro Text", "Helvetica Neue", Arial, sans-serif;
    font-size: 10pt; outline: none; }
QWidget { background: @bg; color: @fg; }
QLabel { background: transparent; }
QLabel#Muted { color: @fg2; }
QLabel#Brand { font-size: 15pt; font-weight: 600; }
QLabel#Section { color: @fg2; font-size: 8pt; font-weight: 600; }
QLabel#Hint { color: @fg2; font-size: 8.5pt; }
QLabel#Err { color: @err; font-size: 8.5pt; }
QToolTip { background: @surface2; color: @fg; border: 1px solid @border; padding: 4px 8px; }
QFrame#Line { background: @border; border: none; }
QFrame#VLine { background: @border; border: none; min-width: 1px; max-width: 1px; }

QPushButton { background: transparent; border: none; color: @fg; }
QPushButton::menu-indicator { image: none; width: 0; }
QPushButton#Primary { background: @fg; color: @bg; border-radius: 9px; padding: 8px 22px; font-weight: 600; }
QPushButton#Primary:hover { background: @fg2; }
QPushButton#Soft { background: @surface; color: @fg; border: 1px solid transparent; border-radius: 9px; padding: 7px 17px; }
QPushButton#Soft:hover { background: @surface2; }
QPushButton#Soft[rec="true"] { border: 1px solid @fg2; color: @fg2; }
QPushButton#Ghost { color: @fg2; padding: 6px 10px; border-radius: 7px; }
QPushButton#Ghost:hover { color: @fg; background: @surface; }
QPushButton#Seg { background: @surface; color: @fg2; border-radius: 9px; padding: 6px 14px; }
QPushButton#Seg:hover { color: @fg; }
QPushButton#Seg:checked { background: @fg; color: @bg; }

QPushButton#Tool { background: transparent; border-radius: 8px; padding: 0;
    min-width: 32px; max-width: 32px; min-height: 32px; max-height: 32px; }
QPushButton#Tool:hover { background: @surface2; }
QPushButton#Tool:checked { background: @fg; }
QWidget#Panel { background: @surface; border: 1px solid @border; border-radius: 12px; }
QLineEdit#Inline { background: rgba(12, 12, 13, 150); border: 1px dashed @fg2; border-radius: 5px;
    padding: 2px 5px; selection-background-color: @fg2; }

QLineEdit { background: @surface; color: @fg; border: 1px solid transparent; border-radius: 9px;
    padding: 8px 11px; selection-background-color: @fg; selection-color: @bg; }
QLineEdit:focus { border: 1px solid @fg2; }

QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: @border; border-radius: 3px; min-height: 28px; }
QScrollBar::handle:vertical:hover { background: @fg2; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QScrollBar:horizontal { height: 0; }

QMenu { background: @surface; border: 1px solid @border; border-radius: 10px; padding: 6px; }
QMenu::item { padding: 7px 24px; border-radius: 7px; color: @fg; background: transparent; }
QMenu::item:selected { background: @surface2; }
QMenu::separator { height: 1px; background: @border; margin: 5px 8px; }

QDialog { background: @bg; }
QMessageBox { background: @bg; }
QMessageBox QPushButton { background: @surface; border-radius: 8px; padding: 6px 18px; min-width: 64px; }
QMessageBox QPushButton:hover { background: @surface2; }
"""


def build_qss(t):
    out = QSS
    for k in sorted(t, key=len, reverse=True):
        out = out.replace("@" + k, t[k])
    return out


def system_is_dark():
    try:
        if sys.platform.startswith("win"):
            import winreg
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                               r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
            return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
        if sys.platform == "darwin":
            r = subprocess.run(["defaults", "read", "-g", "AppleInterfaceStyle"],
                               capture_output=True, text=True, timeout=2)
            return "dark" in r.stdout.lower()
    except Exception:
        pass
    return QApplication.palette().window().color().lightness() < 128


def apply_app_theme(name):
    key = ("dark" if system_is_dark() else "light") if name == "system" else name
    CURRENT.clear()
    CURRENT.update(THEMES[key])
    QApplication.instance().setStyleSheet(build_qss(THEMES[key]))
    return key


def _repolish(w):
    w.style().unpolish(w)
    w.style().polish(w)


def _hline():
    f = QFrame()
    f.setObjectName("Line")
    f.setFixedHeight(1)
    return f


def _vsep():
    f = QFrame()
    f.setObjectName("VLine")
    f.setFixedHeight(20)
    return f


def app_icon(size=64):
    px = QPixmap(size, size)
    px.fill(Qt.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.Antialiasing)
    k = size / 128.0
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#ECECEE"))
    p.drawRoundedRect(QRectF(4 * k, 4 * k, 120 * k, 120 * k), 30 * k, 30 * k)
    p.setPen(QPen(QColor("#0C0C0D"), 9 * k, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    m, far, a = 30 * k, 98 * k, 24 * k
    for cx, cy, dx, dy in ((m, m, 1, 1), (far, m, -1, 1), (m, far, 1, -1), (far, far, -1, -1)):
        p.drawPolyline(QPolygonF([QPointF(cx + dx * a, cy), QPointF(cx, cy), QPointF(cx, cy + dy * a)]))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#0C0C0D"))
    p.drawEllipse(QPointF(64 * k, 64 * k), 8 * k, 8 * k)
    p.end()
    return QIcon(px)


def _poly(p, pts, close=False):
    poly = QPolygonF([QPointF(x, y) for x, y in pts])
    (p.drawPolygon if close else p.drawPolyline)(poly)


def _draw_icon(name, color, size=22):
    dpr = 2
    px = QPixmap(size * dpr, size * dpr)
    px.setDevicePixelRatio(dpr)
    px.fill(Qt.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size / 24.0, size / 24.0)
    p.setPen(QPen(QColor(color), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    if name == "cursor":
        _poly(p, [(6, 4), (6, 18), (10, 14.2), (13, 20), (15.2, 19), (12.2, 13), (17.5, 13)], True)
    elif name == "pen":
        _poly(p, [(4, 20), (5, 15), (16, 4), (20, 8), (9, 19)], True)
        p.drawLine(QPointF(13, 7), QPointF(17, 11))
    elif name == "arrow":
        p.drawLine(QPointF(5, 19), QPointF(19, 5))
        _poly(p, [(10, 5), (19, 5), (19, 14)])
    elif name == "rect":
        p.drawRoundedRect(QRectF(4.5, 6.5, 15, 11), 2.5, 2.5)
    elif name == "marker":
        c = QColor(color)
        c.setAlpha(140)
        p.setPen(QPen(c, 5.5, Qt.SolidLine, Qt.FlatCap, Qt.RoundJoin))
        p.drawLine(QPointF(8, 15), QPointF(16, 7))
        p.setPen(QPen(QColor(color), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawLine(QPointF(5, 20), QPointF(13, 20))
    elif name == "blur":
        path = QPainterPath()
        path.moveTo(12, 4)
        path.cubicTo(16, 8.5, 18.5, 11.5, 18.5, 14.5)
        path.cubicTo(18.5, 18.2, 15.6, 20.5, 12, 20.5)
        path.cubicTo(8.4, 20.5, 5.5, 18.2, 5.5, 14.5)
        path.cubicTo(5.5, 11.5, 8, 8.5, 12, 4)
        p.drawPath(path)
    elif name == "text":
        p.drawLine(QPointF(6, 6), QPointF(18, 6))
        p.drawLine(QPointF(12, 6), QPointF(12, 19))
        p.drawLine(QPointF(9.5, 19), QPointF(14.5, 19))
    elif name == "undo":
        _poly(p, [(9, 7.5), (5, 11.5), (9, 15.5)])
        path = QPainterPath()
        path.moveTo(5, 11.5)
        path.lineTo(14, 11.5)
        path.cubicTo(17.5, 11.5, 19.5, 13.7, 19.5, 16)
        path.cubicTo(19.5, 18.3, 17.5, 20, 14.5, 20)
        path.lineTo(11, 20)
        p.drawPath(path)
    elif name == "copy":
        p.drawRoundedRect(QRectF(8.5, 8.5, 11, 11), 2.5, 2.5)
        _poly(p, [(8.5, 15.5), (4.5, 15.5), (4.5, 4.5), (15.5, 4.5), (15.5, 8.5)])
    elif name == "save":
        p.drawLine(QPointF(12, 4), QPointF(12, 15))
        _poly(p, [(7.5, 10.5), (12, 15), (16.5, 10.5)])
        _poly(p, [(5, 16), (5, 20), (19, 20), (19, 16)])
    elif name == "close":
        p.drawLine(QPointF(6, 6), QPointF(18, 18))
        p.drawLine(QPointF(18, 6), QPointF(6, 18))
    p.end()
    return px


def make_icon(name):
    ic = QIcon()
    ic.addPixmap(_draw_icon(name, CURRENT["fg"]), QIcon.Normal, QIcon.Off)
    ic.addPixmap(_draw_icon(name, CURRENT["bg"]), QIcon.Normal, QIcon.On)
    return ic


def tool_button(icon, tip, checkable=False):
    b = QPushButton()
    b.setObjectName("Tool")
    b.setCheckable(checkable)
    b.setIcon(make_icon(icon))
    b.setIconSize(QSize(20, 20))
    b.setToolTip(tip)
    b.setCursor(Qt.PointingHandCursor)
    b.setFocusPolicy(Qt.NoFocus)
    return b


def fade_in_widget(w):
    w.show()
    w.raise_()
    eff = QGraphicsOpacityEffect(w)
    w.setGraphicsEffect(eff)
    a = QPropertyAnimation(eff, b"opacity", w)
    a.setDuration(140)
    a.setStartValue(0.0)
    a.setEndValue(1.0)
    a.setEasingCurve(QEasingCurve.OutCubic)
    a.finished.connect(lambda: w.setGraphicsEffect(None))
    w._anim = a
    a.start()


class Switch(QAbstractButton):
    def __init__(self, checked=False):
        super().__init__()
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(40, 22)
        self._pos = 1.0 if checked else 0.0
        self._a = QPropertyAnimation(self, b"knob", self)
        self._a.setDuration(160)
        self._a.setEasingCurve(QEasingCurve.OutCubic)

    def _get_knob(self):
        return self._pos

    def _set_knob(self, v):
        self._pos = v
        self.update()

    knob = pyqtProperty(float, _get_knob, _set_knob)

    def setChecked(self, v):
        super().setChecked(v)
        if hasattr(self, "_a"):
            self._a.stop()
            self._a.setStartValue(self._pos)
            self._a.setEndValue(1.0 if v else 0.0)
            self._a.start()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on = self._pos
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        bg, fg = QColor(CURRENT["surface"]), QColor(CURRENT["fg"])
        col = QColor(int(bg.red() + (fg.red() - bg.red()) * on),
                     int(bg.green() + (fg.green() - bg.green()) * on),
                     int(bg.blue() + (fg.blue() - bg.blue()) * on))
        p.setPen(Qt.NoPen if on > 0.5 else QPen(QColor(CURRENT["border"]), 1))
        p.setBrush(col)
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        d = r.height() - 6
        x = r.left() + 3 + (r.width() - d - 6) * on
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(CURRENT["bg"] if on > 0.5 else CURRENT["fg2"]))
        p.drawEllipse(QRectF(x, r.top() + 3, d, d))


COLORS = ["#F87171", "#FBBF24", "#4ADE80", "#8AB4F8", "#FFFFFF", "#111113"]
WIDTHS = (2.5, 4.5, 8.0)
TEXT_PX = (16, 22, 32)


class Swatch(QAbstractButton):
    def __init__(self, color):
        super().__init__()
        self.color = QColor(color)
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.setFixedSize(22, 22)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = QRectF(self.rect()).center()
        if self.isChecked():
            p.setPen(QPen(QColor(CURRENT["fg"]), 1.6))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(c, 10, 10)
        p.setPen(QPen(QColor(CURRENT["border"]), 1))
        p.setBrush(self.color)
        p.drawEllipse(c, 6.5, 6.5)


class SizeDot(QAbstractButton):
    def __init__(self, level):
        super().__init__()
        self.level = level
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.setFixedSize(22, 22)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(CURRENT["fg"] if self.isChecked() else CURRENT["fg2"]))
        p.drawEllipse(QRectF(self.rect()).center(), 2.5 + self.level * 1.8, 2.5 + self.level * 1.8)


_SPECIAL = {
    Qt.Key_Space: "<space>", Qt.Key_Tab: "<tab>", Qt.Key_Insert: "<insert>", Qt.Key_Delete: "<delete>",
    Qt.Key_Home: "<home>", Qt.Key_End: "<end>", Qt.Key_PageUp: "<page_up>", Qt.Key_PageDown: "<page_down>",
    Qt.Key_Up: "<up>", Qt.Key_Down: "<down>", Qt.Key_Left: "<left>", Qt.Key_Right: "<right>",
    Qt.Key_Print: "<print_screen>", Qt.Key_Pause: "<pause>", Qt.Key_ScrollLock: "<scroll_lock>",
}


def qt_to_pynput(e):
    """QKeyEvent -> строка pynput (допускается одна клавиша без модификаторов). None: только модификаторы."""
    k, m = e.key(), e.modifiers()
    if k in (Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt, Qt.Key_Meta, Qt.Key_AltGr, 0):
        return None
    mods = []
    if m & Qt.ControlModifier:
        mods.append("<ctrl>")
    if m & Qt.AltModifier:
        mods.append("<alt>")
    if m & Qt.ShiftModifier:
        mods.append("<shift>")
    if m & Qt.MetaModifier:
        mods.append("<cmd>")
    if Qt.Key_F1 <= k <= Qt.Key_F12:
        name = f"<f{k - Qt.Key_F1 + 1}>"
    elif Qt.Key_A <= k <= Qt.Key_Z or Qt.Key_0 <= k <= Qt.Key_9:
        name = chr(k).lower()
    elif k in _SPECIAL:
        name = _SPECIAL[k]
    else:
        return None
    return "+".join(mods + [name])


def pretty_hotkey(combo):
    cmd = "Win" if sys.platform.startswith("win") else "Cmd" if sys.platform == "darwin" else "Super"
    names = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift", "cmd": cmd, "print_screen": "PrtSc",
             "page_up": "PgUp", "page_down": "PgDn"}
    out = []
    for tok in combo.split("+"):
        k = tok.strip("<>")
        out.append(names.get(k, k.upper() if len(k) == 1 else k.replace("_", " ").title()))
    return " + ".join(out)


class HotkeyManager(QObject):
    triggered = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._l = None
        self.combo = ""

    def set(self, combo):
        self.combo = combo
        return self.resume()

    def pause(self):
        if self._l:
            try:
                self._l.stop()
            except Exception:
                pass
            self._l = None

    def resume(self):
        self.pause()
        if not HAVE_PYNPUT or not self.combo:
            return False
        try:
            self._l = keyboard.GlobalHotKeys({self.combo: lambda: self.triggered.emit()})
            self._l.daemon = True
            self._l.start()
            return True
        except Exception:
            self._l = None
            return False


class HotkeyButton(QPushButton):
    changed = pyqtSignal(str)
    recording_changed = pyqtSignal(bool)

    def __init__(self, combo, L):
        super().__init__()
        self.setObjectName("Soft")
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedWidth(190)
        self.combo, self.L, self._rec = combo, L, False
        self._refresh()
        self.clicked.connect(lambda: self._set_rec(not self._rec))

    def set_lang(self, L):
        self.L = L
        self._refresh()

    def reset(self, combo):
        self.combo = combo
        self._refresh()

    def _refresh(self):
        self.setText(self.L["press_keys"] if self._rec else pretty_hotkey(self.combo))

    def _set_rec(self, v):
        self._rec = v
        self.setProperty("rec", v)
        _repolish(self)
        self._refresh()
        self.recording_changed.emit(v)
        if v:
            self.setFocus()

    def focusOutEvent(self, e):
        if self._rec:
            self._set_rec(False)
        super().focusOutEvent(e)

    def keyPressEvent(self, e):
        if not self._rec:
            return super().keyPressEvent(e)
        if e.key() == Qt.Key_Escape:
            return self._set_rec(False)
        combo = qt_to_pynput(e)
        if combo is None:
            return
        self.combo = combo
        self._set_rec(False)
        self.changed.emit(combo)


def blur_patch(src, rect):
    """Размытая копия области rect (логические координаты) исходного скриншота."""
    dpr = src.devicePixelRatio()
    r = QRect(int(rect.x() * dpr), int(rect.y() * dpr),
              int(rect.width() * dpr), int(rect.height() * dpr)).intersected(QRect(0, 0, src.width(), src.height()))
    if r.width() < 2 or r.height() < 2:
        return None
    sub = src.copy(r)
    sub.setDevicePixelRatio(1)
    w, h = sub.width(), sub.height()
    f = max(6, int(8 * dpr))
    sm, ig = Qt.SmoothTransformation, Qt.IgnoreAspectRatio
    small = sub.scaled(max(1, w // f), max(1, h // f), ig, sm)
    mid = small.scaled(max(1, w // 3), max(1, h // 3), ig, sm)
    big = mid.scaled(w, h, ig, sm)
    return big, QRectF(r.x() / dpr, r.y() / dpr, w / dpr, h / dpr)


def draw_annotation(p, a, src):
    t = a["t"]
    if t == "blur":
        if a.get("live"):
            p.setPen(QPen(QColor(255, 255, 255, 220), 1, Qt.DashLine))
            p.setBrush(QColor(255, 255, 255, 40))
            p.drawRect(a["rect"])
            return
        if "patch" not in a:
            a["patch"] = blur_patch(src, a["rect"])
        if a["patch"]:
            img, target = a["patch"]
            p.drawPixmap(target, img, QRectF(img.rect()))
        return

    col, w = QColor(a.get("color", "#F87171")), a.get("w", 3.0)
    if t in ("pen", "marker"):
        pts = a["pts"]
        if t == "marker":
            col.setAlpha(110)
            pen = QPen(col, w * 3.2, Qt.SolidLine, Qt.FlatCap, Qt.RoundJoin)
        else:
            pen = QPen(col, w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        if len(pts) == 1:
            p.setPen(Qt.NoPen)
            p.setBrush(col)
            p.drawEllipse(pts[0], pen.widthF() / 2, pen.widthF() / 2)
            return
        path = QPainterPath(pts[0])
        for q in pts[1:]:
            path.lineTo(q)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
    elif t == "rect":
        p.setPen(QPen(col, w, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(a["rect"], 3, 3)
    elif t == "arrow":
        p1, p2 = a["p1"], a["p2"]
        dx, dy = p2.x() - p1.x(), p2.y() - p1.y()
        if math.hypot(dx, dy) < 3:
            return
        ang, hl, spread = math.atan2(dy, dx), 11 + w * 2.2, math.radians(26)
        left = QPointF(p2.x() - hl * math.cos(ang - spread), p2.y() - hl * math.sin(ang - spread))
        right = QPointF(p2.x() - hl * math.cos(ang + spread), p2.y() - hl * math.sin(ang + spread))
        base = QPointF(p2.x() - hl * 0.7 * math.cos(ang), p2.y() - hl * 0.7 * math.sin(ang))
        p.setPen(QPen(col, w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawLine(p1, base)
        p.setPen(QPen(col, 1, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(col)
        p.drawPolygon(QPolygonF([p2, left, right]))
    elif t == "text":
        f = QFont()
        f.setPixelSize(a["px"])
        f.setBold(True)
        p.setFont(f)
        p.setPen(col)
        p.drawText(QPointF(a["pos"].x(), a["pos"].y() + QFontMetrics(f).ascent()), a["text"])


class InlineEdit(QLineEdit):
    cancelled = pyqtSignal()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            return self.cancelled.emit()
        super().keyPressEvent(e)


class Toolbar(QWidget):
    tool_changed = pyqtSignal(str)
    color_changed = pyqtSignal(str)
    size_changed = pyqtSignal(int)
    undo = pyqtSignal()
    copy = pyqtSignal()
    save = pyqtSignal()
    cancel = pyqtSignal()
    TOOLS = ("cursor", "pen", "arrow", "rect", "marker", "blur", "text")

    def __init__(self, parent, L, color, level):
        super().__init__(parent)
        self.setObjectName("Panel")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setCursor(Qt.ArrowCursor)
        self._anim = None
        h = QHBoxLayout(self)
        h.setContentsMargins(8, 7, 8, 7)
        h.setSpacing(3)

        tools = QButtonGroup(self)
        tools.setExclusive(True)
        for name in self.TOOLS:
            b = tool_button(name, L["tool_" + name], True)
            b.clicked.connect(lambda _=False, n=name: self.tool_changed.emit(n))
            tools.addButton(b)
            h.addWidget(b)
            if name == "cursor":
                b.setChecked(True)
        h.addSpacing(5); h.addWidget(_vsep()); h.addSpacing(5)

        cols = QButtonGroup(self)
        cols.setExclusive(True)
        for c in COLORS:
            s = Swatch(c)
            s.setChecked(c == color)
            s.clicked.connect(lambda _=False, c=c: self.color_changed.emit(c))
            cols.addButton(s)
            h.addWidget(s)
        h.addSpacing(5); h.addWidget(_vsep()); h.addSpacing(5)

        sizes = QButtonGroup(self)
        sizes.setExclusive(True)
        for lv in range(3):
            d = SizeDot(lv)
            d.setChecked(lv == level)
            d.clicked.connect(lambda _=False, lv=lv: self.size_changed.emit(lv))
            sizes.addButton(d)
            h.addWidget(d)
        h.addSpacing(5); h.addWidget(_vsep()); h.addSpacing(5)

        for name, tip, sig in (("undo", L["undo"], self.undo), ("copy", L["copy"], self.copy),
                               ("save", L["save"], self.save), ("close", L["close"], self.cancel)):
            b = tool_button(name, tip, False)
            b.clicked.connect(lambda _=False, s=sig: s.emit())
            h.addWidget(b)
        self.adjustSize()

    def fade_in(self):
        fade_in_widget(self)

    def mousePressEvent(self, e):
        e.accept()

    def mouseMoveEvent(self, e):
        e.accept()

    def mouseReleaseEvent(self, e):
        e.accept()


CURSORS = {"tl": Qt.SizeFDiagCursor, "br": Qt.SizeFDiagCursor, "tr": Qt.SizeBDiagCursor,
           "bl": Qt.SizeBDiagCursor, "t": Qt.SizeVerCursor, "b": Qt.SizeVerCursor,
           "l": Qt.SizeHorCursor, "r": Qt.SizeHorCursor}


def next_path(folder):
    os.makedirs(folder, exist_ok=True)
    name = time.strftime("AveScreen_%Y-%m-%d_%H-%M-%S")
    path, i = os.path.join(folder, name + ".png"), 2
    while os.path.exists(path):
        path = os.path.join(folder, f"{name}_{i}.png")
        i += 1
    return path


class Overlay(QWidget):
    done = pyqtSignal(str, str)

    DIM = 105

    def __init__(self, pixmap, screen, L, settings):
        super().__init__()
        self.L, self.s = L, settings
        self.src = pixmap
        self.dpr = pixmap.devicePixelRatio()
        self._scr = screen
        self._geom = screen.geometry()
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_DeleteOnClose, True)
        self.setGeometry(self._geom)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.CrossCursor)

        self.sel = None
        self.state = "idle"
        self.tool = "cursor"
        self.annots, self.cur = [], None
        self.color, self.level = COLORS[0], 1
        self._mode = None
        self._origin, self._press, self._orig, self._handle = QPoint(), QPoint(), QRect(), None
        self._editor = None
        self._finished = False
        self._dim = 0

        self.tb = Toolbar(self, L, self.color, self.level)
        self.tb.hide()
        self.tb.tool_changed.connect(self._set_tool)
        self.tb.color_changed.connect(lambda c: setattr(self, "color", c))
        self.tb.size_changed.connect(lambda v: setattr(self, "level", v))
        self.tb.undo.connect(self.undo)
        self.tb.copy.connect(self.copy_result)
        self.tb.save.connect(self.save_result)
        self.tb.cancel.connect(lambda: self._finish("cancel"))
        self.panel = self.tb

        self._dim_anim = QPropertyAnimation(self, b"dim", self)
        self._dim_anim.setDuration(170)
        self._dim_anim.setStartValue(0)
        self._dim_anim.setEndValue(self.DIM)
        self._dim_anim.setEasingCurve(QEasingCurve.OutCubic)

    def _get_dim(self):
        return self._dim

    def _set_dim(self, v):
        self._dim = v
        self.update()

    dim = pyqtProperty(int, _get_dim, _set_dim)

    def show_capture(self):
        self.create()
        h = self.windowHandle()
        if h is not None and self._scr is not None:
            h.setScreen(self._scr)
        if sys.platform == "darwin":
            self.setGeometry(self._geom)
            self.show()
        else:
            self.showFullScreen()
        self.raise_()
        self.activateWindow()
        self.setFocus()
        self._dim_anim.start()

    def render_result(self):
        sel, d = self.sel, self.dpr
        out = QPixmap(max(1, round(sel.width() * d)), max(1, round(sel.height() * d)))
        out.setDevicePixelRatio(d)
        p = QPainter(out)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(-sel.x(), -sel.y())
        p.drawPixmap(0, 0, self.src)
        for a in self.annots:
            draw_annotation(p, a, self.src)
        p.end()
        return out

    def copy_result(self):
        if self.state != "editing":
            return
        self._commit_text()
        QApplication.clipboard().setPixmap(self.render_result())
        self._finish("copy")

    def save_result(self):
        if self.state != "editing":
            return
        self._commit_text()
        pix = self.render_result()
        try:
            path = next_path(self.s["save_dir"])
            ok = pix.save(path, "PNG")
        except Exception:
            path, ok = "", False
        if ok and self.s.get("autocopy"):
            QApplication.clipboard().setPixmap(pix)
        self._finish("save" if ok else "error", path)

    def _finish(self, action, path=""):
        if self._finished:
            return
        self._finished = True
        self.done.emit(action, path)
        self.close()

    def closeEvent(self, e):
        if not self._finished:
            self._finished = True
            self.done.emit("cancel", "")
        super().closeEvent(e)

    def undo(self):
        if self.annots:
            self.annots.pop()
            self.update()

    def _set_tool(self, name):
        self._commit_text()
        self.tool = name
        self._update_cursor(self.mapFromGlobal(QCursor.pos()))
        self.update()

    def _clamp(self, pos):
        return QPoint(max(0, min(pos.x(), self.width() - 1)), max(0, min(pos.y(), self.height() - 1)))

    def _handles(self):
        r = self.sel
        l, t, rr, b = r.left(), r.top(), r.left() + r.width(), r.top() + r.height()
        cx, cy = (l + rr) / 2, (t + b) / 2
        hs = {"tl": (l, t), "tr": (rr, t), "br": (rr, b), "bl": (l, b)}
        if r.width() >= 28:
            hs["t"], hs["b"] = (cx, t), (cx, b)
        if r.height() >= 28:
            hs["l"], hs["r"] = (l, cy), (rr, cy)
        return hs

    def _hit_handle(self, pos):
        if not self.sel:
            return None
        for name, (x, y) in self._handles().items():
            if abs(pos.x() - x) <= 8 and abs(pos.y() - y) <= 8:
                return name
        return None

    def _place_panel(self):
        if not self.sel:
            return
        tb, s = self.panel, self.sel
        tb.adjustSize()
        x = s.left() + s.width() - tb.width()
        x = max(8, min(x, self.width() - tb.width() - 8))
        y = s.top() + s.height() + 10
        if y + tb.height() > self.height() - 8:
            y = s.top() - tb.height() - 10
        if y < 8:
            y = max(8, s.top() + s.height() - tb.height() - 10)
        tb.move(x, y)

    def _show_toolbar(self):
        self._place_panel()
        if not self.panel.isVisible():
            self.panel.fade_in()

    def _hide_toolbar(self):
        self.panel.hide()

    def _edit_done(self):
        self._show_toolbar()

    def _reset_selection(self):
        self._commit_text()
        self.sel, self.state, self._mode = None, "idle", None
        self._hide_toolbar()
        self.setCursor(Qt.CrossCursor)
        self.update()

    def _update_cursor(self, pos):
        if self.state != "editing":
            return self.setCursor(Qt.CrossCursor)
        if self.tool == "cursor":
            h = self._hit_handle(pos)
            if h:
                return self.setCursor(CURSORS[h])
            return self.setCursor(Qt.SizeAllCursor if self.sel.contains(pos) else Qt.CrossCursor)
        if self.sel.contains(pos):
            return self.setCursor(Qt.IBeamCursor if self.tool == "text" else Qt.CrossCursor)
        self.setCursor(Qt.ForbiddenCursor)

    def mousePressEvent(self, e):
        if e.button() == Qt.RightButton:
            self._commit_text()
            return self._reset_selection() if self.sel else self._finish("cancel")
        if e.button() != Qt.LeftButton:
            return
        self._commit_text()
        pos = self._clamp(e.pos())
        if self.state == "editing" and self.tool != "cursor":
            if self.sel.contains(pos):
                self._start_draw(pos)
            return
        if self.state == "editing":
            h = self._hit_handle(pos)
            if h:
                self._mode, self._handle, self._orig = "resize", h, QRect(self.sel)
                return self._hide_toolbar()
            if self.sel.contains(pos):
                self._mode, self._press, self._orig = "move", pos, QRect(self.sel)
                return self._hide_toolbar()
        self._hide_toolbar()
        self.state, self._mode, self._origin = "selecting", "select", pos
        self.sel = QRect(pos, pos)
        self.update()

    def mouseMoveEvent(self, e):
        pos = self._clamp(e.pos())
        if self._mode == "select":
            self.sel = QRect(self._origin, pos).normalized()
            self.update()
        elif self._mode == "move":
            d = pos - self._press
            r = self._orig.translated(d)
            dx = -r.left() if r.left() < 0 else min(0, self.width() - (r.left() + r.width()))
            dy = -r.top() if r.top() < 0 else min(0, self.height() - (r.top() + r.height()))
            self.sel = r.translated(dx, dy)
            self.update()
        elif self._mode == "resize":
            r, h = QRect(self._orig), self._handle
            if "l" in h:
                r.setLeft(pos.x())
            if "r" in h:
                r.setRight(pos.x() - 1)
            if "t" in h:
                r.setTop(pos.y())
            if "b" in h:
                r.setBottom(pos.y() - 1)
            self.sel = r.normalized()
            self.update()
        elif self._mode == "draw" and self.cur:
            a = self.cur
            q = QPointF(pos)
            if a["t"] in ("pen", "marker"):
                if (q - a["pts"][-1]).manhattanLength() > 1.5:
                    a["pts"].append(q)
            elif a["t"] == "arrow":
                a["p2"] = q
            else:
                a["rect"] = QRectF(a["p1"], q).normalized()
            self.update()
        else:
            self._update_cursor(pos)

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        mode, self._mode = self._mode, None
        if mode == "select":
            if self.sel.width() < 6 or self.sel.height() < 6:
                return self._reset_selection()
            self.state = "editing"
            self._edit_done()
        elif mode in ("move", "resize"):
            self._edit_done()
        elif mode == "draw":
            a, self.cur = self.cur, None
            if a:
                ok = True
                if a["t"] in ("rect", "blur"):
                    ok = a["rect"].width() > 3 and a["rect"].height() > 3
                elif a["t"] == "arrow":
                    ok = math.hypot(a["p2"].x() - a["p1"].x(), a["p2"].y() - a["p1"].y()) > 4
                a.pop("live", None)
                if ok:
                    self.annots.append(a)
            self.update()
        self._update_cursor(self._clamp(e.pos()))

    def mouseDoubleClickEvent(self, e):
        if (e.button() == Qt.LeftButton and self.state == "editing"
                and self.tool == "cursor" and self.sel.contains(e.pos())):
            self.copy_result()

    def _start_draw(self, pos):
        t, w, q = self.tool, WIDTHS[self.level], QPointF(pos)
        if t == "text":
            return self._start_text(pos)
        if t in ("pen", "marker"):
            a = {"t": t, "color": self.color, "w": w, "pts": [q]}
        elif t == "arrow":
            a = {"t": t, "color": self.color, "w": w, "p1": q, "p2": q}
        elif t == "rect":
            a = {"t": t, "color": self.color, "w": w, "p1": q, "rect": QRectF(q, q)}
        else:
            a = {"t": "blur", "p1": q, "rect": QRectF(q, q), "live": True}
        self.cur, self._mode = a, "draw"

    def _start_text(self, pos):
        px = TEXT_PX[self.level]
        f = QFont()
        f.setPixelSize(px)
        f.setBold(True)
        ed = InlineEdit(self)
        ed.setObjectName("Inline")
        ed.setFont(f)
        ed.setStyleSheet(f"color: {self.color};")
        fm = QFontMetrics(f)
        ed.setFixedHeight(fm.height() + 8)
        ed.setFixedWidth(120)
        ed.move(int(pos.x()) - 6, int(pos.y()) - 4)
        ed.textChanged.connect(lambda t, ed=ed, fm=fm: ed.setFixedWidth(max(120, fm.horizontalAdvance(t) + 32)))
        ed.returnPressed.connect(self._commit_text)
        ed.cancelled.connect(self._cancel_text)
        ed.show()
        ed.setFocus()
        self._editor = ed
        self._editor_meta = (QPointF(pos), self.color, px)

    def _commit_text(self):
        ed = self._editor
        if not ed:
            return
        self._editor = None
        text = ed.text().strip()
        ed.hide()
        ed.deleteLater()
        if text:
            pos, color, px = self._editor_meta
            self.annots.append({"t": "text", "pos": pos, "text": text, "color": color, "px": px})
        self.setFocus()
        self.update()

    def _cancel_text(self):
        ed, self._editor = self._editor, None
        if ed:
            ed.hide()
            ed.deleteLater()
        self.setFocus()

    def keyPressEvent(self, e):
        k, ctrl = e.key(), bool(e.modifiers() & Qt.ControlModifier)
        if k == Qt.Key_Escape:
            self._finish("cancel")
        elif k in (Qt.Key_Return, Qt.Key_Enter):
            self.copy_result()
        elif ctrl and k == Qt.Key_C:
            self.copy_result()
        elif ctrl and k == Qt.Key_S:
            self.save_result()
        elif ctrl and k == Qt.Key_Z:
            self.undo()

    def _pill(self, p, text, x, y):
        f = QFont()
        f.setPointSizeF(9)
        p.setFont(f)
        fm = p.fontMetrics()
        w, h = fm.horizontalAdvance(text) + 22, fm.height() + 12
        if x is None:
            x = (self.width() - w) / 2
        r = QRectF(x, y, w, h)
        p.setPen(QPen(QColor(CURRENT["border"]), 1))
        p.setBrush(QColor(CURRENT["surface"]))
        p.drawRoundedRect(r, 8, 8)
        p.setPen(QColor(CURRENT["fg"]))
        p.drawText(r, Qt.AlignCenter, text)

    def paintEvent(self, _):
        p = QPainter(self)
        p.drawPixmap(0, 0, self.src)

        full = QPainterPath()
        full.addRect(QRectF(self.rect()))
        if self.sel:
            full.addRect(QRectF(self.sel))
        full.setFillRule(Qt.OddEvenFill)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, self._dim))
        p.drawPath(full)
        p.setRenderHint(QPainter.Antialiasing)

        if not self.sel:
            if self.state == "idle":
                self._pill(p, self.L["ov_hint"], None, 36)
            return

        sel = self.sel
        p.save()
        p.setClipRect(sel)
        for a in self.annots + ([self.cur] if self.cur else []):
            draw_annotation(p, a, self.src)
        p.restore()

        p.setPen(QPen(QColor(255, 255, 255, 235), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRect(QRectF(sel).adjusted(-0.5, -0.5, 0.5, 0.5))

        if self.state == "editing" and self.tool == "cursor" and self._mode != "select":
            p.setBrush(QColor(255, 255, 255))
            p.setPen(QPen(QColor(12, 12, 13, 200), 1))
            for x, y in self._handles().values():
                p.drawRoundedRect(QRectF(x - 4, y - 4, 8, 8), 2, 2)

        label = f"{round(sel.width() * self.dpr)} × {round(sel.height() * self.dpr)}"
        y = sel.top() - 34
        self._pill(p, label, sel.left(), y if y > 4 else sel.top() + 8)


class Tr:
    """Мини-миксин: привязка текстов к ключам LANG для смены языка на лету."""

    def _bind(self, w, key, setter="setText"):
        self._tr.append((w, key, setter))
        getattr(w, setter)(self.L[key])
        return w

    def _retranslate_bound(self):
        for w, key, setter in self._tr:
            getattr(w, setter)(self.L[key])


def make_seg(bind, items, current, cb):
    box = QWidget()
    h = QHBoxLayout(box)
    h.setContentsMargins(0, 0, 0, 0)
    h.setSpacing(6)
    grp = QButtonGroup(box)
    grp.setExclusive(True)
    for value, key, literal in items:
        b = QPushButton()
        b.setObjectName("Seg")
        b.setCheckable(True)
        b.setCursor(Qt.PointingHandCursor)
        b.setChecked(value == current)
        if key:
            bind(b, key)
        else:
            b.setText(literal)
        b.clicked.connect(lambda _=False, v=value: cb(v))
        grp.addButton(b)
        h.addWidget(b)
    return box


def pick_folder(parent, start):
    d = QFileDialog.getExistingDirectory(parent, "", start)
    return d or None


def elide(text, width=300):
    return QFontMetrics(QApplication.font()).elidedText(text, Qt.ElideMiddle, width)


class FirstRunDialog(QDialog, Tr):
    def __init__(self, settings):
        super().__init__()
        self.s, self._tr = settings, []
        self.L = LANG[settings["language"]]
        self.setWindowTitle(APP)
        self.setWindowIcon(app_icon())
        self.setFixedSize(440, 540)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        v = QVBoxLayout(self)
        v.setContentsMargins(40, 34, 40, 24)
        v.setSpacing(12)

        t = QLabel(); t.setObjectName("Brand"); t.setAlignment(Qt.AlignCenter); self._bind(t, "first_title")
        h = QLabel(); h.setObjectName("Muted"); h.setAlignment(Qt.AlignCenter); self._bind(h, "first_hint")
        v.addWidget(t); v.addWidget(h); v.addSpacing(8)

        v.addWidget(self._label("language"))
        v.addWidget(make_seg(self._bind, [("ru", None, "Русский"), ("en", None, "English")],
                             self.s["language"], self._set_lang))
        v.addWidget(self._label("theme"))
        v.addWidget(make_seg(self._bind, [("system", "theme_system", None), ("light", "theme_light", None),
                                          ("dark", "theme_dark", None)], self.s["theme"], self._set_theme))

        v.addWidget(self._label("hotkey"))
        row = QHBoxLayout()
        self.hk = HotkeyButton(self.s["hotkey"], self.L)
        self.hk.changed.connect(self._hk_changed)
        hint = QLabel(); hint.setObjectName("Hint"); self._bind(hint, "hotkey_hint")
        hint.setWordWrap(True)
        row.addWidget(self.hk); row.addStretch()
        v.addLayout(row); v.addWidget(hint)

        v.addWidget(self._label("folder"))
        row = QHBoxLayout()
        self.dir_lbl = QLabel(); self.dir_lbl.setObjectName("Muted")
        ch = QPushButton(); ch.setObjectName("Soft"); ch.setCursor(Qt.PointingHandCursor)
        self._bind(ch, "change"); ch.clicked.connect(self._pick)
        row.addWidget(self.dir_lbl, 1); row.addWidget(ch)
        v.addLayout(row)
        self._refresh_dir()

        v.addStretch()
        go = QPushButton(); go.setObjectName("Primary"); go.setCursor(Qt.PointingHandCursor)
        self._bind(go, "first_go"); go.clicked.connect(self._done)
        q = QPushButton(); q.setObjectName("Ghost"); q.setCursor(Qt.PointingHandCursor)
        self._bind(q, "exit"); q.clicked.connect(self.reject)
        v.addWidget(go); v.addWidget(q)

    def _label(self, key):
        l = QLabel(); l.setObjectName("Section"); self._bind(l, key)
        return l

    def _refresh_dir(self):
        self.dir_lbl.setText(elide(self.s["save_dir"], 230))

    def _pick(self):
        d = pick_folder(self, self.s["save_dir"])
        if d:
            self.s["save_dir"] = d
            self._refresh_dir()

    def _hk_changed(self, combo):
        self.s["hotkey"] = combo

    def _set_theme(self, name):
        self.s["theme"] = name
        apply_app_theme(name)

    def _set_lang(self, code):
        self.s["language"] = code
        self.L = LANG[code]
        self._retranslate_bound()
        self.hk.set_lang(self.L)

    def _done(self):
        self.s["first_run_done"] = True
        save_settings(self.s)
        self.accept()


class MainWindow(QMainWindow, Tr):
    def __init__(self, ctrl):
        super().__init__()
        self.ctrl, self.s = ctrl, ctrl.s
        self.L, self._tr, self.switches = ctrl.L, [], []
        self.setWindowTitle(APP)
        self.setWindowIcon(app_icon())
        self.setMinimumSize(560, 600)
        self.resize(600, 720)
        self._build()

    def _build(self):
        root = QWidget()
        self.setCentralWidget(root)
        v = QVBoxLayout(root)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        top = QWidget()
        t = QHBoxLayout(top)
        t.setContentsMargins(32, 24, 32, 0)
        t.setSpacing(8)
        brand = QLabel(APP); brand.setObjectName("Brand")
        ver = QLabel(VERSION); ver.setObjectName("Muted")
        t.addWidget(brand); t.addSpacing(2); t.addWidget(ver); t.addStretch()
        self.btn = QPushButton(); self.btn.setObjectName("Primary")
        self.btn.setCursor(Qt.PointingHandCursor); self.btn.setMinimumWidth(140)
        self._bind(self.btn, "capture")
        self.btn.clicked.connect(lambda: self.ctrl.start_capture(True))
        t.addWidget(self.btn)
        v.addWidget(top)

        sep = QWidget()
        sl = QHBoxLayout(sep)
        sl.setContentsMargins(32, 14, 32, 0)
        sl.addWidget(_hline())
        v.addWidget(sep)

        sc = QScrollArea(); sc.setWidgetResizable(True)
        inner = QWidget(); l = QVBoxLayout(inner)
        l.setContentsMargins(32, 18, 40, 28); l.setSpacing(12)
        sc.setWidget(inner)
        v.addWidget(sc, 1)
        s = self.s

        self._section(l, "sec_hotkey")
        self.hk = HotkeyButton(s["hotkey"], self.L)
        self.hk.recording_changed.connect(self.ctrl.hotkey_recording)
        self.hk.changed.connect(lambda c: self._hotkey_changed("hotkey", self.hk, c))
        self._row(l, "hotkey", self.hk, "hotkey_hint")
        self.hk_msg = QLabel(); self.hk_msg.setObjectName("Hint")
        l.addWidget(self.hk_msg)
        l.addSpacing(10)

        self._section(l, "sec_appearance")
        self._row(l, "theme", make_seg(self._bind, [("system", "theme_system", None), ("light", "theme_light", None),
                                                    ("dark", "theme_dark", None)], s["theme"], self._set_theme))
        self._row(l, "language", make_seg(self._bind, [("ru", None, "Русский"), ("en", None, "English")],
                                          s["language"], self._set_lang))
        l.addSpacing(10)

        self._section(l, "sec_save")
        row = QHBoxLayout()
        col = QVBoxLayout(); col.setSpacing(0)
        lbl = QLabel(); self._bind(lbl, "folder")
        self.dir_lbl = QLabel(); self.dir_lbl.setObjectName("Hint")
        col.addWidget(lbl); col.addWidget(self.dir_lbl)
        ch = QPushButton(); ch.setObjectName("Soft"); ch.setCursor(Qt.PointingHandCursor)
        self._bind(ch, "change"); ch.clicked.connect(self._pick_dir)
        row.addLayout(col, 1); row.addWidget(ch)
        l.addLayout(row)
        self._refresh_dir()
        for key in ("autocopy", "notify"):
            self._switch_row(l, key)
        l.addSpacing(10)

        self._section(l, "sec_behavior")
        for key in ("to_tray", "start_hidden"):
            self._switch_row(l, key)
        l.addStretch()

    def _section(self, layout, key):
        lbl = QLabel(); lbl.setObjectName("Section"); self._bind(lbl, key)
        layout.addWidget(lbl)

    def _row(self, layout, key, widget, hint_key=None):
        row = QHBoxLayout()
        col = QVBoxLayout(); col.setSpacing(0)
        lbl = QLabel(); self._bind(lbl, key); col.addWidget(lbl)
        if hint_key:
            h = QLabel(); h.setObjectName("Hint"); self._bind(h, hint_key); col.addWidget(h)
        row.addLayout(col, 1); row.addWidget(widget)
        layout.addLayout(row)

    def _switch_row(self, layout, key):
        sw = Switch(bool(self.s.get(key)))
        sw.toggled.connect(lambda v, k=key: self._set(k, bool(v)))
        self.switches.append(sw)
        self._row(layout, key, sw)

    def _set(self, key, value):
        self.s[key] = value
        save_settings(self.s)

    def _flash(self, key, error=False):
        self.hk_msg.setObjectName("Err" if error else "Hint")
        _repolish(self.hk_msg)
        self.hk_msg.setText(self.L[key])
        QTimer.singleShot(2500, lambda: self.hk_msg.setText(""))

    def _refresh_dir(self):
        self.dir_lbl.setText(elide(self.s["save_dir"], 300))

    def _hotkey_changed(self, which, btn, combo):
        self._set(which, combo)
        if self.ctrl.set_hotkey(which, combo):
            self._flash("saved")
        else:
            self._flash("no_pynput" if not HAVE_PYNPUT else "hk_err", True)

    def _pick_dir(self):
        d = pick_folder(self, self.s["save_dir"])
        if d:
            self._set("save_dir", d)
            self._refresh_dir()

    def _set_theme(self, name):
        self._set("theme", name)
        apply_app_theme(name)
        for sw in self.switches:
            sw.update()

    def _set_lang(self, code):
        self._set("language", code)
        self.ctrl.set_language(code)

    def retranslate(self, L):
        self.L = L
        self._retranslate_bound()
        self.hk.set_lang(L)

    def closeEvent(self, e):
        if self.s.get("to_tray") and QSystemTrayIcon.isSystemTrayAvailable():
            e.ignore()
            self.hide()
        else:
            e.accept()
            QApplication.quit()


class Controller(QObject):
    def __init__(self, settings):
        super().__init__()
        self.s = settings
        self.L = LANG[settings["language"]]
        self.overlay, self._capturing, self._restore = None, False, False

        self.win = MainWindow(self)
        self.hk = HotkeyManager(self)
        self.hk.triggered.connect(lambda: self.start_capture(False))
        self.hk.set(self.s["hotkey"])

        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(app_icon(), self)
            self.tray.setToolTip(APP)
            self.menu = QMenu()
            self.a_open, self.a_cap, self.a_quit = QAction(), QAction(), QAction()
            self.a_open.triggered.connect(self.show_window)
            self.a_cap.triggered.connect(lambda: self.start_capture(False))
            self.a_quit.triggered.connect(QApplication.quit)
            for a in (self.a_cap, self.a_open):
                self.menu.addAction(a)
            self.menu.addSeparator()
            self.menu.addAction(self.a_quit)
            self.tray.setContextMenu(self.menu)
            self.tray.activated.connect(self._tray_clicked)
            self._tray_texts()
            self.tray.show()

    def _tray_texts(self):
        if self.tray:
            self.a_open.setText(self.L["tray_open"])
            self.a_cap.setText(self.L["tray_capture"])
            self.a_quit.setText(self.L["tray_quit"])

    def _tray_clicked(self, reason):
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.show_window()

    def show_window(self):
        self.win.show()
        self.win.raise_()
        self.win.activateWindow()

    def set_language(self, code):
        self.L = LANG[code]
        self.win.retranslate(self.L)
        self._tray_texts()

    def set_hotkey(self, which, combo):
        return self.hk.set(combo)

    def hotkey_recording(self, on):
        self.hk.pause() if on else self.hk.resume()

    def notify(self, text):
        if self.tray and self.s.get("notify"):
            self.tray.showMessage(APP, text, QSystemTrayIcon.NoIcon, 2500)

    def start_capture(self, from_button=False):
        if self._capturing:
            return
        self._capturing = True
        self._restore = self.win.isVisible()
        if self._restore:
            self.win.hide()
        QTimer.singleShot(240 if self._restore else 40, self._grab)

    def _grab(self):
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        pix = screen.grabWindow(0)
        g = screen.geometry()
        if g.width():
            pix.setDevicePixelRatio(pix.width() / g.width())
        self.overlay = Overlay(pix, screen, self.L, self.s)
        self.overlay.done.connect(self._on_done)
        self.overlay.show_capture()

    def _on_done(self, action, path):
        restore = self._restore
        self.overlay, self._capturing, self._restore = None, False, False
        if action == "copy":
            self.notify(self.L["copied"])
        elif action == "save":
            self.notify(self.L["saved_to"].format(p=path))
        elif action == "error":
            self.notify(self.L["save_err"])
        if restore and action not in ("copy", "save"):
            self.show_window()


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    QApplication.setAttribute(Qt.AA_MacDontSwapCtrlAndMeta, True)
    app = QApplication(sys.argv)
    app.setApplicationName(APP)
    app.setWindowIcon(app_icon())
    app.setQuitOnLastWindowClosed(False)

    s = load_settings()
    apply_app_theme(s["theme"])
    if not s.get("first_run_done"):
        if FirstRunDialog(s).exec_() != QDialog.Accepted:
            return 0
        apply_app_theme(s["theme"])

    ctrl = Controller(s)
    if not (s.get("start_hidden") and ctrl.tray):
        ctrl.show_window()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
