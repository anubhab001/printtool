"""The windows of the signature and the watermark, off screen: click to place, drag a corner to size, the pages chosen, the preset kept, the preview that shows the printed result."""

import sys

import pytest
from PIL import Image
from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from pypdf import PdfWriter

from printtool.core import marks, settings


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication(sys.argv)


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "settings_path", lambda: tmp_path / "settings.yaml")
    return tmp_path


def _png(tmp_path):
    p = tmp_path / "sig.png"
    Image.new("RGBA", (200, 80), (0, 0, 200, 255)).save(p)
    return str(p)


def _pdf(tmp_path, n=3):
    p = tmp_path / "doc.pdf"
    w = PdfWriter()
    for _ in range(n):
        w.add_blank_page(width=595, height=842)
    with p.open("wb") as f:
        w.write(f)
    return str(p)


def test_click_places_drag_moves_and_a_corner_sizes(app, home):
    from printtool.gui.marks_dialog import SignatureDialog

    dlg = SignatureDialog(None, {"image": _png(home), "x": 0.05, "y": 0.05, "width": 0.2}, _pdf(home))
    dlg.resize(700, 650)
    dlg.show()
    app.processEvents()
    c = dlg.canvas
    area = c._area()
    # a click puts the centre there
    target = QPointF(area.left() + area.width() * 0.6, area.top() + area.height() * 0.7)
    QTest.mouseClick(c, Qt.LeftButton, Qt.NoModifier, target.toPoint())
    r = c.rect_px()
    assert abs(r.center().x() - target.x()) < 3 and abs(r.center().y() - target.y()) < 3
    # a corner dragged outward makes it larger and keeps its shape
    before = c.width_frac
    corner = c._corners()["br"].toPoint()
    QTest.mousePress(c, Qt.LeftButton, Qt.NoModifier, corner)
    QTest.mouseMove(c, corner + __import__("PySide6.QtCore", fromlist=["QPoint"]).QPoint(40, 40))
    QTest.mouseRelease(c, Qt.LeftButton, Qt.NoModifier, corner + __import__("PySide6.QtCore", fromlist=["QPoint"]).QPoint(40, 40))
    assert c.width_frac > before
    assert c.rect_px().height() / c.rect_px().width() == pytest.approx(80 / 200, rel=0.02)
    # the pages
    dlg.last_radio.setChecked(True)
    place = dlg.place()
    assert place.pages == "last" and place.width == pytest.approx(c.width_frac) and 0 <= place.x <= 1 and 0 <= place.y <= 1
    dlg.this_radio.setChecked(True)
    dlg._go(1)
    assert dlg.pages == 3 and dlg.place().pages == "this" and dlg.place().page == 2
    dlg.close()


def test_a_jpg_asks_for_white_to_transparent_and_the_preset_is_kept(app, home, monkeypatch):
    from PySide6.QtWidgets import QFileDialog, QInputDialog

    from printtool.gui.marks_dialog import SignatureDialog

    jpg = home / "scan.jpg"
    Image.new("RGB", (80, 30), (250, 250, 250)).save(jpg)
    dlg = SignatureDialog(None, None, None)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(jpg), ""))
    dlg._pick()
    assert dlg.white.isChecked() and dlg.place().white_to_transparent  # a scan: offered at once
    monkeypatch.setattr(QInputDialog, "getText", lambda *a, **k: ("mine", True))
    dlg.canvas.x, dlg.canvas.y, dlg.canvas.width_frac = 0.4, 0.5, 0.3
    dlg.preset_combo.parent()  # the combo exists
    save = [b for b in dlg.findChildren(__import__("PySide6.QtWidgets", fromlist=["QPushButton"]).QPushButton) if b.text() in ("Save", "সংরক্ষণ")][0]
    save.click()
    kept = settings.load_defaults()["signature_presets"]["mine"]
    assert kept["x"] == 0.4 and kept["width"] == 0.3 and kept["white_to_transparent"] is True
    # a new window offers it
    again = SignatureDialog(None, None, None)
    assert again.preset_combo.findData("mine") >= 0
    again._apply(kept)
    assert again.canvas.x == 0.4 and again.image == str(jpg)


def test_the_watermark_window_previews_what_prints(app, home):
    from printtool.gui.marks_dialog import WatermarkDialog

    dlg = WatermarkDialog(None, {"text": "DRAFT", "opacity": 0.6, "scale": 0.8}, _pdf(home, 2))
    app.processEvents()
    img = dlg.view.pixmap().toImage()
    dark = sum(1 for x in range(0, img.width(), 2) for y in range(0, img.height(), 2) if img.pixelColor(x, y).red() < 235)
    assert dark > 50  # the text is on the previewed page
    m = dlg.mark()
    assert m.text == "DRAFT" and m.angle is None and m.opacity == pytest.approx(0.6)
    dlg.diagonal.setChecked(False)
    dlg.angle.setValue(30)
    assert dlg.mark().angle == 30
    dlg.text.setText("")
    assert dlg.mark() is None  # nothing to draw


def test_the_settings_carry_both_marks(app, home):
    from printtool.gui.widgets import SettingsWidget

    w = SettingsWidget([])
    place = marks.SignaturePlace(image=_png(home), x=0.2, y=0.3, width=0.3, pages="last").to_dict()
    mark = marks.Watermark(text="X").to_dict()
    from printtool.core.models import PrintSettings

    w.load_settings(PrintSettings(signature_place=place, watermark=mark))
    got = w.to_settings()
    assert got.signature_place == place and got.watermark == mark and got.signature is None
    assert got.clone().watermark == mark
    w.watermark_check.setChecked(False)
    assert w.to_settings().watermark is None
