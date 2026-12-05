"""From a PDF request to the finished PDF."""
from io import BytesIO

from arcana.pdf.images import load_images
from arcana.pdf.layout import compute_layout
from arcana.pdf.order import parse_pdf_cards, pdf_filename
from arcana.pdf.print_settings import parse_print_settings
from arcana.pdf.render import make_pdf_from_cards


def build_pdf(data: dict):
    """Validate the request, load the images and draw the PDF.
    Returns (buffer, file name, number of images that failed). Raises ValueError for a bad request."""
    settings = parse_print_settings(data.get("settings"))
    compute_layout(settings)   # fail early when the grid doesn't fit
    cards, back_image = parse_pdf_cards(data)

    sources = list(dict.fromkeys(
        [c["image"] for c in cards] + [c["back"] for c in cards if c["back"]] + ([back_image] if back_image else [])
    ))
    readers = load_images(sources)

    buffer = BytesIO()
    failed = make_pdf_from_cards(cards, buffer, back_image, settings, readers)
    buffer.seek(0)
    return buffer, pdf_filename(data.get("title")), len(failed)
