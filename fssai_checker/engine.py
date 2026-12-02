"""Apply the rule file to an extracted label. Clause text stays in the rule file."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

from fssai_checker.allergens import assess_allergens
from fssai_checker.extract import Extracted
from fssai_checker.licence import read_licence
from fssai_checker.options import CheckOptions
from fssai_checker.ruleset import Ruleset, load_ruleset

OIL_BANNED_RE = re.compile(
    r"super[-\s]?refined|extra[-\s]?refined|micro[-\s]?refined|double[-\s]?refined|ultra[-\s]?refined",
    re.I,
)
ADDITIVE_CLASS_RE = re.compile(
    r"preservative|emulsifier|stabiliser|stabilizer|colour|color|antioxidant|sweetener|"
    r"acidity regulator|thickener|flavou?r|raising agent|anti-?caking",
    re.I,
)
VEG_EXEMPT_RE = re.compile(
    r"mineral water|packaged drinking water|carbonated water|liquid milk|"
    r"\bmilk powders?\b|skimmed milk powder|\bhoney\b|alcoholic beverage|\bbeer\b|\bwine\b|\bwhisky\b|\bwhiskey\b",
    re.I,
)
OTHER_SWEETENERS = ("acesulfame", "sucralose", "saccharin", "steviol", "neotame")


@dataclass
class Outcome:
    verdict: str
    detail: str
    evidence: str | None = None
    attention: bool | None = None


@dataclass
class Finding:
    id: str
    title: str
    category: str
    citation: str
    instrument: str
    citation_status: str
    requirement: str
    verdict: str
    detail: str
    evidence: str | None
    affects_overall: bool
    attention: bool
    mandatory: bool

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "category": self.category,
            "citation": self.citation,
            "instrument": self.instrument,
            "citation_status": self.citation_status,
            "requirement": self.requirement,
            "verdict": self.verdict,
            "detail": self.detail,
            "evidence": self.evidence,
            "affects_overall": self.affects_overall,
            "attention": self.attention,
            "mandatory": self.mandatory,
        }


def ok(detail: str, evidence: str | None = None) -> Outcome:
    return Outcome("pass", detail, evidence)


def miss(detail: str, evidence: str | None = None) -> Outcome:
    return Outcome("missing", detail, evidence)


def review(detail: str, evidence: str | None = None) -> Outcome:
    return Outcome("needs_review", detail, evidence)


def verify(detail: str, evidence: str | None = None, attention: bool = False) -> Outcome:
    return Outcome("verify", detail, evidence, attention=attention)


def na(detail: str) -> Outcome:
    return Outcome("not_applicable", detail)


class Context:
    def __init__(self, extracted: Extracted, options: CheckOptions):
        self.ex = extracted
        self.opt = options.normalised()

    def imported(self) -> bool:
        if self.opt.imported == "yes":
            return True
        if self.opt.imported == "no":
            return False
        return self.ex.imported


def evaluate(extracted: Extracted, options: CheckOptions | None = None, ruleset: Ruleset | None = None) -> list[Finding]:
    ruleset = ruleset or load_ruleset()
    ctx = Context(extracted, options or CheckOptions())
    sources = {item["id"]: item["name"] for item in ruleset.meta.get("sources", [])}
    findings: list[Finding] = []
    for rule in ruleset.rules:
        fn = CHECKS.get(rule.id)
        if fn is None:
            outcome = verify(f"No checker is wired for {rule.id}.", attention=True)
        else:
            outcome = fn(ctx)
        attention = outcome.attention
        if attention is None:
            attention = outcome.verdict in {"missing", "needs_review"}
        affects = bool(rule.affects_overall) and outcome.verdict not in {"pass", "not_applicable"}
        findings.append(
            Finding(
                id=rule.id,
                title=rule.title,
                category=rule.category,
                citation=rule.citation,
                instrument=sources.get(rule.instrument, rule.instrument),
                citation_status=rule.citation_status,
                requirement=rule.requirement,
                verdict=outcome.verdict,
                detail=outcome.detail,
                evidence=_clip(outcome.evidence),
                affects_overall=affects,
                attention=attention,
                mandatory=rule.mandatory,
            )
        )
    return findings


def overall_status(findings: list[Finding]) -> str:
    if any(item.verdict == "missing" and item.affects_overall for item in findings):
        return "missing"
    if any(
        item.affects_overall and (item.verdict == "needs_review" or (item.verdict == "verify" and item.attention))
        for item in findings
    ):
        return "needs_review"
    return "pass"


def _clip(value: str | None, limit: int = 280) -> str | None:
    if not value:
        return None
    text = " ".join(value.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _nutrition_skip(ctx: Context) -> str | None:
    ex = ctx.ex
    if ctx.opt.nutrition_exempt == "yes":
        return (
            "You marked this food as exempt from mandatory nutrition labelling. "
            "Confirm it is one of the classes in regulation 5(3)(c)."
        )
    if ctx.opt.nutrition_exempt != "no":
        reason = _auto_nutrition_exempt(ex)
        if reason:
            return reason
    if ctx.opt.non_retail and not ex.nutrition_text:
        return (
            "A non-retail container may give nutrition information in the accompanying documents "
            "(regulation 10(2)(c))."
        )
    if ctx.opt.small_pack and not ex.nutrition_text:
        return (
            "A pack with a surface area up to 100 cm² may omit nutrition information on that pack "
            "(regulation 8(1)). It still has to appear on the multi-unit pack."
        )
    return None


def _auto_nutrition_exempt(ex: Extracted) -> str | None:
    name = ex.product_name or ""
    if re.search(r"\b(iodised|iodized|edible|common|table)?\s*salt\b", name, re.I) and not re.search(
        r"sprinkle|masala|seasoning|namkeen", name, re.I
    ):
        if re.search(r"\bsalt\b", name, re.I):
            return (
                "The product name reads as salt. Salt and salt substitutes are exempt from mandatory "
                "nutrition labelling under regulation 5(3)(c)(v). Confirm that is the food."
            )
    if re.search(r"\b(mineral water|packaged drinking water)\b", name, re.I):
        return (
            "Waters intended for human consumption are exempt under regulation 5(3)(c)(iii) "
            "where the only added ingredient is carbon dioxide. Confirm that."
        )
    if re.fullmatch(r"(?:black |green |leaf )?(?:tea|coffee|vinegar)(?: powder)?", name.strip(), re.I):
        return (
            "Plain tea, coffee and vinegar are among the foods that can be exempt under regulation 5(3)(c) "
            "when other ingredients do not change the nutrition. Confirm the exact class."
        )
    return None


def _nutrient(key: str, label: str):
    def check(ctx: Context) -> Outcome:
        reason = _nutrition_skip(ctx)
        if reason:
            return na(reason)
        if key in {"saturated_fat", "trans_fat"} and _fat_proviso_waives(ctx):
            if key in ctx.ex.nutrients:
                return ok(f"{label} is declared. Total fat is at or below 0.5 g per 100 g, so the proviso would also have allowed it to be omitted.")
            return na(
                "Total fat is declared at or below 0.5 g per 100 g. This checker treats that as not more than "
                "0.5 percent. The proviso to regulation 5(3)(b)(ii)(C) then does not require saturated fat and trans fat."
            )
        if key in ctx.ex.nutrients:
            return ok(f"{label} was read in the nutrition text.", ctx.ex.nutrition_text)
        if not ctx.ex.nutrition_text:
            return miss(f"{label} was not read. No nutrition block was found.")
        return miss(f"{label} was not read in the nutrition block.", ctx.ex.nutrition_text)

    return check


def _fat_proviso_waives(ctx: Context) -> bool:
    ex = ctx.ex
    return bool(ex.total_fat_per_100 and ex.total_fat_value is not None and ex.total_fat_value <= 0.5)


def check_language_script(ctx: Context) -> Outcome:
    ex = ctx.ex
    if ex.has_english or ex.has_devanagari:
        notes = ["English or Hindi in Devanagari was read."]
        if ex.has_telugu:
            notes.append("Telugu is also present. Regulation 4(5) allows another language in addition.")
        if ex.has_english and ex.has_devanagari:
            notes.append("This checker cannot tell whether the English and Hindi contradict each other.")
        return ok(" ".join(notes))
    if ex.has_telugu:
        return review(
            "The text that was read is in Telugu without English or Hindi. "
            "Regulation 4(5) requires English or Hindi in Devanagari. Another language may be added, not used alone."
        )
    return miss("No English or Hindi declaration was read.")


def check_name_of_food(ctx: Context) -> Outcome:
    if ctx.ex.product_name:
        return ok(f"Read the name as “{ctx.ex.product_name}”.", ctx.ex.product_name)
    return miss("No food name was read.")


def check_name_front_of_pack(ctx: Context) -> Outcome:
    if not ctx.ex.product_name:
        if ctx.opt.surface == "front":
            return miss("You marked this as the front of the pack, and no food name was read.")
        return na("No food name was read. The name rule already records that.")
    if ctx.opt.surface == "front":
        return ok(
            "You marked this text as the front of the pack, and a food name is present. "
            "Confirm it is the true name of the food, not only a brand.",
            ctx.ex.product_name,
        )
    return verify(
        "Regulation 5(1) puts the name on the front of the pack. "
        "A pasted label or a photo of an unknown panel does not show which face the words are on. "
        "Mark the text as the front if that is what you photographed.",
        ctx.ex.product_name,
        attention=False,
    )


def check_ingredients_list(ctx: Context) -> Outcome:
    items = ctx.ex.ingredient_items
    if len(items) == 1 or (ctx.ex.single_ingredient and items):
        return ok(
            "A single ingredient was read. Regulation 5(2) excepts single-ingredient foods from the list.",
            ctx.ex.ingredients_text,
        )
    if len(items) >= 2:
        return ok(f"An ingredient list of {len(items)} items was read.", ctx.ex.ingredients_text)
    if ctx.opt.non_retail:
        return na(
            "A non-retail container may give the ingredient list in the accompanying documents (regulation 10(2)(a))."
        )
    if ctx.opt.small_pack:
        return na(
            "A pack up to 100 cm² may omit the ingredient list on that pack (regulation 8(1)). "
            "It still has to appear on the multi-unit pack."
        )
    return miss("No ingredient list was read.")


def check_ingredients_order(ctx: Context) -> Outcome:
    if len(ctx.ex.ingredient_items) < 2:
        return na("Descending order only arises when the list has two or more ingredients.")
    return verify(
        "The list has several ingredients. Regulation 5(2)(b) requires descending order by weight or volume "
        "at the time of manufacture. The label does not show those weights, so the order is not scored.",
        ctx.ex.ingredients_text,
        attention=False,
    )


def check_additives(ctx: Context) -> Outcome:
    items = ctx.ex.ingredient_items
    flagged = [
        item
        for item in items
        if ADDITIVE_CLASS_RE.search(item) or re.search(r"\bINS\s*\d|\bE\s?\d{3}", item, re.I)
    ]
    if not flagged:
        if not items and ctx.opt.small_pack:
            return na("Additive declaration may be omitted on a pack up to 100 cm² (regulation 8(1)).")
        return na("No additive class, INS number or flavour declaration was read in the ingredient list.")
    artificial = [
        item
        for item in flagged
        if re.search(r"artificial\s+flavou?r", item, re.I) and not re.search(r"\([^)]*[A-Za-z]{3,}", item)
    ]
    weak = []
    for item in flagged:
        if item in artificial:
            continue
        named = re.search(r"\bINS\s*\d|\bE\s?\d{3}", item, re.I) or re.search(r"\([^)]*[A-Za-z]{3,}", item)
        natural = re.search(r"natural\s+flavou?r|nature\s+identical", item, re.I)
        if not named and not natural:
            weak.append(item)
    if artificial:
        return miss(
            "An artificial flavour needs its common name (regulation 5(5)(a)(i)): " + "; ".join(artificial)
        )
    if weak:
        return review(
            "An additive class was read without a specific name or INS number in the same ingredient: "
            + "; ".join(weak)
        )
    return ok("Additive classes are paired with a name, an INS number, or a natural-flavour class name.", "; ".join(flagged))


def check_allergens(ctx: Context) -> Outcome:
    waived = (ctx.opt.small_pack or ctx.opt.non_retail) and not ctx.ex.ingredient_items
    result = assess_allergens(ctx.ex, ingredients_waived=waived)
    return Outcome(result.status, result.detail, result.evidence)


def check_nutrition_basis(ctx: Context) -> Outcome:
    reason = _nutrition_skip(ctx)
    if reason:
        return na(reason)
    if ctx.ex.per_100:
        return ok("The nutrition text is given per 100 g or 100 ml.", ctx.ex.nutrition_text)
    if ctx.ex.single_pack_basis:
        return ok("The nutrition text uses a single-consumption-pack basis.", ctx.ex.nutrition_text)
    if ctx.ex.nutrition_text:
        return review(
            "A nutrition block was read, but not per 100 g or 100 ml and not per single consumption pack.",
            ctx.ex.nutrition_text,
        )
    return miss("No nutrition block was read.")


def check_nutrient_cholesterol(ctx: Context) -> Outcome:
    reason = _nutrition_skip(ctx)
    if reason:
        return na(reason)
    if not ctx.ex.animal_hits and ctx.ex.veg_word != "nonveg":
        return na(
            "The proviso requires cholesterol only for fat of animal origin where total fat is more than 0.5 percent. "
            "Nothing read here shows animal fat."
        )
    if "cholesterol" in ctx.ex.nutrients:
        return ok("Cholesterol was read. Confirm the food contains animal fat and total fat above 0.5 percent.", ctx.ex.nutrition_text)
    return verify(
        "Animal ingredients were read. Cholesterol is required only when the food contains fat of animal origin "
        "and total fat is more than 0.5 percent. Both conditions are not settled by the text, so this is not scored as missing.",
        attention=False,
    )


def check_veg_declaration(ctx: Context) -> Outcome:
    ex = ctx.ex
    if ex.product_name and VEG_EXEMPT_RE.search(ex.product_name):
        return na(
            "This product name is in the regulation 5(4) list of foods that do not carry the veg or non-veg mark. "
            "Confirm the food really is that product. Milk powders and honey are on the list; milk as an ingredient of another food is not."
        )
    has_green = bool(ex.symbol_described and "green" in ex.symbol_described)
    has_brown = bool(ex.symbol_described and "brown" in ex.symbol_described)
    says_veg = ex.veg_word in {"veg", "veg and non-veg"} or has_green
    says_nonveg = ex.veg_word in {"nonveg", "veg and non-veg"} or has_brown
    if not says_veg and not says_nonveg and ctx.opt.non_retail:
        return na(
            "A non-retail container may give the veg or non-veg declaration in the accompanying documents "
            "(regulation 10(2)(b))."
        )
    if says_veg and ex.animal_hits and not says_nonveg:
        return review(
            "The text reads as vegetarian, but the ingredients include "
            + ", ".join(ex.animal_hits)
            + ". Under the definitions, milk, milk products, honey and beeswax are vegetarian; egg, meat, fish and other animal foods are not.",
            ex.ingredients_text,
        )
    if says_nonveg and has_brown:
        return ok(
            "The text describes a brown triangle. Where egg is the only non-veg ingredient, an extra egg statement is allowed, not required.",
            ex.symbol_described,
        )
    if says_nonveg:
        return review(
            "Non-veg words were read. Regulation 5(4)(a) requires the symbol: a brown filled triangle inside a brown square. Confirm it on the pack."
        )
    if says_veg and has_green:
        return ok(
            "The text describes a green filled circle inside a square. Confirm the colour and the minimum size on the pack.",
            ex.symbol_described,
        )
    if says_veg:
        return review(
            "Veg words were read. Regulation 5(4)(b) requires the symbol: a green filled circle inside a green square. The word alone is not the mark."
        )
    return miss(
        "No veg or non-veg mark was read. Regulation 5(4) requires the symbol on packaged food outside the short exempt list."
    )


def check_veg_symbol_measure(ctx: Context) -> Outcome:
    if not ctx.ex.veg_word and not ctx.ex.symbol_described:
        return na("No mark was read to measure.")
    return verify(
        "Confirm the minimum size in the table under regulation 5(4)(c), a contrasting ground, and a place close to the name on the front (regulation 5(4)(d)). A text check cannot measure the mark.",
        attention=False,
    )


def check_manufacturer_address(ctx: Context) -> Outcome:
    ex = ctx.ex
    if ex.manufacturer_text and ex.manufacturer_has_address:
        return ok("A manufacturer, packer or marketer name was read with an address.", ex.manufacturer_text)
    if ex.manufacturer_text:
        return review(
            "A business name was read. A complete address (a street, plot or locality, and a pin code or the equivalent) was not.",
            ex.manufacturer_text,
        )
    return miss("No 'Manufactured by', 'Packed by' or 'Marketed by' name and address was read.")


def check_fssai_logo(ctx: Context) -> Outcome:
    if ctx.ex.fssai_mention:
        return ok("The word FSSAI was read. Confirm the official logo and that it contrasts with the background.", ctx.ex.fssai_mention)
    labelled = any(hit.labelled for hit in ctx.ex.licence_hits)
    if labelled:
        return review(
            "A licence label was read, but not the word FSSAI. The logo is a graphic and often does not survive OCR. Confirm the logo on the pack."
        )
    if ctx.opt.small_pack:
        return na(
            "The FSSAI logo and licence number may be omitted on a pack up to 100 cm² (regulation 8(1)). "
            "They still have to appear on the multi-unit pack."
        )
    return miss("The FSSAI name or logo was not read.")


def check_licence_number(ctx: Context) -> Outcome:
    hits = ctx.ex.licence_hits
    if not hits:
        if ctx.opt.small_pack:
            return na(
                "The licence number may be omitted on a pack up to 100 cm² (regulation 8(1)). "
                "It still has to appear on the multi-unit pack."
            )
        return miss("No FSSAI licence or registration number was read.")
    reads = [(hit, read_licence(hit.digits, labelled=hit.labelled)) for hit in hits]
    details = []
    for hit, reading in reads:
        prefix = "Next to a licence label: " if hit.labelled else "Not next to a licence label: "
        details.append(prefix + reading.detail)
    if ctx.ex.synthetic:
        details.append("This label is marked synthetic. The number is an example, not a business, and it will not be active on FoSCoS.")
    blob = " ".join(details)
    statuses = {reading.status for _, reading in reads}
    evidence = "; ".join(hit.evidence for hit, _ in reads)
    if statuses == {"ok"}:
        return ok(blob, evidence)
    if "bad" in statuses and "ok" not in statuses:
        return miss(blob, evidence)
    return review(blob, evidence)


def check_net_quantity(ctx: Context) -> Outcome:
    if ctx.ex.net_quantity:
        return ok(f"Net quantity read as {ctx.ex.net_quantity}.", ctx.ex.net_quantity)
    return miss("No net quantity in a weight or volume unit was read.")


def check_mrp(ctx: Context) -> Outcome:
    if not ctx.ex.mrp:
        return miss("No maximum retail price was read.")
    if ctx.ex.mrp_tax_phrase:
        return ok(f"MRP {ctx.ex.mrp} is marked inclusive of all taxes.", ctx.ex.mrp)
    return review(
        f"A price ({ctx.ex.mrp}) was read, but not the words that it is the maximum retail price inclusive of all taxes."
    )


def check_customer_care(ctx: Context) -> Outcome:
    ex = ctx.ex
    found = []
    if ex.phone:
        found.append(f"telephone {ex.phone}")
    if ex.email:
        found.append(f"e-mail {ex.email}")
    if ex.care_text:
        found.append("a care heading")
    if ex.phone and ex.email and ex.care_has_address:
        return ok("A consumer-care heading, telephone, e-mail and address were read.", ex.care_text)
    if ex.phone and ex.email and ex.care_text and ex.manufacturer_has_address:
        return review(
            "Telephone and e-mail were read. The care line itself did not show an address; the manufacturer block did. "
            "Rule 6(2) asks for the complaint contact's name and address as well.",
            ex.care_text,
        )
    if not ex.phone or not ex.email:
        what = ", ".join(found) if found else "nothing"
        return miss(
            "Rule 6(2) requires the complaint contact's name, address, telephone number and e-mail address. "
            f"Read: {what}.",
            ex.care_text,
        )
    return review(
        "Telephone and e-mail were read without a consumer-care address. Rule 6(2) also requires the name and address.",
        ex.care_text or ex.email,
    )


def check_batch_lot(ctx: Context) -> Outcome:
    if ctx.ex.batch:
        return ok(f"Lot, code or batch read as {ctx.ex.batch}.", ctx.ex.batch)
    if ctx.opt.small_pack:
        return na(
            "A lot, code or batch number may be omitted on a pack up to 100 cm² (regulation 8(1)). "
            "It still has to appear on the multi-unit pack."
        )
    return miss("No batch, lot or code number was read.")


def check_date_manufacture(ctx: Context) -> Outcome:
    if ctx.ex.date_mfg:
        return ok(f"Date of manufacture or packing read as {ctx.ex.date_mfg}.", ctx.ex.date_mfg)
    if ctx.opt.tiny_pack:
        return na(
            "A pack under 30 cm² may omit the date of manufacture from that pack (regulation 8(1)(a)). "
            "It still has to appear on the multi-unit pack."
        )
    return miss("Date of manufacture or packing was not read.")


def check_date_expiry(ctx: Context) -> Outcome:
    if ctx.ex.date_expiry:
        return ok(f"Expiry or use by read as {ctx.ex.date_expiry}.", ctx.ex.date_expiry)
    if ctx.opt.tiny_pack:
        return na(
            "A pack under 30 cm² may omit use-by or expiry from that pack (regulation 8(1)(a)). "
            "It still has to appear on the multi-unit pack."
        )
    extra = ""
    if ctx.ex.date_best_before:
        extra = (
            f" Best before ({ctx.ex.date_best_before}) was read. Regulation 5(10)(a) allows best before "
            "as optional extra information. It does not replace expiry or use by."
        )
    return miss("Expiry or use by was not read." + extra, ctx.ex.date_best_before)


def check_dates_grouped(ctx: Context) -> Outcome:
    if ctx.ex.date_mfg_pos is None or ctx.ex.date_expiry_pos is None:
        return na("Grouping is checked only when both the manufacture or packing date and the expiry or use-by date were read.")
    gap = abs(ctx.ex.date_mfg_pos - ctx.ex.date_expiry_pos)
    if gap <= 400:
        return ok("The two dates sit close together in the text.")
    return review(
        "Both dates were read, but they are far apart in the text. Regulation 5(10)(e) says they are grouped and given at one place."
    )


def check_date_format_short_life(ctx: Context) -> Outcome:
    start = _parse_date(ctx.ex.date_mfg)
    end = _parse_date(ctx.ex.date_expiry)
    if not start or not end:
        return na("The day-month-year form is checked only when both dates can be parsed.")
    start_date, start_has_day = start
    end_date, _end_has_day = end
    gap = abs((end_date - start_date).days)
    if gap > 92:
        return na(
            f"The dates are about {gap} days apart, so the three-month day-month-year form is not forced. "
            "A longer life may use month and year, and may also use a full date."
        )
    if start_has_day:
        return ok(f"The shelf life reads as about {gap} days and the manufacture date includes a day.")
    return review(
        f"The dates are about {gap} days apart, which is within three months, and the manufacture date has no day. "
        "Regulation 5(10)(b) asks for day, month and year on a shelf life up to three months."
    )


def check_date_storage(ctx: Context) -> Outcome:
    if not ctx.ex.date_mfg and not ctx.ex.date_expiry:
        return na("No date was read to attach a storage condition to.")
    if re.search(r"store|storage|refrigerat|cool and dry|शीत|నిల్వ", ctx.ex.raw_text, re.I):
        return ok("A storage phrase was read. Confirm it is the condition the date depends on, if any.")
    return verify(
        "If the date is valid only under a stated storage condition, regulation 5(10)(c) requires that condition. "
        "The text does not show whether the date depends on storage, so this is not scored as missing.",
        attention=False,
    )


def check_importer_address(ctx: Context) -> Outcome:
    if not ctx.imported():
        return na("An importer in India is required when the food is imported. This label was not read as imported.")
    if ctx.ex.importer_text and ctx.ex.importer_has_address:
        return ok("An importer name and address were read.", ctx.ex.importer_text)
    if ctx.opt.small_pack and not ctx.ex.importer_text:
        return na(
            "The importer's name and address may be omitted on a pack up to 100 cm² (regulation 8(1)). "
            "They still have to appear on the multi-unit pack."
        )
    if ctx.ex.importer_text:
        return review("An importer name was read without a complete address.", ctx.ex.importer_text)
    return miss("The label was read as imported, and no importer name and address in India was found.")


def check_country_of_origin(ctx: Context) -> Outcome:
    if not ctx.imported():
        return na("Country of origin is required for food imported into India. This label was not read as imported.")
    if ctx.ex.country:
        return ok(f"Country of origin read as {ctx.ex.country}.", ctx.ex.country)
    return miss(
        "The label was read as imported, and no country of origin was found. "
        "An Indian importer address is not the country of origin of the food."
    )


def check_import_regulations_note(ctx: Context) -> Outcome:
    if not ctx.imported():
        return na("The Import Regulations note applies when the food is imported.")
    return verify(
        "Imported products are also governed by the Food Safety and Standards (Import) Regulations, 2017, "
        "as regulation 5(11) states. Those regulations are not evaluated by this checker.",
        attention=False,
    )


def check_decl_caffeine(ctx: Context) -> Outcome:
    if not re.search(r"\bcaffeine\b", ctx.ex.raw_text, re.I):
        return na("Caffeine was not named. Plain tea or coffee is not assumed to contain added caffeine.")
    if re.search(r"contains\s+caffeine", ctx.ex.raw_text, re.I):
        return ok("CONTAINS CAFFEINE was read. Confirm it sits in a rectangular box; the box is not checked from text.")
    return miss("Caffeine is named in the text, and CONTAINS CAFFEINE was not read.")


def check_decl_aspartame(ctx: Context) -> Outcome:
    if not re.search(r"\baspartame\b", ctx.ex.raw_text, re.I):
        return na("Aspartame was not named.")
    if re.search(r"phenylketonuric", ctx.ex.raw_text, re.I):
        return ok(
            "Aspartame and a phenylketonurics warning were read. Confirm the boxed declaration also names the sweetener and the other applicable warnings."
        )
    return miss(
        "Aspartame is named. Schedule II requires a boxed declaration that the food contains it and that it is not recommended for phenylketonurics."
    )


def check_decl_other_sweeteners(ctx: Context) -> Outcome:
    found = [name for name in OTHER_SWEETENERS if re.search(rf"\b{name}\b", ctx.ex.raw_text, re.I)]
    if not found:
        return na("None of acesulfame potassium, sucralose, saccharin, steviol glycoside or neotame was named.")
    return verify(
        "Named sweetener: "
        + ", ".join(found)
        + ". Schedule II paragraphs 1(3) and 1(4) require a boxed warning. "
        "The compendium table does not yield a clean sentence for each sweetener, so the exact wording is left for you to check. It is not marked missing.",
        attention=True,
    )


def check_decl_msg(ctx: Context) -> Outcome:
    if not re.search(r"\bMSG\b|monosodium glutamate|\bINS\s*621\b", ctx.ex.raw_text, re.I):
        return na("Monosodium glutamate was not named.")
    if re.search(r"not recommended for infants|below\s*-?\s*12\s*months", ctx.ex.raw_text, re.I):
        return ok("An MSG infant warning was read. Confirm the boxed wording, including pregnant women.")
    return miss(
        "Monosodium glutamate is named. Schedule II requires a declaration that it is not recommended for infants below 12 months and pregnant women."
    )


def check_decl_plant_sterol(ctx: Context) -> Outcome:
    if not re.search(r"plant sterol|phytosterol|plant stanol", ctx.ex.raw_text, re.I):
        return na("Plant sterol or stanol was not named.")
    has_medical = re.search(r"medical supervision", ctx.ex.raw_text, re.I)
    has_limit = re.search(r"3\s*g", ctx.ex.raw_text, re.I)
    if has_medical and has_limit:
        return ok("A plant-sterol medical-supervision line and the 3 g limit were read. Confirm the quantity per 100 g or 100 ml.")
    return miss(
        "Plant sterol or stanol is named. Schedule II paragraph 1(10) requires the contains line, the medical-supervision line, and the warning not to exceed 3 g a day."
    )


def check_decl_milk_powder_infant(ctx: Context) -> Outcome:
    name = ctx.ex.product_name or ""
    if not re.search(r"milk powder|skimmed milk powder|condensed milk", name, re.I):
        return na("The product name is not milk powder, skimmed milk powder or condensed milk.")
    if re.search(r"not\s+to\s+be\s+used\s*for\s+infants\s+below\s+six\s+months", ctx.ex.raw_text, re.I):
        return ok("The six-month infant statement was read.")
    return miss(
        "Milk powder or condensed milk was read as the product name. Schedule II paragraph 2.3 requires a statement that it is not to be used for infants below six months."
    )


def check_decl_multisource_oil(ctx: Context) -> Outcome:
    if not re.search(r"multi[-\s]?source edible oil|blended edible oil|admixture of edible oils|vegetable oil blend", ctx.ex.raw_text, re.I):
        return na("No multi-source or blended edible-oil declaration was read. A single oil used as one ingredient of another food is not this rule.")
    loose = re.search(r"not to be sold loose", ctx.ex.raw_text, re.I)
    percent = re.search(r"\d+(?:\.\d+)?\s*(?:%|per\s*cent|percent)", ctx.ex.raw_text, re.I)
    if loose and percent:
        return ok(
            "MULTI-SOURCE wording, a percent and NOT TO BE SOLD LOOSE were read. Font size and front-of-pack placement are not measured."
        )
    return miss(
        "A blended or multi-source edible oil was read. Schedule II paragraph 2.1(4) requires MULTI-SOURCE EDIBLE OIL, the name and percent of each oil, and NOT TO BE SOLD LOOSE."
    )


def check_decl_oil_superlatives(ctx: Context) -> Outcome:
    name = ctx.ex.product_name or ""
    if not re.search(r"\b(oil|vanaspati|fat spread)\b", name, re.I):
        return na("The product name is not an edible oil, vanaspati or fat spread, so the refined-oil wording rule is not applied.")
    match = OIL_BANNED_RE.search(ctx.ex.raw_text)
    if match:
        return miss(
            f"The expression “{match.group(0)}” is one of the wording forms Schedule II paragraph 2.1(1) does not allow on refined oils and fats.",
            match.group(0),
        )
    return ok("None of Super-Refined, Extra-Refined, Micro-Refined, Double Refined or Ultra-Refined was read.")


def check_decl_coffee_chicory(ctx: Context) -> Outcome:
    text = ctx.ex.raw_text
    if not (re.search(r"\bcoffee\b", text, re.I) and re.search(r"\bchicory\b", text, re.I)):
        return na("Both coffee and chicory were not named.")
    coffee = re.search(r"coffee[^%\n]{0,40}?(\d+(?:\.\d+)?)\s*(?:%|percent)", text, re.I)
    chicory = re.search(r"chicory[^%\n]{0,40}?(\d+(?:\.\d+)?)\s*(?:%|percent)", text, re.I)
    if coffee and chicory:
        return ok(
            f"Coffee {coffee.group(1)} percent and chicory {chicory.group(1)} percent were read. "
            "The amended Schedule II paragraph 2.2 wording is recorded as in force from 1 July 2026. Front-of-pack placement is not measured."
        )
    return miss("Coffee and chicory are both named. Schedule II paragraph 2.2 requires the percent of each on the front.")


def check_decl_fortified(ctx: Context) -> Outcome:
    if not re.search(r"\bfortified\b", ctx.ex.raw_text, re.I):
        return na("No fortified claim was read.")
    match = re.search(r"fortified\s+with\s+([A-Za-z][A-Za-z ,]{2,40})", ctx.ex.raw_text, re.I)
    if match:
        return ok(
            f"Read “fortified with {match.group(1).strip()}”. Confirm the fortified logo on the pack. The logo is a graphic and is not scored from text.",
            match.group(0),
        )
    return miss("The word fortified was read without “fortified with” and the name of the fortificant (Schedule I, paragraph (1)).")


def check_decl_organic_logo(ctx: Context) -> Outcome:
    if not re.search(r"\borganic\b", ctx.ex.raw_text, re.I):
        return na("No organic claim was read.")
    return verify(
        "The word organic was read. Schedule I paragraph (2) requires the logo on certified organic food. The logo is a graphic, so this is a visual check, not a failure.",
        attention=False,
    )


def check_decl_gluten_free_plant(ctx: Context) -> Outcome:
    if not re.search(r"gluten[-\s]?free", ctx.ex.raw_text, re.I):
        return na("No gluten-free claim was read.")
    if re.search(r"plant where gluten containing products are manufactured", ctx.ex.raw_text, re.I):
        return ok("A shared-plant gluten statement was read.")
    return verify(
        "A gluten-free claim was read. Schedule II paragraph 2.5 requires a plant statement only if the food is made where gluten-containing food is also made. That fact is not on the label, so it is not marked missing.",
        attention=False,
    )


def check_decl_pan_masala(ctx: Context) -> Outcome:
    name = ctx.ex.product_name or ""
    if re.search(r"pan masala", name, re.I):
        if re.search(r"chewing of pan masala is injurious to health", ctx.ex.raw_text, re.I):
            return ok("The pan masala warning was read. The rule that it cover 50 percent of the front is not measured.")
        return miss("The product name is pan masala. Schedule II requires the warning that chewing it is injurious to health.")
    if re.search(r"\bsupari\b", name, re.I):
        if re.search(r"chewing of supari is injurious to health", ctx.ex.raw_text, re.I):
            return ok("The supari warning was read.")
        return miss("The product name is supari. Schedule II requires the warning that chewing it is injurious to health.")
    return na("The product name is not pan masala or supari.")


def check_claim_conflict(ctx: Context) -> Outcome:
    text = ctx.ex.raw_text
    problems = []
    if ctx.ex.added_sugar_value is not None and ctx.ex.added_sugar_value > 0 and re.search(
        r"no added sugar|zero added sugar|sugar[-\s]?free", text, re.I
    ):
        problems.append(
            f"The panel declares added sugars at {ctx.ex.added_sugar_value:g}, and the label also says there is no added sugar or that it is sugar free."
        )
    if ctx.ex.trans_fat_value is not None and ctx.ex.trans_fat_value > 0 and re.search(
        r"trans[-\s]?fat[-\s]?free|zero trans|no trans fat", text, re.I
    ):
        problems.append(
            f"The panel declares trans fat at {ctx.ex.trans_fat_value:g}, and the label also says there is no trans fat."
        )
    if problems:
        return review(" ".join(problems) + " Regulation 4(3) forbids a false or misleading presentation.")
    return na("No direct contradiction between a claim and a number on the panel was read.")


def check_non_retail_statement(ctx: Context) -> Outcome:
    if not ctx.opt.non_retail:
        return na("Scored only when you mark the pack as a non-retail container.")
    if ctx.ex.non_retail_phrase:
        return ok("NOT FOR RETAIL SALE was read.")
    return miss("You marked this as a non-retail container. Regulation 10(4) requires the statement NOT FOR RETAIL SALE.")


def check_milk_logo_future(ctx: Context) -> Outcome:
    name = ctx.ex.product_name or ""
    if not re.search(r"\b(milk powder|skimmed milk|whole milk|toned milk|curd|dahi|paneer|yoghurt|yogurt|ghee|cheese)\b", name, re.I):
        return na("The product name is not a milk or milk product, so the 2028 milk-logo note is not applied.")
    return verify(
        "The Second Amendment Regulations, 2026, notified on 6 November 2026, insert a milk logo as Schedule I paragraph (3) "
        "and come into force on 1 July 2028. Absence of that logo is not a failure before that date.",
        attention=False,
    )


def check_instructions_for_use(ctx: Context) -> Outcome:
    if ctx.ex.has_instructions:
        return ok("A direction or storage-after-opening phrase was read. Confirm it is enough for safe use.")
    return verify(
        "No directions were read. Regulation 5(13) requires them only where the food needs directions for proper use or for health and safety. That need is not settled by an empty line, so this is not scored as missing.",
        attention=False,
    )


def check_fopl_status(ctx: Context) -> Outcome:
    return verify(
        "Front-of-pack nutrition warnings are not a notified requirement of the 2020 regulations in compendium Version VIII "
        "(09.09.2025). On 26 November 2026 the Supreme Court of India directed FSSAI to finalise a draft red-hexagon scheme. "
        "Until a gazette amendment is notified, a missing symbol is not a failure under these rules.",
        attention=False,
    )


def check_display_legibility(ctx: Context) -> Outcome:
    return verify(
        "Regulation 6(3) sets a minimum height for numerals and letters on the principal display panel. "
        "A photograph is not scaled to the pack, so height, contrast and panel area are not scored.",
        attention=False,
    )


def _parse_date(value: str | None) -> tuple[datetime, bool] | None:
    if not value:
        return None
    token = value.strip()
    formats = [
        ("%d/%m/%Y", True),
        ("%d-%m-%Y", True),
        ("%d.%m.%Y", True),
        ("%d/%m/%y", True),
        ("%d-%m-%y", True),
        ("%d %b %Y", True),
        ("%d %B %Y", True),
        ("%b %Y", False),
        ("%B %Y", False),
    ]
    for fmt, has_day in formats:
        try:
            return datetime.strptime(token, fmt), has_day
        except ValueError:
            continue
    return None


CHECKS = {
    "language_script": check_language_script,
    "name_of_food": check_name_of_food,
    "name_front_of_pack": check_name_front_of_pack,
    "ingredients_list": check_ingredients_list,
    "ingredients_order": check_ingredients_order,
    "additives": check_additives,
    "allergens": check_allergens,
    "nutrition_basis": check_nutrition_basis,
    "nutrient_energy": _nutrient("energy", "Energy"),
    "nutrient_protein": _nutrient("protein", "Protein"),
    "nutrient_carbohydrate": _nutrient("carbohydrate", "Carbohydrate"),
    "nutrient_total_sugars": _nutrient("total_sugars", "Total sugars"),
    "nutrient_added_sugars": _nutrient("added_sugars", "Added sugars"),
    "nutrient_total_fat": _nutrient("total_fat", "Total fat"),
    "nutrient_saturated_fat": _nutrient("saturated_fat", "Saturated fat"),
    "nutrient_trans_fat": _nutrient("trans_fat", "Trans fat"),
    "nutrient_sodium": _nutrient("sodium", "Sodium"),
    "nutrient_serving": _nutrient("serving", "Serving size and number of servings"),
    "nutrient_rda": _nutrient("rda", "Per-serve RDA contribution"),
    "nutrient_cholesterol": check_nutrient_cholesterol,
    "veg_declaration": check_veg_declaration,
    "veg_symbol_measure": check_veg_symbol_measure,
    "manufacturer_address": check_manufacturer_address,
    "fssai_logo": check_fssai_logo,
    "licence_number": check_licence_number,
    "net_quantity": check_net_quantity,
    "mrp": check_mrp,
    "customer_care": check_customer_care,
    "batch_lot": check_batch_lot,
    "date_manufacture": check_date_manufacture,
    "date_expiry": check_date_expiry,
    "dates_grouped": check_dates_grouped,
    "date_format_short_life": check_date_format_short_life,
    "date_storage": check_date_storage,
    "importer_address": check_importer_address,
    "country_of_origin": check_country_of_origin,
    "import_regulations_note": check_import_regulations_note,
    "decl_caffeine": check_decl_caffeine,
    "decl_aspartame": check_decl_aspartame,
    "decl_other_sweeteners": check_decl_other_sweeteners,
    "decl_msg": check_decl_msg,
    "decl_plant_sterol": check_decl_plant_sterol,
    "decl_milk_powder_infant": check_decl_milk_powder_infant,
    "decl_multisource_oil": check_decl_multisource_oil,
    "decl_oil_superlatives": check_decl_oil_superlatives,
    "decl_coffee_chicory": check_decl_coffee_chicory,
    "decl_fortified": check_decl_fortified,
    "decl_organic_logo": check_decl_organic_logo,
    "decl_gluten_free_plant": check_decl_gluten_free_plant,
    "decl_pan_masala": check_decl_pan_masala,
    "claim_conflict": check_claim_conflict,
    "non_retail_statement": check_non_retail_statement,
    "milk_logo_future": check_milk_logo_future,
    "instructions_for_use": check_instructions_for_use,
    "fopl_status": check_fopl_status,
    "display_legibility": check_display_legibility,
}

# Imported so a typo between the rule file and the checkers fails the test, not a live screen.
_RULE_IDS = {rule.id for rule in load_ruleset().rules}
if _RULE_IDS != set(CHECKS):
    missing = sorted(_RULE_IDS - set(CHECKS))
    extra = sorted(set(CHECKS) - _RULE_IDS)
    raise RuntimeError(f"Rule file and checkers differ. Missing checkers: {missing}. Extra checkers: {extra}.")
