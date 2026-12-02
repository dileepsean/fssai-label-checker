"""Each synthetic label has the result the story in the catalog describes."""

from pathlib import Path

from fssai_checker.llm import supplement
from fssai_checker.options import CheckOptions
from fssai_checker.report import render_html, render_markdown, render_pdf
from fssai_checker.screen import screen_text

ROOT = Path(__file__).resolve().parents[1]
TEXT = ROOT / "samples" / "texts"


def _load(name: str) -> str:
    return (TEXT / name).read_text(encoding="utf-8")


def _verdict(name: str, rule_id: str, **options) -> str:
    result = screen_text(_load(name), CheckOptions(**options) if options else None)
    return result.finding(rule_id).verdict


def test_complete_labels_pass():
    for name in ("compliant_masala_oats.txt", "hindi_biscuits.txt", "telugu_avakaya.txt", "iodised_salt.txt"):
        result = screen_text(_load(name))
        assert result.overall == "pass", name
        assert result.finding("fopl_status").verdict == "verify"
        assert result.finding("ingredients_order").verdict in {"verify", "not_applicable"}


def test_masala_oats_reads_the_core_declarations():
    result = screen_text(_load("compliant_masala_oats.txt"))
    assert result.finding("licence_number").verdict == "pass"
    assert result.finding("allergens").verdict == "pass"
    assert result.finding("veg_declaration").verdict == "pass"
    assert result.finding("nutrient_added_sugars").verdict == "pass"
    assert result.finding("nutrient_sodium").verdict == "pass"
    assert "Central licensing authority" in result.finding("licence_number").detail
    assert result.extracted.synthetic is True


def test_incomplete_namkeen_is_missing_the_declarations_that_were_left_off():
    result = screen_text(_load("incomplete_namkeen.txt"))
    assert result.overall == "missing"
    assert result.finding("veg_declaration").verdict == "missing"
    assert result.finding("allergens").verdict == "missing"
    assert result.finding("licence_number").verdict == "missing"
    assert result.finding("fssai_logo").verdict == "missing"
    assert result.finding("nutrient_added_sugars").verdict == "missing"
    assert result.finding("nutrient_sodium").verdict == "missing"
    assert result.finding("date_expiry").verdict == "missing"
    assert "Best before" in result.finding("date_expiry").detail
    assert result.finding("customer_care").verdict == "missing"
    assert result.finding("nutrient_energy").verdict == "pass"


def test_import_country_and_nonveg_and_aspartame_and_dates_and_licence():
    imported = screen_text(_load("imported_cocoa_bar.txt"))
    assert imported.overall == "missing"
    assert imported.finding("country_of_origin").verdict == "missing"
    assert imported.finding("importer_address").verdict == "pass"
    assert imported.finding("allergens").verdict == "pass"

    soup = screen_text(_load("nonveg_chicken_soup.txt"))
    assert soup.overall == "missing"
    assert soup.finding("veg_declaration").verdict == "missing"
    assert soup.finding("allergens").verdict == "pass"

    cola = screen_text(_load("aspartame_cola.txt"))
    assert cola.overall == "missing"
    assert cola.finding("decl_aspartame").verdict == "missing"
    assert cola.finding("decl_caffeine").verdict == "pass"

    besan = screen_text(_load("best_before_only.txt"))
    assert besan.overall == "missing"
    assert besan.finding("date_expiry").verdict == "missing"
    assert besan.finding("date_manufacture").verdict == "pass"

    bad = screen_text(_load("bad_licence.txt"))
    assert bad.overall == "missing"
    assert bad.finding("licence_number").verdict == "missing"
    assert "13 digits" in bad.finding("licence_number").detail


def test_salt_skips_nutrition_but_not_the_veg_mark():
    result = screen_text(_load("iodised_salt.txt"))
    assert result.finding("nutrition_basis").verdict == "not_applicable"
    assert result.finding("nutrient_energy").verdict == "not_applicable"
    assert result.finding("veg_declaration").verdict == "pass"
    assert "5(3)(c)(v)" in result.finding("nutrition_basis").detail


