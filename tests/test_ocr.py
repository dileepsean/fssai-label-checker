"""The synthetic pack photos are readable with Tesseract when it is installed."""

from pathlib import Path

import pytest

from fssai_checker.ocr import OcrUnavailable, ocr_image
from fssai_checker.screen import screen_text

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "samples" / "images"


def _ocr(name: str):
    try:
        return ocr_image(IMAGES / name)
    except OcrUnavailable as exc:
        pytest.skip(str(exc))


@pytest.mark.parametrize(
    "name",
    ["compliant_masala_oats.png", "hindi_biscuits.png", "telugu_avakaya.png"],
)
def test_complete_sample_photos_screen_as_pass(name):
    result = screen_text(_ocr(name).text, source="ocr")
    assert result.overall == "pass", result.finding("licence_number").detail
    assert result.extracted.product_name


def test_incomplete_photo_stays_missing():
    result = screen_text(_ocr("incomplete_namkeen.png").text, source="ocr")
    assert result.overall == "missing"
    assert result.finding("veg_declaration").verdict == "missing"
    assert result.finding("licence_number").verdict == "missing"
