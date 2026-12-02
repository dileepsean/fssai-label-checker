"""Regulation 5(14) allergen screen.

The declaration names are the ones the regulation states: the cereal's own name,
Crustacean, Milk, Egg, Fish, Nut, Soy, sulphite. A more specific kitchen name
(prawn, peanut, dairy) is recorded as needs-review, not as a pass.
Oils derived from these foods are not flagged, following the proviso in the compendium.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from fssai_checker.extract import Extracted


@dataclass
class AllergenHit:
    key: str
    label: str
    evidence: str
    accept: list[re.Pattern[str]] = field(default_factory=list)
    partial: list[re.Pattern[str]] = field(default_factory=list)


@dataclass
class AllergenAssessment:
    status: str
    detail: str
    evidence: str | None = None


def _p(patterns: list[str]) -> list[re.Pattern[str]]:
    return [re.compile(pattern, re.I) for pattern in patterns]


SPECS: list[dict] = [
    {
        "group": "cereal",
        "items": [
            ("wheat", "wheat (name of the cereal)", [r"\bwheat\b|गेहूं|గోధుమ|\bmaida\b|\batta\b|sooji|suji|semolina"], [r"\bwheat\b", r"गेहूं", r"గోధుమ"], [r"\bmaida\b", r"\batta\b", r"gluten"]),
            ("rye", "rye (name of the cereal)", [r"\brye\b"], [r"\brye\b"], []),
            ("barley", "barley (name of the cereal)", [r"\bbarley\b|जौ"], [r"\bbarley\b", r"जौ"], [r"gluten"]),
            ("oats", "oats (name of the cereal)", [r"\boats?\b|oatmeal|जई"], [r"\boats?\b", r"जई"], [r"gluten"]),
            ("spelt", "spelt (name of the cereal)", [r"\bspelt\b"], [r"\bspelt\b"], [r"gluten"]),
        ],
    },
    {
        "group": "crustacean",
        "items": [
            (
                "crustacean",
                "crustacean",
                [r"\b(prawns?|shrimps?|crabs?|lobsters?|crayfish|crustaceans?)\b"],
                [r"\bcrustaceans?\b"],
                [r"\bprawns?\b", r"\bshrimps?\b", r"\bcrabs?\b", r"\blobsters?\b"],
            )
        ],
    },
    {
        "group": "milk",
        "items": [
            (
                "milk",
                "milk",
                [r"(?<!coconut )(?<!cocoa )(?<!peanut )\b(milk|casein|whey|lactose|paneer|cheese|ghee|curd|khoa|cream|butter|buttermilk|दूध|पनीर|పాలు|పాల)\b"],
                [r"\bmilk\b", r"दूध", r"పాలు", r"పాల"],
                [r"\bdairy\b", r"\bcasein\b", r"\bwhey\b", r"\blactose\b", r"\bpaneer\b", r"\bcheese\b"],
            )
        ],
    },
    {
        "group": "egg",
        "items": [
            ("egg", "egg", [r"\beggs?\b|अंडा|अण्डा|గుడ్డు"], [r"\beggs?\b", r"अंडा", r"అండా", r"గుడ్డు"], [])
        ],
    },
    {
        "group": "fish",
        "items": [
            ("fish", "fish", [r"\bfish\b|मछली|చేప"], [r"\bfish\b", r"मछली", r"చేప"], [r"\btuna\b", r"\banchovy\b"])
        ],
    },
    {
        "group": "nut",
        "items": [
            (
                "nut",
                "nut",
                [r"\b(peanuts?|groundnuts?|almonds?|walnuts?|cashews?|pistachios?|hazelnuts?|pecans?)\b|मूंगफली"],
                [r"\bnut\b", r"\bnuts\b"],
                [r"\bpeanuts?\b", r"\bgroundnuts?\b", r"\balmonds?\b", r"\bwalnuts?\b", r"\bcashews?\b", r"मूंगफली"],
            )
        ],
    },
    {
        "group": "soy",
        "items": [
            ("soy", "soy", [r"\bsoya?\b|\bsoyabeans?\b|\bsoybeans?\b|सोया|సోయా"], [r"\bsoya?\b", r"सोया", r"సోయా"], [])
        ],
    },
    {
        "group": "sulphite",
        "items": [
            (
                "sulphite",
                "sulphite",
                [r"sulphites?|sulfites?|sulphur dioxide|sulfur dioxide|\bINS\s*22[0-8]\b"],
                [r"sulphites?", r"sulfites?"],
                [],
            )
        ],
    },
]


def assess_allergens(ex: Extracted, *, ingredients_waived: bool) -> AllergenAssessment:
    if not ex.ingredient_items and not ex.ingredients_text:
        if ingredients_waived:
            return AllergenAssessment(
                "needs_review",
                "The ingredient list is not required on this pack, but the allergen declaration in regulation 5(14) "
                "is not in that exemption. Without the ingredients, this checker cannot tell whether a Contains line is required.",
            )
        if ex.single_ingredient:
            return AllergenAssessment(
                "not_applicable",
                "No ingredient list was found. Single-ingredient foods are excepted from the list. "
                "If the food itself is one of the regulation 5(14) allergens, the proviso says a separate Contains line is not required.",
            )
        return AllergenAssessment(
            "needs_review",
            "No ingredient list was found, so the regulation 5(14) allergens could not be checked.",
        )

    hits = _hits(ex.ingredient_items)
    if not hits:
        return AllergenAssessment(
            "not_applicable",
            "No allergen from the regulation 5(14) list was detected in the ingredients. "
            "Oils derived from those foods are not flagged. This is not a laboratory result.",
            ex.ingredients_text,
        )
    if _product_is_the_allergen(ex, hits):
        return AllergenAssessment(
            "not_applicable",
            "The product itself appears to be the allergen and there is only one ingredient. "
            "The proviso to regulation 5(14) says the declaration is not required in that case.",
            ex.product_name,
        )

    declaration = ex.allergen_text or ""
    states = []
    for hit in hits:
        if any(pattern.search(declaration) for pattern in hit.accept):
            states.append((hit, "pass"))
        elif any(pattern.search(declaration) for pattern in hit.partial):
            states.append((hit, "partial"))
        else:
            states.append((hit, "absent"))

    passed = [hit.label for hit, state in states if state == "pass"]
    partial = [hit.label for hit, state in states if state == "partial"]
    absent = [hit.label for hit, state in states if state == "absent"]
    evidence = declaration or ex.ingredients_text

    if not partial and not absent:
        return AllergenAssessment(
            "pass",
            "Contains declaration covers: " + ", ".join(passed) + ".",
            evidence,
        )
    if absent:
        detail = "Missing a Contains declaration for: " + ", ".join(absent) + "."
        if partial:
            detail += " Named, but not with the word the regulation asks for: " + ", ".join(partial) + "."
        if ex.may_contain_text:
            detail += (
                " A 'may contain' line is the cross-contact form. It does not replace Contains "
                "for an ingredient that is used in the food."
            )
        return AllergenAssessment("missing", detail, evidence)
    return AllergenAssessment(
        "needs_review",
        "The label names the ingredient but not with the word regulation 5(14) specifies: "
        + ", ".join(partial)
        + ". Cereals are declared by the cereal's name; the others are declared as Crustacean, Milk, Egg, Fish, Nut, Soy or sulphite.",
        evidence,
    )


def _hits(items: list[str]) -> list[AllergenHit]:
    found: dict[str, AllergenHit] = {}
    for item in items:
        if _derived_oil(item):
            continue
        if re.search(r"coconut milk", item, re.I):
            item_for_milk = re.sub(r"coconut milk", " ", item, flags=re.I)
        else:
            item_for_milk = item
        for spec in SPECS:
            for key, label, detect, accept, partial in spec["items"]:
                haystack = item_for_milk if key == "milk" else item
                if not any(re.search(pattern, haystack, re.I) for pattern in detect):
                    continue
                if key in found:
                    if item not in found[key].evidence:
                        found[key].evidence += "; " + item
                    continue
                found[key] = AllergenHit(
                    key=key,
                    label=label,
                    evidence=item,
                    accept=_p(accept),
                    partial=_p(partial),
                )
    return list(found.values())


def _derived_oil(item: str) -> bool:
    if not re.search(r"\boil\b|तेल|నూనె", item, re.I):
        return False
    if re.search(r"lecithin|protein|flour|paste|\bbutter\b|\bnuts?\b|sauce", item, re.I):
        return False
    return True


def _product_is_the_allergen(ex: Extracted, hits: list[AllergenHit]) -> bool:
    if len(ex.ingredient_items) != 1 or not ex.product_name:
        return False
    name = ex.product_name
    return all(
        any(pattern.search(name) for pattern in hit.accept + hit.partial) or hit.key in name.casefold()
        for hit in hits
    )
