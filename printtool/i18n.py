"""Languages for every tool, one format: A tool's assets/lang/en.yaml gives each text an id and its English (US); every other language is a file of the same ids in its own words:

    name: বাংলা
    strings:
      file: ফাইল
      copy_name: "{name} কপি"      # {...}: a part that changes

tid("copy_name", name="a.txt") looks a text up by id. Older files keyed by the English words themselves are still read.

This file holds no name of any tool: A tool calls configure(its assets/lang folder) first, then use() or install(). One copy of this file lives in each tool's package (a test keeps them alike).

Shipped files are in the configured folder; a file of one's own (or an edited copy of a shipped one) goes in the "lang" folder beside the settings, and wins. gettext .po files (msgid / msgstr) are read too.

The words on screen are swapped as they appear (menus, buttons, labels, tooltips, titles, messages), so the code keeps its English; a word with no translation stays English. write_template() saves every word seen so far, ready to fill in.
"""

from __future__ import annotations

import re
from pathlib import Path

BASE = "en-US"
_table: dict[str, str] = {}
_patterns: list[tuple[re.Pattern, str, list[str]]] = []
_seen: set[str] = set()
_code = [BASE]
_SRC = "i18n_src"  # a widget's or action's own English, kept to swap back
_english: dict[str, str] = {}  # id -> English (US), from assets/lang/en.yaml


def english_ids() -> dict[str, str]:
    """id -> English (US), read once from the shipped en.yaml."""
    if not _english:
        f = shipped_dir() / "en.yaml"
        if f.is_file():
            _english.update(_read(f)[1])
    return _english


_shipped: list[Path] = [Path(__file__).parent / "assets" / "lang"]


def configure(shipped: Path) -> None:
    """The tool's folder of shipped language files (call before use())."""
    _shipped[0] = Path(shipped)
    _english.clear()


def shipped_dir() -> Path:
    return _shipped[0]


def user_dir(config_dir: Path) -> Path:
    return config_dir / "lang"


def _read(path: Path) -> tuple[str, dict]:
    if path.suffix == ".po":
        strings, msgid = {}, None
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r'(msgid|msgstr)\s+"(.*)"\s*$', line)
            if m:
                text = m.group(2).encode("utf-8").decode("unicode_escape").encode("latin-1").decode("utf-8")
                if m.group(1) == "msgid":
                    msgid = text
                elif msgid and text:
                    strings[msgid] = text
        return path.stem, strings
    import yaml

    data = yaml.load(path.read_text(encoding="utf-8"), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader)) or {}  # libyaml's reader where there is one: ten times faster
    return str(data.get("name") or path.stem), {str(k): str(v) for k, v in (data.get("strings") or {}).items() if v}


def _name_of(path: Path) -> str:
    """A language's own name without reading all its words: The first line of a YAML file ("name: ..."); the whole file only when it is not there."""
    if path.suffix != ".po":
        with path.open(encoding="utf-8") as f:
            first = f.readline().strip()
        if first.startswith("name:"):
            name = first[5:].strip().strip("'\"")
            if name:
                return name
    return _read(path)[0]


def languages(config_dir: Path | None) -> dict[str, tuple[str, Path | None]]:
    """code -> (name, file): English (US) first, then shipped, then one's own."""
    found: dict[str, tuple[str, Path | None]] = {BASE: ("English (US)", None)}
    dirs = [shipped_dir()] + ([user_dir(config_dir)] if config_dir else [])
    for d in dirs:
        if d.is_dir():
            for f in sorted(d.iterdir()):
                if f.suffix in (".yaml", ".yml", ".po") and f.stem != "en":
                    try:
                        found[f.stem] = (_name_of(f), f)
                    except Exception:  # a broken file is skipped, not fatal
                        continue
    return dict(sorted(found.items(), key=lambda kv: (not kv[0].startswith("en"), kv[0] != BASE, kv[0])))


