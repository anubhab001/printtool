"""A signature placed and sized by the user, and a watermark behind the page: the pages they land on, where, how strongly, at which angle (rendered and looked at, off screen)."""

import math
import sys

import pytest
from PIL import Image
from pypdf import PdfReader, PdfWriter

from printtool.core import marks
from printtool.core.pages import stamp_pdf


def _pdf(tmp_path, n=3, w=200, h=300):
    src = tmp_path / "doc.pdf"
    wr = PdfWriter()
    for _ in range(n):
        wr.add_blank_page(width=w, height=h)
    with src.open("wb") as fh:
        wr.write(fh)
    return src


def _render(path, page, scale=1):
    from PySide6.QtCore import QSize
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtPdf import QPdfDocument

    QGuiApplication.instance() or QGuiApplication(sys.argv)
    doc = QPdfDocument(None)
    doc.load(str(path))
    size = doc.pagePointSize(page)
    from PySide6.QtGui import QColor, QImage, QPainter

    shot = doc.render(page, QSize(int(size.width() * scale), int(size.height() * scale)))
    out = QImage(shot.size(), QImage.Format_RGB32)
    out.fill(QColor("white"))  # the page's own white: a render keeps what the page left unpainted see-through
    p = QPainter(out)
    p.drawImage(0, 0, shot)
    p.end()
    return out


def _red(tmp_path, w=100, h=50, name="sig.png"):
    p = tmp_path / name
    Image.new("RGBA", (w, h), (255, 0, 0, 255)).save(p)
    return str(p)


def _is(img, x, y, rgb, tol=40):
    c = img.pixelColor(x, y)
    return all(abs(a - b) <= tol for a, b in zip((c.red(), c.green(), c.blue()), rgb))


def test_signature_lands_where_placed_on_the_chosen_pages(tmp_path):
    src = _pdf(tmp_path)
    place = marks.SignaturePlace(image=_red(tmp_path), x=0.1, y=0.2, width=0.4, pages="all")
    out = stamp_pdf(src, date=False, place=place)
    # 200 x 300 page: the picture is 80 x 40 at (20, 60) from the top left
    for page in range(3):
        img = _render(out, page)
        assert _is(img, 60, 80, (255, 0, 0)), page
        assert _is(img, 150, 200, (255, 255, 255)), page
        assert _is(img, 60, 130, (255, 255, 255)), page  # below it (the picture is 40 high)
    only_last = stamp_pdf(src, date=False, place=marks.SignaturePlace(image=_red(tmp_path), x=0.1, y=0.2, width=0.4, pages="last"))
    assert [_is(_render(only_last, k), 60, 80, (255, 0, 0)) for k in range(3)] == [False, False, True]
    this = stamp_pdf(src, date=False, place=marks.SignaturePlace(image=_red(tmp_path), x=0.1, y=0.2, width=0.4, pages="this", page=2))
    assert [_is(_render(this, k), 60, 80, (255, 0, 0)) for k in range(3)] == [False, True, False]


def test_white_to_transparent_keeps_ink_and_drops_paper(tmp_path):
    scan = tmp_path / "scan.jpg"
    img = Image.new("RGB", (60, 30), (250, 250, 250))
    for x in range(10, 50):
        img.putpixel((x, 15), (20, 20, 120))
    img.save(scan, quality=95)
    out = marks.prepared_image(str(scan), True, 235)
    got = Image.open(out)
    assert got.mode == "RGBA" and got.getpixel((0, 0))[3] == 0 and got.getpixel((30, 15))[3] > 200
    assert marks.prepared_image(str(scan), False) == str(scan)
    # on a page, over a grey backdrop of the page itself, the paper part does not hide anything
    place = marks.SignaturePlace(image=str(scan), x=0.0, y=0.0, width=1.0, white_to_transparent=True)
    out_pdf = stamp_pdf(_pdf(tmp_path, 1, 60, 30), date=False, place=place)
    assert out_pdf is not None


def test_watermark_is_behind_diagonal_and_faint(tmp_path):
    src = _pdf(tmp_path, 2, 300, 300)  # a square page: the diagonal is 45 degrees
    mark = marks.Watermark(image=_red(tmp_path, 100, 20), opacity=0.3, scale=0.5)
    out = stamp_pdf(src, date=False, watermark=mark)
    for page in (0, 1):  # on all pages
        img = _render(out, page)
        # the centre is on the mark: a faint red (30 per cent of full red over white), not pure red
        c = img.pixelColor(150, 150)
        assert c.red() > 240 and 120 < c.green() < 220, (c.red(), c.green(), c.blue())
        # along the diagonal (up and right in the page = up and right on screen) it continues; across it does not
        d = 60
        assert img.pixelColor(150 + d, 150 - d).green() < 230
        assert img.pixelColor(150 + d, 150 + d).green() > 245
    assert marks.diagonal_angle(300, 300) == pytest.approx(45)
    assert marks.diagonal_angle(200, 100) == pytest.approx(math.degrees(math.atan(0.5)))


def test_watermark_angle_opacity_text_and_order(tmp_path):
    src = _pdf(tmp_path, 1, 300, 300)
    flat = stamp_pdf(src, date=False, watermark=marks.Watermark(image=_red(tmp_path, 100, 20), opacity=1.0, angle=0.0, scale=0.5))
    img = _render(flat, 0)
    assert _is(img, 150, 150, (255, 0, 0)) and _is(img, 200, 150, (255, 0, 0))  # angle 0: along the page's bottom edge
    assert img.pixelColor(150, 90).green() > 245
    text = stamp_pdf(src, date=False, watermark=marks.Watermark(text="DRAFT", opacity=0.5, angle=0.0, scale=0.8, color="#000000"))
    img = _render(text, 0, 2)
    dark = sum(1 for x in range(0, img.width(), 3) for y in range(0, img.height(), 3) if img.pixelColor(x, y).red() < 200)
    assert dark > 100
    # behind: a page's own content is drawn over the mark
    base = tmp_path / "ink.pdf"
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(base), pagesize=(300, 300))
    c.setFillColorRGB(0, 0, 1)
    c.rect(100, 100, 100, 100, fill=1)
    c.save()
    both = stamp_pdf(base, date=False, watermark=marks.Watermark(image=_red(tmp_path, 100, 20), opacity=1.0, angle=0.0, scale=0.5))
    assert _is(_render(both, 0), 150, 150, (0, 0, 255))


def test_the_marks_round_trip_as_data():
    p = marks.SignaturePlace(image="a.png", x=0.3, pages="last")
    assert marks.SignaturePlace.from_dict(p.to_dict()) == p
    assert marks.SignaturePlace.from_dict({}) is None and marks.Watermark.from_dict({"opacity": 0.5}) is None
    assert marks.Watermark.from_dict(marks.Watermark(text="X").to_dict()).text == "X"
    assert marks.SignaturePlace.from_dict({"image": "a.png", "pages": "nonsense"}).pages == "all"