def test_hindi_and_telugu_are_read():
    hindi = screen_text(_load("hindi_biscuits.txt"))
    assert hindi.extracted.has_devanagari is True
    assert hindi.finding("language_script").verdict == "pass"
    assert hindi.extracted.product_name.startswith("मसाला")
    assert hindi.finding("licence_number").verdict == "pass"

    telugu = screen_text(_load("telugu_avakaya.txt"))
    assert telugu.extracted.has_telugu is True
    assert telugu.finding("language_script").verdict == "pass"
    assert "ఆవకాయ" in (telugu.extracted.product_name or "")


def test_targeted_edges():
    conflict = screen_text(
        "Name of food: Veg cutlet\n"
        "VEGETARIAN — green filled circle inside a green square\n"
        "Ingredients: potato, chicken, spice.\n"
    )
    assert conflict.finding("veg_declaration").verdict == "needs_review"

    prawn = screen_text("Name of food: Prawn crackers\nIngredients: rice, prawns, salt.\nAllergen: Contains prawn.\n")
    assert prawn.finding("allergens").verdict == "needs_review"
    prawn_ok = screen_text("Name of food: Prawn crackers\nIngredients: rice, prawns, salt.\nAllergen: Contains crustacean.\n")
    assert prawn_ok.finding("allergens").verdict == "pass"

    claim = screen_text(
        "Name of food: Sweet bar\n"
        "No added sugar.\n"
        "Nutritional information per 100 g\n"
        "Added sugars 12 g\n"
    )
    assert claim.finding("claim_conflict").verdict == "needs_review"

    low_fat = screen_text(
        "Name of food: Clear broth\n"
        "Nutritional information per 100 ml\n"
        "Energy 5 kcal\nProtein 1 g\nCarbohydrate 0 g\nTotal sugars 0 g\nAdded sugars 0 g\n"
        "Total fat 0.2 g\nSodium 10 mg\nServing size: 100 ml\nNumber of servings: 1\n% RDA 0\n"
    )
    assert low_fat.finding("nutrient_saturated_fat").verdict == "not_applicable"
    assert low_fat.finding("nutrient_trans_fat").verdict == "not_applicable"

    short = screen_text(
        "Name of food: Fresh salad\nDate of manufacture: Nov 2026\nUse by: 15/12/2026\n"
    )
    assert short.finding("date_format_short_life").verdict == "needs_review"

    small = screen_text("Name of food: Mint\n", CheckOptions(package_area="up_to_100"))
    assert small.finding("ingredients_list").verdict == "not_applicable"
    assert small.finding("licence_number").verdict == "not_applicable"
    assert small.finding("name_of_food").verdict == "pass"

    retail = screen_text(
        "Name of food: Bulk spice\nNOT FOR RETAIL SALE\n",
        CheckOptions(non_retail=True),
    )
    assert retail.finding("non_retail_statement").verdict == "pass"

    oil = screen_text("Name of food: Sunflower oil\nSuper-Refined sunflower oil.\n")
    assert oil.finding("decl_oil_superlatives").verdict == "missing"

    msg = screen_text("Name of food: Noodles\nIngredients: wheat, monosodium glutamate, salt.\n")
    assert msg.finding("decl_msg").verdict == "missing"


def test_language_model_cannot_silently_create_a_pass():
    text = "Name of food: Tea\n"
    merged, used = supplement(text, {"product_name": "Not tea", "licence_numbers": ["10022015000421"]})
    assert "product name" not in used
    assert "licence number" in used
    result = screen_text(merged, llm_fields=used)
    assert result.finding("licence_number").verdict == "pass"
    assert result.overall != "pass"
    assert any("language model" in note.lower() for note in result.warnings)


def test_reports_render():
    result = screen_text(_load("compliant_masala_oats.txt"))
    markdown = render_markdown(result)
    html = render_html(result)
    pdf = render_pdf(result)
    assert "Masala oats" in markdown
    assert "Not a legal" in html or "not legal" in html.lower()
    assert pdf.startswith(b"%PDF")

    hindi = screen_text(_load("hindi_biscuits.txt"))
    assert "मसाला" in render_html(hindi)
    assert render_pdf(hindi).startswith(b"%PDF")
