"""Windows for the marks of a printed page: Signature (the picture, placed and sized by mouse on a preview of a page) and Watermark (picture or text behind each page, with a preview made by the same code that prints). QtPdf is loaded when one of them opens, not at start."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog, QFormLayout, QHBoxLayout,
                               QInputDialog, QLabel, QLineEdit, QPushButton, QRadioButton, QSlider, QSpinBox, QVBoxLayout, QWidget)

from ..core import marks, settings
from ..i18n import t

A4 = (595.0, 842.0)
HANDLE = 9


def page_image(path: str | None, page: int, height: int) -> tuple[QImage, int]:
    """(the page drawn on white `height` pixels tall, the number of pages). Without a PDF: a blank A4 page, one page."""
    if path and Path(path).suffix.lower() == ".pdf" and Path(path).is_file():
        try:
            from PySide6.QtPdf import QPdfDocument

            doc = QPdfDocument(None)
            doc.load(str(path))
            n = doc.pageCount()
            if n > 0:
                page = max(0, min(page, n - 1))
                size = doc.pagePointSize(page)
                w = max(1, int(height * size.width() / size.height()))
                shot = doc.render(page, QSize(w, height))
                out = QImage(shot.size(), QImage.Format_RGB32)
                out.fill(QColor("white"))
                p = QPainter(out)
                p.drawImage(0, 0, shot)
                p.end()
                return out, n
        except Exception:  # noqa: BLE001 - a file that does not open: the blank page stands in
            pass
    out = QImage(int(height * A4[0] / A4[1]), height, QImage.Format_RGB32)
    out.fill(QColor("white"))
    return out, 1


class PlaceCanvas(QWidget):
    """A page with the signature on it: click to put its centre there, drag it to move, drag a corner to size it (the picture's shape stays)."""

    changed = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.page = QImage()
        self.picture = QPixmap()
        self.x, self.y, self.width_frac = 0.05, 0.88, 0.25  # as in core/marks.SignaturePlace
        self._drag = None  # ("move", offset) or ("size", fixed corner)
        self.setMinimumSize(300, 400)
        self.setMouseTracking(True)
        self.setCursor(Qt.CrossCursor)

    def set_page(self, img: QImage) -> None:
        self.page = img
        self.update()

    def set_picture(self, path: str | None) -> None:
        self.picture = QPixmap(path) if path else QPixmap()
        self.update()

    def _area(self) -> QRectF:
        if self.page.isNull():
            return QRectF(0, 0, self.width(), self.height())
        ratio = self.page.width() / self.page.height()
        h = self.height() - 8
        w = h * ratio
        if w > self.width() - 8:
            w = self.width() - 8
            h = w / ratio
        return QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)

    def _aspect(self) -> float:
        return self.picture.height() / self.picture.width() if not self.picture.isNull() and self.picture.width() else 0.4

    def rect_px(self) -> QRectF:
        a = self._area()
        w = self.width_frac * a.width()
        return QRectF(a.left() + self.x * a.width(), a.top() + self.y * a.height(), w, w * self._aspect())

    def _corners(self) -> dict[str, QPointF]:
        r = self.rect_px()
        return {"tl": r.topLeft(), "tr": r.topRight(), "bl": r.bottomLeft(), "br": r.bottomRight()}

    def _corner_at(self, pos: QPointF) -> str | None:
        for name, c in self._corners().items():
            if abs(pos.x() - c.x()) <= HANDLE and abs(pos.y() - c.y()) <= HANDLE:
                return name
        return None

    def _store(self, r: QRectF) -> None:
        a = self._area()
        self.width_frac = max(0.03, min(1.0, r.width() / a.width()))
        self.x = (r.left() - a.left()) / a.width()
        self.y = (r.top() - a.top()) / a.height()
        self.x = max(0.0, min(self.x, 1.0 - self.width_frac))
        self.y = max(0.0, self.y)
        self.changed.emit()
        self.update()

    def mousePressEvent(self, e) -> None:  # noqa: N802 - Qt override
        pos = e.position()
        corner = self._corner_at(pos)
        r = self.rect_px()
        if corner:
            opposite = {"tl": "br", "tr": "bl", "bl": "tr", "br": "tl"}[corner]
            self._drag = ("size", self._corners()[opposite], opposite)
        elif r.contains(pos):
            self._drag = ("move", pos - r.topLeft())
        else:  # a click puts the picture's centre there
            r.moveCenter(pos)
            self._store(r)
            self._drag = ("move", pos - self.rect_px().topLeft())

    def mouseMoveEvent(self, e) -> None:  # noqa: N802
        pos = e.position()
        if self._drag is None:
            c = self._corner_at(pos)
            self.setCursor({"tl": Qt.SizeFDiagCursor, "br": Qt.SizeFDiagCursor, "tr": Qt.SizeBDiagCursor, "bl": Qt.SizeBDiagCursor}.get(c, Qt.SizeAllCursor if self.rect_px().contains(pos) else Qt.CrossCursor))
            return
        if self._drag[0] == "move":
            r = self.rect_px()
            r.moveTopLeft(pos - self._drag[1])
            self._store(r)
        else:
            fixed, which = self._drag[1], self._drag[2]
            w = abs(pos.x() - fixed.x())
            w = max(w, 12.0)
            h = w * self._aspect()
            left = fixed.x() - w if which in ("tr", "br") else fixed.x()
            top = fixed.y() - h if which in ("bl", "br") else fixed.y()
            self._store(QRectF(left, top, w, h))

    def mouseReleaseEvent(self, e) -> None:  # noqa: N802
        self._drag = None

    def paintEvent(self, e) -> None:  # noqa: N802
        p = QPainter(self)
        p.fillRect(self.rect(), self.palette().window())
        a = self._area()
        if not self.page.isNull():
            p.drawImage(a, self.page)
        p.setPen(QPen(QColor("#888888")))
        p.drawRect(a)
        r = self.rect_px()
        if not self.picture.isNull():
            p.drawPixmap(r.toRect(), self.picture)
        p.setPen(QPen(QColor("#1f6fd0"), 1, Qt.DashLine))
        p.setBrush(Qt.NoBrush)
        p.drawRect(r)
        p.setPen(QPen(QColor("#1f6fd0")))
        p.setBrush(QColor("white"))
        for c in self._corners().values():
            p.drawRect(QRectF(c.x() - 4, c.y() - 4, 8, 8))
        p.end()