def use(code: str, config_dir: Path | None = None) -> None:
    """Loads a language (its shipped words, then one's own file over them)."""
    _table.clear()
    _patterns.clear()
    _code[0] = code
    if code == BASE:
        return
    for d in [shipped_dir()] + ([user_dir(config_dir)] if config_dir else []):
        for ext in (".yaml", ".yml", ".po"):
            f = d / (code + ext)
            if f.is_file():
                try:
                    ids = english_ids()
                    # An id becomes its English words, which the screen shows and the swap looks up; an older file's English key stays as it is.
                    _table.update({ids.get(k, k): v for k, v in _read(f)[1].items()})
                except Exception:
                    pass
    for src, dst in _table.items():
        if "{" in src:
            names = re.findall(r"\{(\w+)\}", src)
            # {n} is a count, digits only ("Newest files" is not "{n} files");
            # any other part ({name}, {path}) may be any text.
            rx = "^" + re.sub(r"\\\{(\w+)\\\}", lambda m: r"([\d০-৯]+\+?)" if m.group(1) == "n" else "(.+?)",
                              re.escape(src)) + "$"
            _patterns.append((re.compile(rx, re.DOTALL), dst, names))


def tid(key: str, **values) -> str:
    """The text of an id in the language in use, with its parts ({name}, {n}) filled in; the id itself when it is unknown."""
    text = t(english_ids().get(key, key))
    for k, v in values.items():
        text = text.replace("{" + k + "}", digits(str(v)) if k == "n" else str(v))
    return text


def every_text(key: str) -> set[str]:
    """An id's text in every language there is (English and each shipped or own file), lower-cased: so a search or a sort works on the value, whichever language it was typed in."""
    out = {english_ids().get(key, key).lower()}
    for d in [shipped_dir()]:
        for f in d.glob("*.yaml"):
            try:
                v = _read(f)[1].get(key)
            except Exception:  # noqa: BLE001 - a broken file
                continue
            if v:
                out.add(str(v).lower())
    return out


def current() -> str:
    return _code[0]


def t(text: str) -> str:
    """`text` in the language in use (keeping an accelerator & and a shortcut after a tab)."""
    if not text:
        return text
    head, tab, keys = text.partition("\t")
    plain = head.replace("&", "")
    _seen.add(plain)
    if _code[0] == BASE:
        return text
    out = _table.get(plain)
    if out is None:
        for rx, dst, names in _patterns:
            m = rx.match(plain)
            if m:
                out = dst
                for n, v in zip(names, m.groups()):
                    v2 = digits(v) if n == "n" else _table.get(v, v)
                    out = out.replace("{" + n + "}", v2)
                break
    if out is None:
        # A shortcut in brackets after the words ("Search (Ctrl+F)"): the words translated, the keys kept as they are.
        m = re.match(r"^(.*\S) \(((?:Ctrl|Alt|Shift|F\d|Esc|Del)[^()]*)\)$", plain)
        if m and m.group(1) in _table:
            out = f"{_table[m.group(1)]} ({m.group(2)})"
    if out is None:
        return text
    return out + tab + keys


def write_template(path: Path, code: str, name: str) -> Path:
    """Every word seen so far (and those already translated), to fill in."""
    import yaml

    have = dict(_table)
    if path.is_file():  # one's own words already there stay
        try:
            have.update({k: v for k, v in _read(path)[1].items() if v})
        except Exception:
            pass
    by_english = {v: k for k, v in english_ids().items()}
    rows = {by_english.get(s, s): have.get(s, "") for s in sorted(_seen | set(have)) if s.strip() and not s.isdigit()}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Fill in each word after the colon; leave it empty to keep the English.\n"
                    + yaml.safe_dump({"name": name, "strings": rows}, allow_unicode=True, sort_keys=False, width=200),
                    encoding="utf-8")
    return path



