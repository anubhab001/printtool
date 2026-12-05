import os
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
LANG = ROOT / "printtool" / "gui" / "assets" / "lang"


def _strings(code):
    return yaml.safe_load((LANG / f"{code}.yaml").read_text(encoding="utf-8"))["strings"]


def test_shared_module_matches_the_tools_copy():
    shared = ROOT / "shared" / "i18n.py"
    if not shared.is_file():
        pytest.skip("only the tool's copy is here")
    assert shared.read_text(encoding="utf-8") == (ROOT / "printtool" / "i18n.py").read_text(encoding="utf-8")


def test_shared_module_names_no_tool():
    text = (ROOT / "printtool" / "i18n.py").read_text(encoding="utf-8").lower()
    for name in ("rill", "printtool", "tabbedfm", "elysium", "ipresent"):
        assert name not in text


def test_every_id_is_in_each_language_file():
    en, bn = _strings("en"), _strings("bn")
    assert set(en) == set(bn)
    assert all(v.strip() for v in bn.values())


def test_parts_that_change_are_kept_in_translations():
    en, bn = _strings("en"), _strings("bn")
    for key, text in en.items():
        assert set(re.findall(r"\{(\w+)\}", text)) == set(re.findall(r"\{(\w+)\}", bn[key])), key


def test_every_id_used_in_the_code_exists():
    en = _strings("en")
    used = set()
    for path in [p for p in (ROOT / "printtool").rglob("*.py") if p.name != "i18n.py"]:
        used |= set(re.findall(r"\btid\(\s*\"(\w+)\"", path.read_text(encoding="utf-8")))
    for word in ("file", "page", "sheet", "printer"):
        used.add(f"n_{word}")
    used |= {f"status_{s}" for s in ("pending", "printing", "done", "failed", "cancelled")}
    assert used - set(en) == set()


@pytest.fixture
def window(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    from printtool.gui.app import MainWindow

    w = MainWindow()
    yield w
    w.close()


def test_every_text_on_screen_is_in_the_english_file(window):
    from PySide6.QtGui import QAction
    from PySide6.QtWidgets import QAbstractButton, QComboBox, QGroupBox, QLabel, QTabWidget

    known = set(_strings("en").values())
    missing = set()

    def check(text):
        text = (text or "").replace("&", "").split("\t")[0]
        if text.strip() and not text.strip().isdigit() and not text.startswith("<img") and text not in known:
            missing.add(text)

    for root in (window, window.settings_widget._advanced):
        for a in root.findChildren(QAction):
            if a.property("no_tr"):
                continue
            check(a.text())
            check(a.toolTip() if a.toolTip() not in (a.text(), a.text().rstrip(".")) else "")
        for w in root.findChildren(QLabel):
            if not w.property("no_tr") and w is not window.queue_stats_label and w is not window.advanced_stats_label and w is not window.now_printing:
                check(w.text())
        for w in root.findChildren(QAbstractButton):
            check(w.text())
        for w in root.findChildren(QGroupBox):
            check(w.title())
        for w in root.findChildren(QTabWidget):
            for i in range(w.count()):
                check(w.tabText(i))
        for w in root.findChildren(QComboBox):
            if w is window.settings_widget.printer_combo or w.count() and w.itemIcon(0).availableSizes():
                continue
            for i in range(w.count()):
                if not w.itemText(i).isdigit():
                    check(w.itemText(i))
    missing.discard("printtool")
    assert missing == set()


def test_bengali_shows_on_screen_and_counts(window):
    from printtool import i18n

    try:
        i18n.use("bn")
        assert i18n.t("Print all") == "সব মুদ্রণ"
        assert i18n.tid("n_file", n=3) == "ফাইল: ৩"
        assert i18n.tid("log_done") == "সম্পন্ন।"
    finally:
        i18n.use("en-US")
    assert i18n.t("Print all") == "Print all"


def test_language_menu_lists_english_and_bengali(window):
    names = [a.text() for a in window._language_menu.actions() if a.isCheckable()]
    assert names[0] == "English (US)" and "বাংলা" in names


def test_ellipsis_only_on_window_opening_items(window):
    from PySide6.QtGui import QAction

    dots = {a.text().replace("&", "") for a in window.findChildren(QAction) if a.text().endswith("...")}
    for must in ("Log...", "Guide...", "Keyboard shortcut...", "Include files..."):
        assert must in dots
    for never in ("Print blank page", "Print test page", "Two-sided on a one-sided printer"):
        assert never + "..." not in dots


def test_counted_texts_have_one_form_in_the_singular():
    """No plural ids: a count reads "Files: 3" for every number (and in languages without a plural)."""
    en = _strings("en")
    assert not [k for k in en if re.fullmatch(r"n_\w+s", k)]
    for word in ("file", "page", "sheet", "printer"):
        assert en[f"n_{word}"] == f"{word.capitalize()}s: {{n}}"