def _presets_row(dialog, key: str, fill, take) -> QHBoxLayout:
    """A list of named presets with Save and Delete; `fill(dict)` applies one, `take()` gives the dict to keep."""
    row = QHBoxLayout()
    combo = QComboBox()
    combo.addItem(t("Preset"), None)
    for name in sorted(settings.load_defaults().get(key) or {}):
        combo.addItem(name, name)
    save, delete = QPushButton(t("Save")), QPushButton(t("Delete"))

    def chosen(_i: int) -> None:
        name = combo.currentData()
        if name:
            fill(dict((settings.load_defaults().get(key) or {}).get(name) or {}))

    def keep() -> None:
        name, ok = QInputDialog.getText(dialog, t("Preset"), t("Name"), text=combo.currentData() or "")
        if ok and name.strip():
            data = dict(settings.load_defaults().get(key) or {})
            data[name.strip()] = take()
            settings.save_defaults({key: data})
            if combo.findData(name.strip()) < 0:
                combo.addItem(name.strip(), name.strip())
            combo.setCurrentIndex(combo.findData(name.strip()))

    def remove() -> None:
        name = combo.currentData()
        if name:
            data = dict(settings.load_defaults().get(key) or {})
            data.pop(name, None)
            settings.save_defaults({key: data})
            combo.removeItem(combo.currentIndex())

    combo.activated.connect(chosen)
    save.clicked.connect(keep)
    delete.clicked.connect(remove)
    dialog.preset_combo = combo
    for w in (combo, save, delete):
        row.addWidget(w)
    return row