def _swap(obj, get, put, slot: str) -> None:
    src = obj.property(_SRC + slot)
    shown = obj.property(_SRC + slot + "_shown")
    current = get()
    if src is None or current not in (src, shown):
        src = current  # set anew by the code since: the new English
    if not src:
        return
    new = t(src)
    obj.setProperty(_SRC + slot, src)
    obj.setProperty(_SRC + slot + "_shown", new)
    if new != current:
        put(new)


def translate_widget(w) -> None:
    from PySide6.QtWidgets import (
        QAbstractButton,
        QComboBox,
        QDockWidget,
        QGroupBox,
        QLabel,
        QLineEdit,
        QMenu,
        QMenuBar,
        QTabBar,
    )

    if isinstance(w, QMenuBar):
        for a in w.actions():
            if a.text():
                _swap(a, a.text, a.setText, "text")
    if isinstance(w, QDockWidget) and w.windowTitle():
        _swap(w, w.windowTitle, w.setWindowTitle, "title")

    if w.toolTip():
        _swap(w, w.toolTip, w.setToolTip, "tip")
    if w.isWindow() and w.windowTitle():
        _swap(w, w.windowTitle, w.setWindowTitle, "title")
    if isinstance(w, QLabel) and w.text() and not w.text().lstrip().startswith("<") and not w.property("no_tr") or isinstance(w, QAbstractButton) and w.text() and not w.property("no_tr"):
        _swap(w, w.text, w.setText, "text")
    elif isinstance(w, QGroupBox) and w.title():
        _swap(w, w.title, w.setTitle, "text")
    elif isinstance(w, QLineEdit) and w.placeholderText():
        _swap(w, w.placeholderText, w.setPlaceholderText, "ph")
    elif isinstance(w, QMenu):
        if w.title():
            _swap(w, w.title, w.setTitle, "text")
        for a in w.actions():
            if a.text():
                _swap(a, a.text, a.setText, "text")
            if a.toolTip() and a.toolTip() != a.text():
                pass
    elif isinstance(w, QTabBar):
        # A tab bar marked "folder_tabs" holds names, not words; any other holds words.
        holder = w.parentWidget()
        if holder is None or not holder.property("folder_tabs"):
            src = getattr(w, "_src_texts", None)
            if src is None or len(src) != w.count():
                src = [w.tabText(i) for i in range(w.count())]
                w._src_texts = src
            for i, text in enumerate(src):
                if t(text) != w.tabText(i):
                    w.setTabText(i, t(text))
    elif isinstance(w, QComboBox) and not w.isEditable():
        for i in range(w.count()):
            src = w.itemData(i, 0x0101)  # Qt.UserRole + 1: its English
            if src is None:
                src = w.itemText(i)
                w.setItemData(i, src, 0x0101)
            if t(src) != w.itemText(i):
                w.setItemText(i, t(src))


class _Watcher:
    """Swaps each widget's words when it is shown (and a menu's when it opens), so whatever the code sets, the screen shows the language."""

    def __init__(self, app) -> None:
        from PySide6.QtCore import QEvent, QObject

        class F(QObject):
            def eventFilter(self, obj, event):
                if _code[0] != BASE and event.type() in (QEvent.Show, QEvent.ToolTip) and obj.isWidgetType():
                    try:
                        translate_widget(obj)
                    except RuntimeError:
                        pass
                return False

        self.f = F(app)
        app.installEventFilter(self.f)


_watcher = []


def install(app, code: str, config_dir: Path | None = None) -> None:
    use(code, config_dir)
    if not _watcher:
        _watcher.append(_Watcher(app))
    retranslate_all(app)


def retranslate_all(app) -> None:
    """Every widget and menu bar now (after the language changed)."""
    from PySide6.QtWidgets import QMenuBar

    for w in app.allWidgets():
        try:
            if isinstance(w, QMenuBar):
                for a in w.actions():
                    if a.text():
                        _swap(a, a.text, a.setText, "text")
            translate_widget(w)
        except RuntimeError:
            pass


