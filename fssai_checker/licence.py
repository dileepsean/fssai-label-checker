"""Format check for a 14-digit FSSAI licence or registration number.

The digit plan is the FSSAI letter of 19 July 2011 (No. 23-Dir(Enf)/FSSAI/2011):
14 digits; first digit 1 for a licence and 2 for a registration; the next two
digits for the state, UT or the central authority (00). FoSCoS FAQ repeats the
14-digit length and the 1 / 2 split.

A number that matches this pattern is not an active licence. Only FoSCoS shows that.
State codes stop at 35 in that letter. Later codes are reported for review,
not rejected as impossible.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

# State and UT codes printed in the 19 July 2011 letter.
STATE_CODES: dict[str, str] = {
    "00": "Central licensing authority",
    "01": "Andhra Pradesh",
    "02": "Arunachal Pradesh",
    "03": "Assam",
    "04": "Bihar",
    "05": "Chhattisgarh",
    "06": "Goa",
    "07": "Gujarat",
    "08": "Haryana",
    "09": "Himachal Pradesh",
    "10": "Jammu and Kashmir",
    "11": "Jharkhand",
    "12": "Karnataka",
    "13": "Kerala",
    "14": "Madhya Pradesh",
    "15": "Maharashtra",
    "16": "Manipur",
    "17": "Meghalaya",
    "18": "Mizoram",
    "19": "Nagaland",
    "20": "Orissa (as named in the 2011 letter)",
    "21": "Punjab",
    "22": "Rajasthan",
    "23": "Sikkim",
    "24": "Tamil Nadu",
    "25": "Tripura",
    "26": "Uttarakhand",
    "27": "Uttar Pradesh",
    "28": "West Bengal",
    "29": "Andaman and Nicobar Islands",
    "30": "Chandigarh",
    "31": "Dadra and Nagar Haveli",
    "32": "Daman and Diu",
    "33": "Delhi",
    "34": "Lakshadweep",
    "35": "Puducherry",
}

# Year codes the letter illustrates: 2011 is written as 11.
YEAR_MIN = 11
YEAR_MAX = 26

LABEL_RE = re.compile(
    r"(?:fssai|lic\.?\s*(?:no\.?|number)?|licen[cs]e\s*(?:no\.?|number)?"
    r"|लाइसेंस(?:\s*संख्या)?|లైసెన్స్)"
    r"\s*[:.\-]?\s*((?:\d[\d \-]{8,30}))",
    re.IGNORECASE,
)
BARE_RE = re.compile(r"(?<!\d)(\d{14})(?!\d)")


@dataclass(frozen=True)
class LicenceHit:
    digits: str
    labelled: bool
    evidence: str


@dataclass(frozen=True)
class LicenceRead:
    """status: ok | review | bad"""

    status: str
    detail: str


def _digits_only(raw: str) -> str:
    return re.sub(r"\D", "", raw)


def find_licence_hits(text: str) -> list[LicenceHit]:
    hits: list[LicenceHit] = []
    seen: set[str] = set()
    for match in LABEL_RE.finditer(text):
        digits = _digits_only(match.group(1))
        if len(digits) < 8 or digits in seen:
            continue
        seen.add(digits)
        start = max(0, match.start() - 12)
        end = min(len(text), match.end() + 8)
        hits.append(LicenceHit(digits=digits, labelled=True, evidence=" ".join(text[start:end].split())))
    if hits:
        return hits
    for match in BARE_RE.finditer(text):
        digits = match.group(1)
        if digits in seen:
            continue
        seen.add(digits)
        start = max(0, match.start() - 16)
        end = min(len(text), match.end() + 8)
        hits.append(LicenceHit(digits=digits, labelled=False, evidence=" ".join(text[start:end].split())))
    return hits


def read_licence(digits: str, *, labelled: bool, year_max: int | None = None) -> LicenceRead:
    if year_max is None:
        year_max = max(YEAR_MAX, datetime.now().year % 100)
    kind = "labelled" if labelled else "unlabelled"
    if len(digits) != 14 or not digits.isdigit():
        return LicenceRead(
            "bad",
            f"Found {len(digits)} digits ({digits}). A licence or registration number is 14 digits.",
        )
    first = digits[0]
    if first not in {"1", "2"}:
        return LicenceRead(
            "bad",
            f"{digits} does not start with 1 (licence) or 2 (registration).",
        )
    state = digits[1:3]
    year = int(digits[3:5])
    office = digits[5:8]
    serial = digits[8:14]
    type_name = "licence" if first == "1" else "registration"
    state_name = STATE_CODES.get(state)
    notes = [
        f"{digits} is 14 digits and starts with {first}, so it has the shape of a {type_name}.",
        f"Digits 4–5 are {digits[3:5]} (the 2011 letter writes the start year this way; 11 means 2011).",
        f"Digits 6–8 are office {office}; digits 9–14 are serial {serial}.",
        "This is a format reading only. It does not show that the number is active on FoSCoS.",
    ]
    if not labelled:
        notes.insert(
            1,
            "The 14-digit run was not printed next to a licence label, so confirm it is the FSSAI number.",
        )
    problems: list[str] = []
    if state_name is None:
        problems.append(
            f"Digits 2–3 are {state}, which is not in the state list of the 19 July 2011 letter "
            "(that list runs from 00 and 01 through 35). Telangana and Ladakh are later than the letter. "
            "Confirm the number on FoSCoS rather than treating it as invalid."
        )
    else:
        notes.insert(1, f"Digits 2–3 are {state} ({state_name}).")
    if year < YEAR_MIN or year > year_max:
        problems.append(
            f"The year code {digits[3:5]} is outside 11–{year_max}, the range illustrated by the 2011 letter "
            "up to the checker date. Confirm the number; do not assume it is forged."
        )
    if problems or not labelled:
        return LicenceRead("review", " ".join(notes + problems))
    return LicenceRead("ok", " ".join(notes))