class SignatureDialog(QDialog):
    """Choose a picture, then place and size it on a page; which pages; remembered as a preset."""

    def __init__(self, parent=None, place: dict | None = None, preview_pdf: str | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(t("Signature"))
        self.preview_pdf = preview_pdf
        self.page_no = 0
        self.pages = 1
        start = marks.SignaturePlace.from_dict(place) or marks.SignaturePlace()
        self.image = start.image
        self.canvas = PlaceCanvas()
        self.canvas.x, self.canvas.y, self.canvas.width_frac = start.x, start.y, start.width
        side = QVBoxLayout()
        pick = QPushButton(t("Image") + "...")
        pick.clicked.connect(self._pick)
        self.name = QLabel(Path(start.image).name if start.image else "")
        self.this_radio = QRadioButton(t("This page"))
        self.all_radio = QRadioButton(t("Every page"))
        self.last_radio = QRadioButton(t("Last page"))
        {"this": self.this_radio, "last": self.last_radio}.get(start.pages, self.all_radio).setChecked(True)
        nav = QHBoxLayout()
        self.prev_btn, self.next_btn, self.page_label = QPushButton("<"), QPushButton(">"), QLabel("1 / 1")
        self.prev_btn.clicked.connect(lambda: self._go(-1))
        self.next_btn.clicked.connect(lambda: self._go(1))
        for w in (self.prev_btn, self.page_label, self.next_btn):
            nav.addWidget(w)
        self.white = QCheckBox(t("White to transparent"))
        self.white.setChecked(start.white_to_transparent)
        self.level = QSlider(Qt.Horizontal)
        self.level.setRange(150, 254)
        self.level.setValue(start.threshold)
        side.addWidget(pick)
        side.addWidget(self.name)
        for w in (self.this_radio, self.all_radio, self.last_radio):
            side.addWidget(w)
        side.addLayout(nav)
        side.addWidget(self.white)
        side.addWidget(self.level)
        side.addLayout(_presets_row(self, "signature_presets", self._apply, lambda: self.place().to_dict()))
        side.addStretch()
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        side.addWidget(buttons)
        row = QHBoxLayout(self)
        row.addWidget(self.canvas, 1)
        row.addLayout(side)
        self._timer = QTimer(self)  # the picture is made again a moment after the slider stops
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._picture)
        self.white.toggled.connect(lambda _on: self._picture())
        self.level.valueChanged.connect(lambda _v: self._timer.start(150))
        self.this_radio.toggled.connect(lambda _on: self._enable_nav())
        self._load_page()
        self._picture()
        self._enable_nav()

    def _enable_nav(self) -> None:
        on = self.this_radio.isChecked() and self.pages > 1
        for w in (self.prev_btn, self.next_btn, self.page_label):
            w.setEnabled(on)

    def _load_page(self) -> None:
        img, self.pages = page_image(self.preview_pdf, self.page_no, 560)
        self.page_no = max(0, min(self.page_no, self.pages - 1))
        self.canvas.set_page(img)
        self.page_label.setText(f"{self.page_no + 1} / {self.pages}")

    def _go(self, step: int) -> None:
        self.page_no = max(0, min(self.page_no + step, self.pages - 1))
        self._load_page()

    def _pick(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, t("Signature"), self.image, t("Images") + " (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)")
        if path:
            self.image = path
            self.name.setText(Path(path).name)
            if not path.lower().endswith(".png"):  # a scan or a photo: its paper is white
                self.white.setChecked(True)
            self._picture()

    def _picture(self) -> None:
        if self.image and Path(self.image).exists():
            self.canvas.set_picture(marks.prepared_image(self.image, self.white.isChecked(), self.level.value()))
        else:
            self.canvas.set_picture(None)

    def _apply(self, d: dict) -> None:
        p = marks.SignaturePlace.from_dict(d)
        if p is None:
            return
        self.image = p.image
        self.name.setText(Path(p.image).name)
        self.canvas.x, self.canvas.y, self.canvas.width_frac = p.x, p.y, p.width
        {"this": self.this_radio, "last": self.last_radio}.get(p.pages, self.all_radio).setChecked(True)
        self.white.setChecked(p.white_to_transparent)
        self.level.setValue(p.threshold)
        if p.pages == "this":
            self.page_no = max(0, min(p.page - 1, self.pages - 1))
            self._load_page()
        self._picture()

    def place(self) -> marks.SignaturePlace:
        pages = "this" if self.this_radio.isChecked() else "last" if self.last_radio.isChecked() else "all"
        return marks.SignaturePlace(image=self.image, x=self.canvas.x, y=self.canvas.y, width=self.canvas.width_frac, pages=pages,
                                    page=self.page_no + 1, white_to_transparent=self.white.isChecked(), threshold=self.level.value())


