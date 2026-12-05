"""Marks added to the printed pages: a signature from an image, placed and sized by the user, and a watermark (image or text) printed behind the page. Both are plain data (saved with the print settings and as presets); `apply` draws them with a reportlab overlay merged by pypdf (pages.stamp_pdf calls it). Positions are fractions of the page, so they hold on any paper size."""

from __future__ import annotations

import io
import math
from dataclasses import asdict, dataclass
from pathlib import Path

from . import scratch

PAGES = ("this", "all", "last")  # on which pages a signature goes


@dataclass
class SignaturePlace:
    image: str = ""
    x: float = 0.05  # left edge, from the page's left, as a fraction of its width
    y: float = 0.88  # top edge, from the page's top, as a fraction of its height
    width: float = 0.25  # as a fraction of the page's width; the height follows the picture
    pages: str = "all"  # this (the page numbered `page`), all, last
    page: int = 1  # 1-based, for "this"
    white_to_transparent: bool = False  # a scan or a JPG: paper white becomes see-through
    threshold: int = 235  # lightness from which a pixel counts as paper

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict | None) -> "SignaturePlace | None":
        if not d or not d.get("image"):
            return None
        p = cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})
        p.pages = p.pages if p.pages in PAGES else "all"
        return p

    def on_page(self, n: int, total: int) -> bool:
        return self.pages == "all" or (self.pages == "last" and n == total) or (self.pages == "this" and n == max(1, min(self.page, total)))


@dataclass
class Watermark:
    image: str = ""
    text: str = ""
    opacity: float = 0.2  # 0 (not seen) to 1
    angle: float | None = None  # degrees, anticlockwise; None: along the page's diagonal
    scale: float = 0.6  # the mark's length as a fraction of the diagonal (an image: its width)
    color: str = "#808080"  # the text's color
    white_to_transparent: bool = False
    threshold: int = 235

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict | None) -> "Watermark | None":
        if not d or not (d.get("image") or d.get("text")):
            return None
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


def diagonal_angle(width: float, height: float) -> float:
    """The angle of a page's diagonal, from bottom left to top right, in degrees."""
    return math.degrees(math.atan2(height, width))


def prepared_image(path: str, white_to_transparent: bool = False, threshold: int = 235) -> str:
    """The image to draw: as it is, or with paper white made see-through (a soft edge, so the ink's smooth edge stays smooth) in a PNG in a working folder."""
    if not white_to_transparent:
        return path
    from PIL import Image, ImageChops

    src = Image.open(path)
    had_alpha = "A" in src.getbands()
    img = src.convert("RGBA")
    lightness = img.convert("RGB").convert("L")
    low = max(0, threshold - 40)

    def alpha_of(v: int) -> int:
        if v >= threshold:
            return 0
        if v <= low:
            return 255
        return int(255 * (threshold - v) / (threshold - low))

    alpha = lightness.point(alpha_of)
    if had_alpha:  # transparency it already had stays
        alpha = ImageChops.multiply(alpha, img.getchannel("A"))
    img.putalpha(alpha)
    dest = scratch.folder("printtool-mark-") / (Path(path).stem + ".png")
    img.save(dest)
    return str(dest)


def _page_box(page) -> tuple[float, float, float, float]:
    box = page.mediabox
    return float(box.left), float(box.bottom), float(box.width), float(box.height)


def _reader_page(buf):
    from pypdf import PdfReader

    buf.seek(0)
    return PdfReader(buf).pages[0]


def overlay_for(page, number: int, total: int, signature, date_text, numbers: bool, old_signature):
    """A transparent page the size of `page` with the marks that go over the page (None when there are none)."""
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    left, bottom, width, height = _page_box(page)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(left + width, bottom + height))
    c.translate(left, bottom)
    drew = False
    c.setFont("Helvetica", 8)
    if date_text:
        c.drawRightString(width - 18, 12, date_text)
        drew = True
    if numbers:
        c.drawCentredString(width / 2, 12, f"{number} / {total}")
        drew = True
    if signature is not None:
        if signature.on_page(number, total) and Path(signature.image).exists():
            image = ImageReader(prepared_image(signature.image, signature.white_to_transparent, signature.threshold))
            iw, ih = image.getSize()
            w = signature.width * width
            h = w * ih / iw
            c.drawImage(image, signature.x * width, height - signature.y * height - h, width=w, height=h, mask="auto")
            drew = True
    elif old_signature and Path(old_signature).exists():
        image = ImageReader(old_signature)
        iw, ih = image.getSize()
        c.drawImage(image, 18, 10, width=28 * iw / ih, height=28, mask="auto")
        drew = True
    if not drew:
        return None
    c.save()
    return _reader_page(buf)


def watermark_page(page, mark: Watermark):
    """A transparent page the size of `page` carrying the watermark, to go behind it."""
    from reportlab.lib.colors import HexColor
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.pdfgen import canvas

    left, bottom, width, height = _page_box(page)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(left + width, bottom + height))
    c.translate(left + width / 2, bottom + height / 2)
    c.rotate(diagonal_angle(width, height) if mark.angle is None else mark.angle)
    c.setFillAlpha(max(0.0, min(1.0, mark.opacity)))
    length = math.hypot(width, height) * mark.scale
    low = 0.0
    if mark.image and Path(mark.image).exists():
        image = ImageReader(prepared_image(mark.image, mark.white_to_transparent, mark.threshold))
        iw, ih = image.getSize()
        w = length
        h = w * ih / iw
        c.drawImage(image, -w / 2, -h / 2, width=w, height=h, mask="auto")
        low = h / 2
    if mark.text:
        size = min(100.0 * length / max(stringWidth(mark.text, "Helvetica-Bold", 100.0), 1.0), height)
        c.setFillColor(HexColor(mark.color))
        c.setFont("Helvetica-Bold", size)
        c.drawCentredString(0, -low - size * 0.9 if low else -size * 0.35, mark.text)  # beneath the picture when there is one
    c.save()
    return _reader_page(buf)


def apply(writer, date: bool, numbers: bool, signature, old_signature, watermark) -> None:
    """The marks on every page of `writer` (a pypdf writer): the watermark behind, the rest over."""
    from datetime import datetime

    stamp_text = datetime.now().strftime("%Y-%m-%d %H:%M") if date else None
    total = len(writer.pages)
    for n, page in enumerate(writer.pages, start=1):
        if watermark is not None:
            page.merge_page(watermark_page(page, watermark), over=False)
        over = overlay_for(page, n, total, signature, stamp_text, numbers, old_signature)
        if over is not None:
            page.merge_page(over)