def by_name(words: list) -> list:
    """Words in the order of their names in the language shown (an alphabetical list stays alphabetical after translation)."""
    from PySide6.QtCore import QCollator, QLocale

    loc = QLocale(_code[0].replace("-", "_")) if _code[0] != BASE else QLocale(QLocale.English)
    col = QCollator(loc)
    col.setCaseSensitivity(__import__("PySide6.QtCore", fromlist=["Qt"]).Qt.CaseInsensitive)
    from functools import cmp_to_key

    return sorted(words, key=cmp_to_key(lambda a, b: col.compare(t(a), t(b))))


# Languages that write numbers in their own digits (counts, sizes, dates;
# never inside a file's name).
NATIVE_DIGITS = {"bn": "\u09e6\u09e7\u09e8\u09e9\u09ea\u09eb\u09ec\u09ed\u09ee\u09ef"}


def digits(text: str) -> str:
    """Numbers in the language's own digits (Bengali: \u09ea\u099f\u09bf)."""
    own = NATIVE_DIGITS.get(_code[0])
    if not own or not text:
        return text
    return text.translate({ord("0") + k: own[k] for k in range(10)})


def locale():
    """Qt's locale for the language in use (month names, date order)."""
    from PySide6.QtCore import QLocale

    return QLocale(_code[0].replace("-", "_")) if _code[0] != BASE else QLocale(QLocale.English, QLocale.UnitedStates)


_date_hook: list = [None]


def date_hook(fn) -> None:
    """A tool's own text for some dates: fn(dt) returns a text, or None to let the language write the date."""
    _date_hook[0] = fn


def date_text(dt, fmt=None) -> str:
    """A date and time as the language writes it."""
    from PySide6.QtCore import QLocale

    if _date_hook[0] is not None:
        own = _date_hook[0](dt)
        if own is not None:
            return own

    loc = locale()
    if fmt and not _code[0].startswith("en"):
        # Other languages: their own order of day, month and year.
        out = loc.toString(dt, QLocale.ShortFormat) if "H" in fmt else loc.toString(dt.date(), QLocale.ShortFormat)
    else:
        out = loc.toString(dt, fmt) if fmt else loc.toString(dt, QLocale.ShortFormat)
    for old, new in DAY_HALVES.get(_code[0], ()):
        out = out.replace(old, new)
    return digits(out)


# Before and after noon in a language's own words (whatever the system's locale says).
DAY_HALVES = {"bn": (("AM", "পূর্বাহ্ন"), ("PM", "অপরাহ্ন"), ("am", "পূর্বাহ্ন"), ("pm", "অপরাহ্ন"),
                     ("পূর্বাহ্ণ", "পূর্বাহ্ন"), ("অপরাহ্ণ", "অপরাহ্ন"))}


# A language's own letters: a font that draws them well, and a little larger (their details show); Latin keeps the chosen font. A font chosen in Look wins.
LANG_FONTS = {"bn": ("Kalpurush", 2), "kn": ("Nirmala UI", 1), "te": ("Nirmala UI", 1)}


def apply_font(font):
    """The application font for the language in use (a copy)."""
    from PySide6.QtGui import QFont

    own = LANG_FONTS.get(_code[0])
    if not own:
        return font
    f = QFont(font)
    f.setFamilies([font.family(), own[0]])
    if f.pointSizeF() > 0:
        f.setPointSizeF(f.pointSizeF() + own[1])
    return f


# Units of size in a language's own short forms (Bengali marks a short form with a visarga: কিঃ বাঃ for kilobyte).
UNITS = {"bn": {"B": "বাঃ", "KB": "কিঃ বাঃ", "MB": "মেঃ বাঃ", "GB": "গিঃ বাঃ", "TB": "টেঃ বাঃ"}}


def unit(u: str) -> str:
    return UNITS.get(_code[0], {}).get(u, u)