class WatermarkDialog(QDialog):
    """Picture or text behind each page, with opacity, angle (the page's diagonal unless set) and size; the preview is the printed result."""

    def __init__(self, parent=None, mark: dict | None = None, preview_pdf: str | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(t("Watermark"))
        self.preview_pdf = preview_pdf
        start = marks.Watermark.from_dict(mark) or marks.Watermark()
        self.image = start.image
        self.view = QLabel()
        self.view.setMinimumSize(300, 400)
        self.view.setAlignment(Qt.AlignCenter)
        form = QFormLayout()
        pick = QPushButton(t("Image") + "...")
        pick.clicked.connect(self._pick)
        self.name = QLabel(Path(start.image).name if start.image else "")
        self.text = QLineEdit(start.text)
        self.opacity = QSlider(Qt.Horizontal)
        self.opacity.setRange(2, 100)
        self.opacity.setValue(int(start.opacity * 100))
        self.diagonal = QCheckBox(t("Along the diagonal"))
        self.diagonal.setChecked(start.angle is None)
        self.angle = QDoubleSpinBox()
        self.angle.setRange(-180, 180)
        self.angle.setValue(start.angle if start.angle is not None else 45.0)
        self.angle.setEnabled(start.angle is not None)
        self.scale = QSlider(Qt.Horizontal)
        self.scale.setRange(10, 100)
        self.scale.setValue(int(start.scale * 100))
        self.white = QCheckBox(t("White to transparent"))
        self.white.setChecked(start.white_to_transparent)
        form.addRow(pick, self.name)
        form.addRow(t("Text"), self.text)
        form.addRow(t("Opacity"), self.opacity)
        form.addRow(self.diagonal, self.angle)
        form.addRow(t("Size"), self.scale)
        form.addRow(self.white)
        side = QVBoxLayout()
        side.addLayout(form)
        side.addLayout(_presets_row(self, "watermark_presets", self._apply, lambda: self.mark().to_dict() if self.mark() else {}))
        side.addStretch()
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        side.addWidget(buttons)
        row = QHBoxLayout(self)
        row.addWidget(self.view, 1)
        row.addLayout(side)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.refresh)
        for sig in (self.text.textChanged, self.opacity.valueChanged, self.angle.valueChanged, self.scale.valueChanged):
            sig.connect(lambda *_a: self._timer.start(200))
        self.diagonal.toggled.connect(lambda on: (self.angle.setEnabled(not on), self._timer.start(50)))
        self.white.toggled.connect(lambda _on: self._timer.start(50))
        self.refresh()

    def _pick(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, t("Watermark"), self.image, t("Images") + " (*.png *.jpg *.jpeg *.bmp *.tif *.tiff)")
        if path:
            self.image = path
            self.name.setText(Path(path).name)
            self.refresh()

    def mark(self) -> marks.Watermark | None:
        if not (self.image or self.text.text().strip()):
            return None
        return marks.Watermark(image=self.image, text=self.text.text().strip(), opacity=self.opacity.value() / 100,
                               angle=None if self.diagonal.isChecked() else self.angle.value(), scale=self.scale.value() / 100,
                               white_to_transparent=self.white.isChecked())

    def _apply(self, d: dict) -> None:
        m = marks.Watermark.from_dict(d)
        if m is None:
            return
        self.image = m.image
        self.name.setText(Path(m.image).name if m.image else "")
        self.text.setText(m.text)
        self.opacity.setValue(int(m.opacity * 100))
        self.diagonal.setChecked(m.angle is None)
        self.angle.setValue(m.angle if m.angle is not None else 45.0)
        self.scale.setValue(int(m.scale * 100))
        self.white.setChecked(m.white_to_transparent)
        self.refresh()

    def refresh(self) -> None:
        """The preview: the sample page printed with the watermark by the printing code itself."""
        shown = self.preview_pdf
        mark = self.mark()
        if mark is not None:
            from ..core import pages, scratch

            from pypdf import PdfReader, PdfWriter

            sample = scratch.folder("printtool-sample-") / "page.pdf"
            w = PdfWriter()
            try:  # the first page of the file, alone (a long file is not marked page by page for a preview)
                w.add_page(PdfReader(str(shown)).pages[0])
            except Exception:  # noqa: BLE001 - no PDF: a blank A4 page
                w.add_blank_page(width=A4[0], height=A4[1])
            with open(sample, "wb") as f:
                w.write(f)
            made = pages.stamp_pdf(sample, date=False, watermark=mark)
            shown = str(made) if made else str(sample)
        img, _n = page_image(shown, 0, 560)
        self.view.setPixmap(QPixmap.fromImage(img))
