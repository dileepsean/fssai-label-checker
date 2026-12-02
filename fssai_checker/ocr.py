"""Tesseract OCR for a pack photo. English, Hindi and Telugu when the traineddata is installed."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

from PIL import Image, ImageFilter, ImageOps


class OcrUnavailable(RuntimeError):
    pass


@dataclass
class OcrResult:
    text: str
    languages: str
    mean_confidence: float | None


def ocr_image(source, preferred_langs: str = "eng+hin+tel") -> OcrResult:
    try:
        import pytesseract
        from pytesseract import Output
        from pytesseract.pytesseract import TesseractNotFoundError
    except ImportError as exc:
        raise OcrUnavailable("pytesseract is not installed.") from exc

    try:
        installed = set(pytesseract.get_languages(config=""))
    except TesseractNotFoundError as exc:
        raise OcrUnavailable(
            "Tesseract is not installed. Paste the label text, or install tesseract-ocr with English, Hindi and Telugu."
        ) from exc
    except Exception as exc:
        raise OcrUnavailable(f"Tesseract could not be started ({exc}). Paste the label text instead.") from exc

    requested = [part for part in preferred_langs.split("+") if part]
    chosen = [part for part in requested if part in installed]
    if not chosen and "eng" in installed:
        chosen = ["eng"]
    if not chosen:
        raise OcrUnavailable(
            "No Tesseract language data was found. Install eng, hin and tel, or paste the label text."
        )
    lang = "+".join(chosen)
    image = _prepare(source)
    try:
        text = pytesseract.image_to_string(image, lang=lang)
        data = pytesseract.image_to_data(image, lang=lang, output_type=Output.DICT)
    except Exception as exc:
        raise OcrUnavailable(f"OCR failed ({exc}). Paste the label text instead.") from exc
    confidences = []
    for value in data.get("conf", []):
        try:
            number = float(value)
        except (TypeError, ValueError):
            continue
        if number >= 0:
            confidences.append(number)
    mean = round(sum(confidences) / len(confidences), 1) if confidences else None
    return OcrResult(text=text.strip(), languages=lang, mean_confidence=mean)


def _prepare(source) -> Image.Image:
    if isinstance(source, Image.Image):
        image = source
    elif isinstance(source, (bytes, bytearray)):
        image = Image.open(BytesIO(source))
    else:
        image = Image.open(source)
    image = image.convert("L")
    image = ImageOps.autocontrast(image)
    if image.width < 1400:
        scale = 1400 / image.width
        image = image.resize((int(image.width * scale), int(image.height * scale)), Image.Resampling.LANCZOS)
    return image.filter(ImageFilter.SHARPEN)
