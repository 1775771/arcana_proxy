"""Drawing the cards (fronts, then mirrored backs) into a PDF."""
# pylint: disable=broad-exception-caught
import logging
from io import BytesIO

from reportlab.pdfgen import canvas

from arcana.pdf.guides import draw_guides
from arcana.pdf.layout import compute_layout

log = logging.getLogger(__name__)


def make_pdf_from_cards(cards: list, buffer: BytesIO, back_image, settings: dict, readers: dict) -> set:
    """Generate a PDF of cards. After each page of fronts comes a mirrored page of backs
    whenever at least one card on that page has a back. A card's own back face (double-faced
    cards) is always used. Other cards get `back_image` (Print card back on), or a blank slot.
    `readers` maps image sources to ReportLab ImageReaders (None = could not be loaded).
    Returns the set of image sources that could not be drawn."""
    layout = compute_layout(settings)
    guides = settings["guides"]
    c = canvas.Canvas(buffer, pagesize=(layout.page_w, layout.page_h))
    failed = set()

    def slot(pos, mirrored=False):
        col = pos % layout.cols
        if mirrored:
            col = (layout.cols - 1) - col
        row = pos // layout.cols
        return (layout.left + col * (layout.card_w + layout.gap),
                layout.bottom + (layout.rows - 1 - row) * (layout.card_h + layout.gap))

    def draw_card(src, pos, mirrored=False):
        img = readers.get(src)
        if img is None:
            failed.add(src)
            return
        x, y = slot(pos, mirrored)
        b = layout.bleed
        try:
            c.drawImage(img, x - b, y - b, layout.card_w + 2 * b, layout.card_h + 2 * b,
                        preserveAspectRatio=False, mask="auto")
        except Exception as exc:
            log.warning("Could not draw %s: %s", src, exc)
            failed.add(src)

    page_backs = []   # back image (or None) for each card on the current page
    printed = 0

    def flush_page():
        nonlocal page_backs
        if not page_backs:
            return
        c.showPage()
        if any(page_backs):  # skip the back page entirely if nothing on it has a back
            draw_guides(c, layout, guides)
            for pos, back_src in enumerate(page_backs):
                if back_src:   # blank slot for cards without a back
                    draw_card(back_src, pos, mirrored=True)
            c.showPage()
        page_backs = []

    for card in cards:
        back_src = card.get("back") or back_image  # own back face first, else the generic back (or None)
        for _ in range(card["quantity"]):
            if not page_backs:
                draw_guides(c, layout, guides)
            draw_card(card["image"], len(page_backs))
            page_backs.append(back_src)
            printed += 1
            if len(page_backs) == layout.per_page:
                flush_page()

    flush_page()
    if printed == 0:
        draw_guides(c, layout, guides)
    c.save()
    return failed
