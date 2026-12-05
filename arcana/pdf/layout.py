"""Page geometry of the PDF."""
import math
from types import SimpleNamespace

import config
from arcana.settings import MM_TO_PT, PAPERS


def compute_layout(settings: dict) -> SimpleNamespace:
    """Page geometry in PDF points. Raises ValueError if the grid doesn't fit on the paper."""
    paper = PAPERS[settings["paper"]]
    page_w, page_h = paper["w"] * MM_TO_PT, paper["h"] * MM_TO_PT
    k = MM_TO_PT / settings["scale"]            # printed millimetres -> PDF points
    cols, rows = config.GRID_COLUMNS, config.GRID_ROWS
    card_w, card_h = config.CARD_WIDTH_MM * k, config.CARD_HEIGHT_MM * k
    gap = settings["gap_mm"] * k
    bleed = min(settings["bleed_mm"], settings["gap_mm"] / 2) * k
    grid_w = cols * card_w + (cols - 1) * gap
    grid_h = rows * card_h + (rows - 1) * gap
    bottom = config.BOTTOM_MARGIN_PT

    if grid_w > page_w + 1 or bottom + grid_h > page_h + 3:
        g = settings["gap_mm"]
        need = max(
            (cols * config.CARD_WIDTH_MM + (cols - 1) * g) * MM_TO_PT / (page_w + 1),
            (rows * config.CARD_HEIGHT_MM + (rows - 1) * g) * MM_TO_PT / (page_h - bottom + 3),
        )
        raise ValueError(
            f"At scale {settings['scale']:g} the {cols}x{rows} grid is {grid_w / MM_TO_PT:.0f} x {grid_h / MM_TO_PT:.0f} mm, "
            f"which doesn't fit on {paper['label']} ({paper['w']:g} x {paper['h']:g} mm). "
            f"Use a scale of at least {math.ceil(need * 100) / 100:g}, or reduce the gap."
        )

    return SimpleNamespace(
        k=k, page_w=page_w, page_h=page_h, card_w=card_w, card_h=card_h, gap=gap, bleed=bleed,
        grid_w=grid_w, grid_h=grid_h, left=(page_w - grid_w) / 2, bottom=bottom,
        cols=cols, rows=rows, per_page=cols * rows,
    )


def cut_positions(start: float, size: float, gap: float, count: int) -> list:
    """Coordinates of every card edge along one axis, without duplicates."""
    edges = []
    for i in range(count):
        a = start + i * (size + gap)
        edges += [a, a + size]
    result = []
    for e in sorted(edges):
        if not result or e - result[-1] > 0.01:
            result.append(e)
    return result
