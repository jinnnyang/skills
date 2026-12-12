"""Render a QR payload as terminal text with correct polarity.

qrcode's `modules` excludes the quiet zone; sample the rendered image instead.
"""
import qrcode


def _grid(payload, border=4, box_size=10):
    q = qrcode.QRCode(
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    q.add_data(payload)
    q.make(fit=True)
    img = q.make_image(fill_color="black", back_color="white").convert("L")
    px = img.load()
    n = img.size[0] // box_size
    half = box_size // 2
    return [[px[c * box_size + half, r * box_size + half] < 128 for c in range(n)] for r in range(n)]


def qr_png(payload, path, border=4, box_size=12):
    q = qrcode.QRCode(
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    q.add_data(payload)
    q.make(fit=True)
    q.make_image(fill_color="black", back_color="white").convert("L").save(path)
    return path


def qr_text(payload, theme="dark", border=4, box_size=10):
    """Half-block text QR.

    theme="dark"  -> terminals with a dark background: light modules are white ink.
    theme="light" -> terminals with a light background: dark modules are ink.
    """
    grid = _grid(payload, border=border, box_size=box_size)
    if len(grid) % 2:
        grid.append([False] * len(grid[0]))
    lines = []
    for i in range(0, len(grid), 2):
        top, bot = grid[i], grid[i + 1]
        cells = []
        for t, b in zip(top, bot):
            ink_top = (not t) if theme == "dark" else t
            ink_bot = (not b) if theme == "dark" else b
            cells.append("█" if ink_top and ink_bot else "▀" if ink_top else "▄" if ink_bot else " ")
        lines.append("".join(cells))
    return "\n".join(lines)
