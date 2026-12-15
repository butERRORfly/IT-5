from collections.abc import Callable
from io import BytesIO
from threading import Lock
from typing import TypeVar

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import StyleSheet1, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, SimpleDocTemplate

Context = TypeVar("Context")
_FONT_NAME = "DejaVuSans"
_FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
# ReportLab shares registered TrueType fonts across documents.
_RENDER_LOCK = Lock()


def render_pdf(
    template: Callable[[int, Context, StyleSheet1], list[Flowable]],
    version: int,
    context: Context,
) -> bytes:
    with _RENDER_LOCK, BytesIO() as output:
        if _FONT_NAME not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(_FONT_NAME, _FONT_PATH))

        styles = getSampleStyleSheet()
        for style in styles.byName.values():
            style.fontName = _FONT_NAME

        document = SimpleDocTemplate(output, pagesize=A4)
        document.build(template(version, context, styles))
        return output.getvalue()
