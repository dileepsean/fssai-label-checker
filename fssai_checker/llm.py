"""Optional OpenAI-compatible extractor. The checker runs with no key."""

from __future__ import annotations

import json
import urllib.error
import urllib.request

from fssai_checker.extract import extract_label

SYSTEM = (
    "You extract fields from a packaged-food label. "
    "Return JSON only. Use null for anything not written. Do not invent a licence number, "
    "a date, an allergen, or a nutrient. Copy wording from the label."
)


def supplement(text: str, payload: dict) -> tuple[str, list[str]]:
    """Add only fields the on-device reader missed. Returns the merged text and the field names used."""
    extracted = extract_label(text)
    lines: list[str] = []
    used: list[str] = []

    def add(name: str, line: str) -> None:
        lines.append(line)
        used.append(name)

    product = _clean(payload.get("product_name"))
    if product and not extracted.product_name:
        add("product name", f"Name of food: {product}")
    ingredients = _clean(payload.get("ingredients"))
    if ingredients and not extracted.ingredient_items:
        add("ingredients", f"Ingredients: {ingredients}")
    nutrition = _clean(payload.get("nutrition_block"))
    if nutrition and not extracted.nutrition_text:
        add("nutrition", "Nutritional information\n" + nutrition)
    allergen = _clean(payload.get("allergen_block"))
    if allergen and not extracted.allergen_text:
        add("allergens", f"Allergen: {allergen}")
    manufacturer = _clean(payload.get("manufacturer"))
    if manufacturer and not extracted.manufacturer_text:
        add("manufacturer", f"Manufactured by: {manufacturer}")
    net = _clean(payload.get("net_quantity"))
    if net and not extracted.net_quantity:
        add("net quantity", f"Net Qty: {net}")
    batch = _clean(payload.get("batch"))
    if batch and not extracted.batch:
        add("batch", f"Batch No.: {batch}")
    mfg = _clean(payload.get("date_of_manufacture"))
    if mfg and not extracted.date_mfg:
        add("date of manufacture", f"Date of manufacture: {mfg}")
    expiry = _clean(payload.get("use_by_or_expiry"))
    if expiry and not extracted.date_expiry:
        add("use by or expiry", f"Use by: {expiry}")
    phone = _clean(payload.get("customer_phone"))
    email = _clean(payload.get("customer_email"))
    if (phone or email) and not (extracted.phone and extracted.email):
        bits = ["Customer care:"]
        if phone and not extracted.phone:
            bits.append(f"Tel {phone}")
        if email and not extracted.email:
            bits.append(f"Email {email}")
        if len(bits) > 1:
            add("consumer care", " ".join(bits))
    country = _clean(payload.get("country_of_origin"))
    if country and not extracted.country:
        add("country of origin", f"Country of origin: {country}")
    numbers = payload.get("licence_numbers") or []
    if isinstance(numbers, str):
        numbers = [numbers]
    if numbers and not extracted.licence_hits:
        cleaned = [re_digits(item) for item in numbers if re_digits(item)]
        if cleaned:
            add("licence number", "FSSAI Lic. No. " + " ".join(cleaned))
    if not lines:
        return text, []
    block = "[Fields added by the optional language model — check them against the pack]\n" + "\n".join(lines)
    return text.rstrip() + "\n" + block + "\n", used


def call_model(text: str, api_key: str, base_url: str, model: str, timeout: int = 25) -> dict:
    url = base_url.rstrip("/") + "/chat/completions"
    body = {
        "model": model,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": text[:12000]},
        ],
        "response_format": {"type": "json_object"},
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Language model request failed ({exc.code}).") from exc
    except Exception as exc:
        raise RuntimeError("Language model request failed. The check used the on-device reader only.") from exc
    content = payload["choices"][0]["message"]["content"]
    return _parse_json(content)


def _parse_json(content: str) -> dict:
    content = content.strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[-1]
        content = content.rsplit("```", 1)[0]
    data = json.loads(content)
    if not isinstance(data, dict):
        raise RuntimeError("The language model did not return a JSON object.")
    return data


def _clean(value) -> str | None:
    if value is None:
        return None
    text = " ".join(str(value).split())
    if not text or text.lower() in {"null", "none", "n/a", "na"}:
        return None
    return text[:500]


def re_digits(value) -> str:
    import re

    digits = re.sub(r"\D", "", str(value or ""))
    return digits if 8 <= len(digits) <= 16 else ""
