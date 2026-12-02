"""Turn a recorded frame (``runtime.Frame``) into a PNG with Pillow.

The handheld page is 318 x 212 pixels.  Fonts are approximated with DejaVu Sans
(``runtime.PilMetrics``); the device's private-use characters (exponent marker,
imaginary unit) are replaced by look-alikes.  ``zoom`` renders an enlarged
picture (all coordinates and font sizes multiplied) for documentation.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from .runtime import Frame, PilMetrics, display_text


def render(frame: Frame, path: str | Path | None = None, zoom: int = 1, metrics: Any = None) -> Image.Image:
    """Draw ``frame``; save it as PNG when ``path`` is given.  Returns the image."""
    pil = metrics if isinstance(metrics, PilMetrics) else PilMetrics()
    w, h = int(frame.width * zoom), int(frame.height * zoom)
    img = Image.new("RGB", (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    clip: tuple[int, int, int, int] | None = None

    def z(v: float) -> int:
        return int(round(v * zoom))

    def clipped(paint: Any) -> None:
        """Run ``paint(draw)`` honouring the current clip rectangle."""
        nonlocal img, draw
        if clip is None:
            paint(draw)
            return
        layer = img.copy()
        paint(ImageDraw.Draw(layer))
        x0, y0, x1, y1 = clip
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(w, x1), min(h, y1)
        if x1 > x0 and y1 > y0:
            img.paste(layer.crop((x0, y0, x1, y1)), (x0, y0))
            draw = ImageDraw.Draw(img)

    for op in frame.ops:
        kind = op[0]
        if kind == "fillRect":
            _, x, y, rw, rh, col = op
            if rw > 0 and rh > 0:
                clipped(lambda d, x=x, y=y, rw=rw, rh=rh, col=col:
                        d.rectangle([z(x), z(y), z(x + rw) - 1, z(y + rh) - 1], fill=col))
        elif kind == "drawRect":
            _, x, y, rw, rh, col = op
            clipped(lambda d, x=x, y=y, rw=rw, rh=rh, col=col:
                    d.rectangle([z(x), z(y), z(x + rw), z(y + rh)], outline=col, width=max(1, zoom)))
        elif kind == "drawLine":
            _, x1, y1, x2, y2, col = op
            clipped(lambda d, x1=x1, y1=y1, x2=x2, y2=y2, col=col:
                    d.line([z(x1), z(y1), z(x2), z(y2)], fill=col, width=max(1, zoom)))
        elif kind == "text":
            _, s, x, y, align, fam, sty, size, col = op
            font = pil.font(sty, size, zoom)
            ascent, descent = font.getmetrics()
            ty = z(y)
            if align == "middle":
                ty -= (ascent + descent) // 2
            elif align == "bottom":
                ty -= ascent + descent
            elif align == "baseline":
                ty -= ascent
            clipped(lambda d, s=s, x=x, ty=ty, font=font, col=col:
                    d.text((z(x), ty), display_text(s), font=font, fill=col))
        elif kind == "clip":
            _, mode, x, y, cw, ch = op
            if mode == "reset":
                clip = None
            elif mode == "null":
                clip = (0, 0, 0, 0)
            else:
                cw = frame.width - x if cw < 0 else cw
                ch = frame.height - y if ch < 0 else ch
                clip = (z(x), z(y), z(x + cw), z(y + ch))
        elif kind in ("fillPolygon", "drawPolyLine"):
            pts = [z(float(v)) for v in op[1].split(",")]
            col = tuple(int(c) for c in op[2:5])
            xy = list(zip(pts[0::2], pts[1::2]))
            if kind == "fillPolygon":
                clipped(lambda d, xy=xy, col=col: d.polygon(xy, fill=col))
            else:
                clipped(lambda d, xy=xy, col=col: d.line(xy, fill=col, width=max(1, zoom)))
        elif kind in ("drawArc", "fillArc"):
            _, x, y, aw, ah, a1, a2 = op[:7]
            col = tuple(int(c) for c in op[7:10])
            box = [z(x), z(y), z(x + aw), z(y + ah)]
            if kind == "fillArc":
                clipped(lambda d, box=box, a1=a1, a2=a2, col=col: d.pieslice(box, -(a1 + a2), -a1, fill=col))
            else:
                clipped(lambda d, box=box, a1=a1, a2=a2, col=col: d.arc(box, -(a1 + a2), -a1, fill=col))
    if path is not None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        img.save(path, "PNG")
    return img
