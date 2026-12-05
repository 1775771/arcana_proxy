"""Page title and cut guides drawn on every PDF page."""
import config
from arcana.pdf.layout import cut_positions


def draw_guides(c, layout, guides: str):
    """Draw the page title and the cut guides ("lines", "marks" or "none")."""
    top = layout.bottom + layout.grid_h
    if config.SHOW_PAGE_TITLE and layout.page_h - top >= 20:
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(layout.page_w / 2, layout.page_h - 14, config.PAGE_TITLE)

    xs = cut_positions(layout.left, layout.card_w, layout.gap, layout.cols)
    ys = cut_positions(layout.bottom, layout.card_h, layout.gap, layout.rows)
    right = layout.left + layout.grid_w

    if guides == "lines":
        c.setDash(3, 3)
        for x in xs:
            c.line(x, layout.bottom, x, top)
        for y in ys:
            c.line(layout.left, y, right, y)
        c.setDash()
    elif guides == "marks":
        offset = config.CROP_MARK_OFFSET_MM * layout.k
        length = config.CROP_MARK_LENGTH_MM * layout.k
        c.setLineWidth(0.5)

        def mark(x1, y1, x2, y2, room):
            size = min(length, room - offset)
            if size < 1:
                return
            dx = (x2 > x1) - (x2 < x1)
            dy = (y2 > y1) - (y2 < y1)
            c.line(x1 + dx * offset, y1 + dy * offset, x1 + dx * (offset + size), y1 + dy * (offset + size))

        for x in xs:
            mark(x, layout.bottom, x, 0, layout.bottom)                    # below the grid
            mark(x, top, x, layout.page_h, layout.page_h - top)            # above the grid
        for y in ys:
            mark(layout.left, y, 0, y, layout.left)                        # left of the grid
            mark(right, y, layout.page_w, y, layout.page_w - right)        # right of the grid
        c.setLineWidth(1)
