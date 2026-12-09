"""Reads the text in a screenshot so the normal bot can answer from it. No model decides anything here: the picture only becomes words,
the words are masked, and then they take the same path as a typed message (so the answer is still quoted from the pack).
Backends, first that works: RapidOCR (pip, runs on the server) or Apple Vision (local Mac development)."""
from __future__ import annotations

import io
import re
from dataclasses import dataclass

MAX_BYTES = 5_000_000
MAX_SIDE = 2200
ALLOWED = {"PNG", "JPEG", "WEBP"}


@dataclass
class Read:
    text: str = ""
    problem: str = ""          # "", "bad_file", "too_big", "unreadable", "no_reader"


def _clean(img_bytes: bytes):
    """Validate it is really an image and re-encode it, which drops EXIF/GPS and any appended payload."""
    from PIL import Image
    im = Image.open(io.BytesIO(img_bytes))
    if im.format not in ALLOWED:
        raise ValueError("format")
    im.load()
    im = im.convert("RGB")
    if max(im.size) > MAX_SIDE:
        im.thumbnail((MAX_SIDE, MAX_SIDE))
    out = io.BytesIO()
    im.save(out, "PNG")
    return out.getvalue()


def _rapidocr(png: bytes) -> list[str] | None:
    try:
        from rapidocr_onnxruntime import RapidOCR
    except Exception:  # noqa: BLE001
        return None
    global _ENGINE
    try:
        _ENGINE
    except NameError:
        _ENGINE = RapidOCR()
    res, _ = _ENGINE(png)
    return [r[1] for r in (res or [])]


def _apple(png: bytes) -> list[str] | None:
    try:
        import Quartz  # noqa: F401
        import Vision
        from Foundation import NSData
    except Exception:  # noqa: BLE001
        return None
    handler = Vision.VNImageRequestHandler.alloc().initWithData_options_(NSData.dataWithBytes_length_(png, len(png)), None)
    req = Vision.VNRecognizeTextRequest.alloc().init()
    req.setRecognitionLevel_(0)
    ok, _err = handler.performRequests_error_([req], None)
    return [o.topCandidates_(1)[0].string() for o in (req.results() or []) if o.topCandidates_(1)]


def _tesseract(png: bytes) -> list[str] | None:
    try:
        import pytesseract
        from PIL import Image
        return [x for x in pytesseract.image_to_string(Image.open(io.BytesIO(png))).splitlines() if x.strip()]
    except Exception:  # noqa: BLE001 - library or the tesseract program is missing
        return None


def available() -> list[str]:
    """Which readers can run here (shown in the demo menu so a missing one is easy to spot)."""
    out = []
    try:
        import rapidocr_onnxruntime  # noqa: F401
        out.append("rapidocr")
    except Exception:  # noqa: BLE001
        pass
    try:
        import pytesseract
        pytesseract.get_tesseract_version()
        out.append("tesseract")
    except Exception:  # noqa: BLE001
        pass
    try:
        import Vision  # noqa: F401
        out.append("apple-vision")
    except Exception:  # noqa: BLE001
        pass
    return out


def read_image(data: bytes) -> Read:
    if len(data) > MAX_BYTES:
        return Read(problem="too_big")
    try:
        png = _clean(data)
    except Exception:  # noqa: BLE001
        return Read(problem="bad_file")
    lines, tried = None, 0
    for backend in (_tesseract, _rapidocr, _apple):
        try:
            lines = backend(png)
        except Exception:  # noqa: BLE001
            lines = None
        if lines is not None:
            break
        tried += 1
    if lines is None:
        return Read(problem="no_reader")
    text = re.sub(r"\s+", " ", " ".join(lines)).strip()
    return Read(text=text[:800]) if len(text) >= 4 else Read(problem="unreadable")
