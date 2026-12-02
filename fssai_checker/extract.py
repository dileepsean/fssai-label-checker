"""Read label text into fields. No regulation verdicts live here."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from fssai_checker.licence import LicenceHit, find_licence_hits

HEADER_RES: list[tuple[str, re.Pattern[str]]] = [
    ("ingredients", re.compile(r"^(?:ingredients\b|list of ingredients|सामग्री|अवयव|పదార్థాలు)", re.I)),
    ("nutrition", re.compile(r"^(?:nutritional information|nutrition information|nutrition facts|पोषण|పోషక)", re.I)),
    ("allergen", re.compile(r"^(?:allergen|allergy|एलर्जन|అలర్జెన్)\b", re.I)),
    ("manufacturer", re.compile(r"^(?:manufactured\b|packed by|marketed by|mfg\.?\s*by|mfd\.?\s*by|द्वारा निर्मित|తయారీదారు)", re.I)),
    ("net", re.compile(r"^(?:net\s*(?:qty|quantity|wt|weight)|निवल|నికర)", re.I)),
    ("batch", re.compile(r"^(?:batch\b|lot\b|बैच|బ్యాచ్)", re.I)),
    ("mfgdate", re.compile(r"^(?:date of manufacture|date of packaging|mfg\.?\s*date|निर्माण|తయారీ తేదీ)", re.I)),
    ("expdate", re.compile(r"^(?:use by|expiry|best before|समाप्ति|వాడుకోవలసిన)", re.I)),
    ("care", re.compile(r"^(?:customer care|consumer care|ग्राहक सेवा|కస్టమర్)", re.I)),
    ("origin", re.compile(r"^(?:country of origin|imported by|product of|मूल देश|మూల)", re.I)),
    ("licence", re.compile(r"^(?:fssai\b|lic\.?\s*no|licence\b|license\b)", re.I)),
    ("mrp", re.compile(r"^(?:mrp\b|maximum retail)", re.I)),
]

NAME_RE = re.compile(r"(?:name of (?:the )?food|product name)\s*[:\-–]\s*(.+)", re.I)
MFG_RE = re.compile(
    r"(?:date of manufacture|date of manufacturing|date of packaging|date of packing|"
    r"mfg\.?\s*date|pkd\.?\s*date|निर्माण(?:\s*की)?\s*तिथि|తయారీ\s*తేదీ)"
    r"\s*[:\-]?\s*([^\n]{4,48})",
    re.I,
)
EXP_RE = re.compile(
    r"(?:use by|use-by|expiry date|expiry|exp\.?\s*date|"
    r"समाप्ति(?:\s*की)?\s*तिथि|उपयोग की अंतिम तिथि|వాడుకోవలసిన చివరి తేదీ)"
    r"\s*[:\-]?\s*([^\n]{4,48})",
    re.I,
)
BEST_RE = re.compile(
    r"(?:best before|best-before|इससे पहले सर्वोत्तम)\s*[:\-]?\s*([^\n]{4,48})",
    re.I,
)
MANUFACTURER_RE = re.compile(
    r"(?:manufactured\s+and\s+marketed\s+by|manufactured\s+by|packed\s+and\s+marketed\s+by|"
    r"packed\s+by|marketed\s+by|mfg\.?\s*by|mfd\.?\s*by|द्वारा\s*निर्मित|తయారీదారు)"
    r"\s*[:\-]?\s*(.+)",
    re.I,
)
IMPORTER_RE = re.compile(r"(?:imported\s+by|importer)\s*[:\-]?\s*(.+)", re.I)
NET_RE = re.compile(
    r"(?:net\s*(?:qty\.?|quantity|wt\.?|weight)|निवल\s*मात्रा|నికర\s*పరిమాణం)"
    r"\s*[:.;\-]?\s*([0-9]+(?:\.[0-9]+)?\s*(?:kilograms?|kg|grams?|gms?|g|millilitres?|milliliters?|ml|litres?|liters?|ltr|l)\b)",
    re.I,
)
MRP_RE = re.compile(
    r"(?:m\.?\s*r\.?\s*p\.?|max(?:imum)?\.?\s*retail\s*price)"
    r"\s*[:\-]?\s*(?:rs\.?|inr|₹)?\s*([0-9]+(?:\.[0-9]{1,2})?)",
    re.I,
)
TAX_RE = re.compile(r"inclusive of all taxes|incl\.?\s*of all taxes|inclusive of taxes", re.I)
BATCH_RE = re.compile(
    r"(?:batch|lot|code|बैच|బ్యాచ్)[\u200c\u200d]?"
    r"(?:\s*(?:no\.?|number|संख्या|సంఖ్య))?"
    r"\s*[:.;\-]\s*([A-Za-z0-9][A-Za-z0-9/\-]{1,24})",
    re.I,
)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(
    r"(?<!\d)(?:(?:\+91[\s\-]?)?[6-9]\d{9}|1800[\s\-]?\d{3}[\s\-]?\d{4}|1860[\s\-]?\d{3}[\s\-]?\d{4})(?!\d)"
)
CARE_RE = re.compile(r"customer care|consumer care|ग्राहक सेवा|కస్టమర్", re.I)
ADDRESS_RE = re.compile(
    r"\b[1-9]\d{5}\b|plot|road|street|nagar|lane|park|district|india|भारत|భారత",
    re.I,
)
FSSAI_RE = re.compile(r"\bFSSAI\b|एफएसएसएआई")
DATE_TOKEN_RE = re.compile(
    r"([0-9]{1,2}[./-][0-9]{1,2}[./-][0-9]{2,4}"
    r"|[0-9]{1,2}\s+[A-Za-z]{3,9}\s+[0-9]{2,4}"
    r"|[A-Za-z]{3,9}\s+[0-9]{4})"
)
PER_100_RE = re.compile(
    r"per\s*100\s*(?:g|gm|gms|gram|grams|ml|millilitre|milliliter)\b|प्रति\s*100|100\s*(?:గ్రా|మి\.?\s*లీ)",
    re.I,
)
SINGLE_PACK_RE = re.compile(r"single consumption pack|per single pack|single serve pack", re.I)
ANIMAL_RE = re.compile(
    r"\b(chicken|mutton|lamb|pork|beef|fish|prawn|shrimp|crab|lobster|egg|eggs|gelatin|gelatine|meat|tuna|anchovy)\b"
    r"|अंडा|अण्डा|चिकन|मछली|గుడ్డు|చేప",
    re.I,
)
VEG_WORD_RE = re.compile(r"\bvegetarian\b|\bveg\b|शाकाहारी|శాకాహారం", re.I)
NONVEG_WORD_RE = re.compile(
    r"non[-\s]?vegetarian|non[-\s]?veg|मांस|మాంసాహారం",
    re.I,
)
GREEN_RE = re.compile(r"green\s+(?:filled\s+)?circle|green\s+dot", re.I)
BROWN_RE = re.compile(r"brown\s+(?:filled\s+)?triangle", re.I)
INSTRUCTION_RE = re.compile(
    r"instruction|directions for|refrigerate|reconstitut|shake well|store in a cool|उपयोग विधि|వాడే విధానం",
    re.I,
)
INDIA_NAMES = {"india", "bharat", "republic of india", "भारत", "భారత్", "భారతదేశం"}


@dataclass
class Extracted:
    raw_text: str
    product_name: str | None = None
    ingredients_text: str | None = None
    ingredient_items: list[str] = field(default_factory=list)
    single_ingredient: bool = False
    nutrition_text: str | None = None
    per_100: bool = False
    single_pack_basis: bool = False
    nutrients: dict[str, str] = field(default_factory=dict)
    total_fat_value: float | None = None
    total_fat_per_100: bool = False
    added_sugar_value: float | None = None
    trans_fat_value: float | None = None
    veg_word: str | None = None
    symbol_described: str | None = None
    animal_hits: list[str] = field(default_factory=list)
    allergen_text: str = ""
    may_contain_text: str = ""
    licence_hits: list[LicenceHit] = field(default_factory=list)
    fssai_mention: str | None = None
    manufacturer_text: str | None = None
    manufacturer_has_address: bool = False
    importer_text: str | None = None
    importer_has_address: bool = False
    net_quantity: str | None = None
    mrp: str | None = None
    mrp_tax_phrase: bool = False
    phone: str | None = None
    email: str | None = None
    care_text: str | None = None
    care_has_address: bool = False
    batch: str | None = None
    date_mfg: str | None = None
    date_mfg_pos: int | None = None
    date_expiry: str | None = None
    date_expiry_pos: int | None = None
    date_best_before: str | None = None
    imported: bool = False
    country: str | None = None
    has_devanagari: bool = False
    has_telugu: bool = False
    has_english: bool = False
    has_instructions: bool = False
    synthetic: bool = False
    non_retail_phrase: bool = False

    def summary_rows(self) -> list[tuple[str, str]]:
        nutrients = ", ".join(self.nutrients) if self.nutrients else "—"
        licences = ", ".join(hit.digits for hit in self.licence_hits) or "—"
        dates = []
        if self.date_mfg:
            dates.append(f"manufacture/pack {self.date_mfg}")
        if self.date_expiry:
            dates.append(f"expiry/use by {self.date_expiry}")
        if self.date_best_before:
            dates.append(f"best before {self.date_best_before}")
        return [
            ("Product name", self.product_name or "—"),
            ("Veg mark in text", self.veg_word or "—"),
            ("Symbol words", self.symbol_described or "—"),
            ("Ingredients", "; ".join(self.ingredient_items) or "—"),
            ("Allergen line", self.allergen_text or "—"),
            ("Nutrition basis", "per 100 g/ml" if self.per_100 else ("single pack" if self.single_pack_basis else "—")),
            ("Nutrients read", nutrients),
            ("Licence numbers", licences),
            ("FSSAI word", "yes" if self.fssai_mention else "—"),
            ("Manufacturer", self.manufacturer_text or "—"),
            ("Importer", self.importer_text or "—"),
            ("Net quantity", self.net_quantity or "—"),
            ("MRP", self.mrp or "—"),
            ("Batch", self.batch or "—"),
            ("Dates", "; ".join(dates) or "—"),
            ("Phone", self.phone or "—"),
            ("Email", self.email or "—"),
            ("Country of origin", self.country or "—"),
            ("Read as imported", "yes" if self.imported else "no"),
        ]


def extract_label(text: str) -> Extracted:
    raw = text.replace("\r\n", "\n").replace("\r", "\n")
    ex = Extracted(raw_text=raw)
    ex.synthetic = bool(re.search(r"synthetic sample|not a real product", raw, re.I))
    ex.has_devanagari = bool(re.search(r"[\u0900-\u097F]", raw))
    ex.has_telugu = bool(re.search(r"[\u0C00-\u0C7F]", raw))
    ex.has_english = len(re.findall(r"[A-Za-z]{2,}", raw)) >= 8
    ex.non_retail_phrase = bool(re.search(r"not for retail sale", raw, re.I))
    ex.has_instructions = bool(INSTRUCTION_RE.search(raw))

    sections = _sections(raw)
    ex.product_name = _product_name(raw)
    ex.ingredients_text = sections.get("ingredients") or _line_starting(raw, ("ingredients", "सामग्री", "పదార్థాలు"))
    ex.ingredient_items = _split_ingredients(ex.ingredients_text or "")
    ex.single_ingredient = len(ex.ingredient_items) == 1 or bool(re.search(r"single ingredient", raw, re.I))

    ex.nutrition_text = sections.get("nutrition")
    if not ex.nutrition_text:
        basis = PER_100_RE.search(raw)
        if basis:
            ex.nutrition_text = raw[max(0, basis.start() - 80) : basis.start() + 700]
    if ex.nutrition_text:
        ex.per_100 = bool(PER_100_RE.search(ex.nutrition_text))
        ex.single_pack_basis = bool(SINGLE_PACK_RE.search(ex.nutrition_text))
        ex.nutrients = _nutrients(ex.nutrition_text)
        ex.total_fat_value = _nutrient_number(ex.nutrition_text, r"total\s+fat|कुल\s+वसा|మొత్తం\s+కొవ్వు")
        ex.total_fat_per_100 = ex.per_100 and ex.total_fat_value is not None
        ex.added_sugar_value = _nutrient_number(ex.nutrition_text, r"added\s+sugars?|अतिरिक्त\s+शर्करा|చేర్చిన\s+చక్కెర")
        ex.trans_fat_value = _nutrient_number(ex.nutrition_text, r"trans\s+fat|ट्रांस\s+वसा|ట్రాన్స్")

    ex.allergen_text, ex.may_contain_text = _allergen_lines(raw, sections.get("allergen"))
    _veg_marks(ex, raw)
    if ex.ingredients_text:
        ex.animal_hits = _unique([match.group(0) for match in ANIMAL_RE.finditer(ex.ingredients_text)])

    ex.licence_hits = find_licence_hits(raw)
    fssai = FSSAI_RE.search(raw)
    ex.fssai_mention = fssai.group(0) if fssai else None

    maker = MANUFACTURER_RE.search(raw)
    if maker:
        ex.manufacturer_text = _first_line(maker.group(1))
        window = raw[maker.start() : maker.start() + 220]
        ex.manufacturer_has_address = bool(ADDRESS_RE.search(window))
    importer = IMPORTER_RE.search(raw)
    if importer:
        ex.importer_text = _first_line(importer.group(1))
        window = raw[importer.start() : importer.start() + 220]
        ex.importer_has_address = bool(ADDRESS_RE.search(window))
        ex.imported = True

    net = NET_RE.search(raw)
    ex.net_quantity = net.group(1).strip() if net else None
    mrp = MRP_RE.search(raw)
    ex.mrp = mrp.group(1) if mrp else None
    if mrp:
        around = raw[max(0, mrp.start() - 20) : mrp.end() + 80]
        ex.mrp_tax_phrase = bool(TAX_RE.search(around) or TAX_RE.search(raw))
    batch = BATCH_RE.search(raw)
    ex.batch = batch.group(1) if batch else None

    mfg = MFG_RE.search(raw)
    if mfg:
        ex.date_mfg = _clean_date(mfg.group(1))
        ex.date_mfg_pos = mfg.start()
    exp = EXP_RE.search(raw)
    if exp and not _is_best_before_only(raw, exp.start()):
        ex.date_expiry = _clean_date(exp.group(1))
        ex.date_expiry_pos = exp.start()
    best = BEST_RE.search(raw)
    if best:
        ex.date_best_before = _clean_date(best.group(1))

    email = EMAIL_RE.search(raw)
    ex.email = email.group(0) if email else None
    phone = PHONE_RE.search(raw)
    ex.phone = phone.group(0) if phone else None
    care = CARE_RE.search(raw)
    if care:
        ex.care_text = " ".join(raw[care.start() : care.start() + 240].split())
        ex.care_has_address = bool(ADDRESS_RE.search(ex.care_text))

    _origin(ex, raw)
    return ex


def _is_best_before_only(raw: str, index: int) -> bool:
    window = raw[max(0, index - 12) : index + 12]
    return bool(re.search(r"best\s*before", window, re.I))


def _sections(text: str) -> dict[str, str]:
    lines = text.splitlines()
    marks: list[tuple[int, str]] = []
    for index, line in enumerate(lines):
        stripped = line.strip()
        for key, pattern in HEADER_RES:
            if pattern.search(stripped):
                marks.append((index, key))
                break
    found: dict[str, list[str]] = {}
    for position, (start, key) in enumerate(marks):
        end = marks[position + 1][0] if position + 1 < len(marks) else len(lines)
        found.setdefault(key, []).append("\n".join(lines[start:end]).strip())
    return {key: "\n".join(parts).strip() for key, parts in found.items()}


def _product_name(text: str) -> str | None:
    match = NAME_RE.search(text)
    if match:
        return _first_line(match.group(1))[:120]
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or re.search(r"synthetic sample|not a real product", stripped, re.I):
            continue
        if HEADER_RES and any(pattern.search(stripped) for _, pattern in HEADER_RES):
            continue
        if len(stripped) >= 3:
            return stripped[:120]
    return None


def _line_starting(text: str, prefixes: tuple[str, ...]) -> str | None:
    for line in text.splitlines():
        if any(line.strip().lower().startswith(prefix.lower()) for prefix in prefixes):
            return line.strip()
    return None


def _split_ingredients(block: str) -> list[str]:
    if not block:
        return []
    body = re.sub(
        r"^.*?(?:ingredients|list of ingredients|सामग्री|अवयव|పదార్థాలు)\s*[:\-–]?\s*",
        "",
        block,
        count=1,
        flags=re.I | re.S,
    )
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    for char in body:
        if char == "(":
            depth += 1
        elif char == ")":
            depth = max(0, depth - 1)
        if char == "," and depth == 0:
            parts.append("".join(buf).strip(" .\n"))
            buf = []
        else:
            buf.append(char)
    tail = "".join(buf).strip(" .\n")
    if tail:
        parts.append(tail)
    return [part for part in parts if len(part) > 1]


def _nutrients(block: str) -> dict[str, str]:
    found: dict[str, str] = {}
    checks = {
        "energy": lambda: bool(re.search(r"\benergy\b|ऊर्जा|శక్తి", block, re.I))
        or any(re.search(r"\bkcal\b", line, re.I) and not re.search(r"\bRDA\b|basis", line, re.I) for line in block.splitlines()),
        "protein": lambda: bool(re.search(r"\bprotein\b|प्रोटीन|ప్రోటీన్", block, re.I)),
        "carbohydrate": lambda: bool(re.search(r"\bcarbohydrates?\b|\bcarbs?\b|कार्बोहाइड्रेट|కార్బోహైడ్రేట్", block, re.I)),
        "total_sugars": lambda: _has_total_sugar(block),
        "added_sugars": lambda: bool(re.search(r"added\s+sugars?|अतिरिक्त\s+शर्करा|చేర్చిన\s+చక్కెర", block, re.I)),
        "total_fat": lambda: _has_total_fat(block),
        "saturated_fat": lambda: bool(re.search(r"saturated\s+fat|संतृप्त|సంతృప్త", block, re.I)),
        "trans_fat": lambda: bool(re.search(r"trans\s+fat|ट्रांस|ట్రాన్స్", block, re.I)),
        "sodium": lambda: bool(re.search(r"\bsodium\b|सोडियम|సోడియం", block, re.I)),
        "serving": lambda: bool(re.search(r"\bservings?\b|\bper serve\b|सर्विंग|సర్వింగ్", block, re.I)),
        "rda": lambda: bool(re.search(r"\bRDA\b|recommended dietary", block, re.I)),
        "cholesterol": lambda: bool(re.search(r"\bcholesterol\b", block, re.I)),
    }
    for key, test in checks.items():
        if test():
            found[key] = key.replace("_", " ")
    return found


def _has_total_sugar(block: str) -> bool:
    if re.search(r"total\s+sugars?|कुल\s+शर्करा|మొత్తం\s+చక్కెర", block, re.I):
        return True
    for line in block.splitlines():
        if re.search(r"\bsugars?\b|शर्करा|చక్కెర", line, re.I) and not re.search(r"added|अतिरिक्त|చేర్చిన", line, re.I):
            return True
    return False


def _has_total_fat(block: str) -> bool:
    if re.search(r"total\s+fat|कुल\s+वसा|మొత్తం\s+కొవ్వు", block, re.I):
        return True
    for line in block.splitlines():
        if re.search(r"\bfat\b|वसा|కొవ్వు", line, re.I) and not re.search(
            r"saturated|trans|mono|poly|संतृप्त|ट्रांस|సంతృప్త|ట్రాన్స్", line, re.I
        ):
            return True
    return False


def _nutrient_number(block: str, label: str) -> float | None:
    match = re.search(
        r"(?:" + label + r")\s*[:\-]?\s*(?:not\s+more\s+than\s*)?(\d+(?:\.\d+)?)",
        block,
        re.I,
    )
    if not match or match.group(1) is None:
        return None
    try:
        return float(match.group(1))
    except ValueError:
        return None


def _allergen_lines(text: str, section: str | None) -> tuple[str, str]:
    contains: list[str] = []
    maybe: list[str] = []
    if section:
        contains.append(section)
    for line in text.splitlines():
        stripped = line.strip()
        if re.match(r"(?i)may\s+contain\b", stripped):
            maybe.append(stripped)
            continue
        if re.match(r"(?i)contains\b", stripped):
            if re.search(r"(?i)caffeine|plant sterol|phytosterol|isomaltulose|laxative", stripped) and not re.search(
                r"(?i)\b(milk|wheat|nut|egg|soy|fish|sulphite|sulfite|oat)\b", stripped
            ):
                continue
            contains.append(stripped)
    return " ".join(contains), " ".join(maybe)


def _veg_marks(ex: Extracted, text: str) -> None:
    masked = NONVEG_WORD_RE.sub(" ", text)
    nonveg = bool(NONVEG_WORD_RE.search(text) or BROWN_RE.search(text))
    veg = bool(VEG_WORD_RE.search(masked) or GREEN_RE.search(text))
    if nonveg and veg:
        ex.veg_word = "veg and non-veg"
    elif nonveg:
        ex.veg_word = "nonveg"
    elif veg:
        ex.veg_word = "veg"
    bits = []
    if GREEN_RE.search(text):
        bits.append("green circle")
    if BROWN_RE.search(text):
        bits.append("brown triangle")
    ex.symbol_described = ", ".join(bits) if bits else None


def _origin(ex: Extracted, text: str) -> None:
    country_match = re.search(
        r"(?:country of origin|imported from|product of|मूल देश|మూల దేశం)\s*[:\-]?\s*([^\n]{2,60})",
        text,
        re.I,
    )
    if not country_match:
        return
    raw_value = country_match.group(1).strip(" .")
    if re.match(r"(?i)not\b", raw_value):
        return
    value = re.split(r"[.;]", raw_value)[0].strip()
    if not value:
        return
    cue = text[max(0, country_match.start() - 8) : country_match.start() + 24]
    if value.casefold() in INDIA_NAMES and re.search(r"country of origin", cue, re.I):
        ex.country = value
        return
    ex.country = value
    if re.search(r"product of|imported from|country of origin", cue, re.I):
        if value.casefold() not in INDIA_NAMES:
            ex.imported = True


def _clean_date(raw: str) -> str:
    raw = raw.strip()
    match = DATE_TOKEN_RE.search(raw)
    return match.group(1) if match else raw[:32].strip(" .")


def _first_line(value: str) -> str:
    return value.strip().splitlines()[0].strip(" .")[:180]


def _unique(values: list[str]) -> list[str]:
    seen: list[str] = []
    for value in values:
        text = value if isinstance(value, str) else " ".join(value)
        token = text.strip()
        if token and token.casefold() not in {item.casefold() for item in seen}:
            seen.append(token)
    return seen
