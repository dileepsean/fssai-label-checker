"""Write the synthetic label texts and the matching label images.

Every sample is fiction. Licence numbers are shaped like FSSAI numbers and are not live licences.
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TEXT_DIR = ROOT / "samples" / "texts"
IMAGE_DIR = ROOT / "samples" / "images"
FONT_DIR = Path("/usr/share/fonts/truetype/noto")
if not (FONT_DIR / "NotoSans-Regular.ttf").exists():
    FONT_DIR = ROOT / "assets" / "fonts"

FONTS = {
    "en": FONT_DIR / "NotoSans-Regular.ttf",
    "hi": FONT_DIR / "NotoSansDevanagari-Regular.ttf",
    "te": FONT_DIR / "NotoSansTelugu-Regular.ttf",
    "en-bold": FONT_DIR / "NotoSans-Bold.ttf",
}

SAMPLES: list[dict] = [
    {
        "id": "compliant_masala_oats",
        "title": "Masala oats — complete label",
        "blurb": "Synthetic English label with the core declarations filled in.",
        "image": True,
        "text": """
SYNTHETIC SAMPLE — NOT A REAL PRODUCT
AnnAI Demo Foods

Name of food: Masala oats

VEGETARIAN — green filled circle inside a green square

Ingredients: Rolled oats (62%), jaggery, roasted peanuts, milk solids, vegetable oil (palmolein), iodised salt, emulsifier (INS 471).

Allergen: Contains oats, nut, milk.

Nutritional information per 100 g
Energy 380 kcal
Protein 12.0 g
Carbohydrate 60.0 g
Total sugars 8.0 g
Added sugars 4.0 g
Total fat 8.0 g
Saturated fat 2.0 g
Trans fat 0.1 g
Sodium 180 mg
Serving size: 30 g
Number of servings: 10
Per serve % RDA: Energy 6%

Manufactured by: AnnAI Demo Foods Pvt. Ltd., Plot 12, Food Park, Nacharam, Hyderabad, Telangana 500076, India

Net Qty: 300 g
MRP Rs. 95.00 inclusive of all taxes
Batch No.: AO24C11
Date of manufacture: 01/11/2026
Use by: 01/05/2027

Customer care: AnnAI Demo Foods, Plot 12, Food Park, Hyderabad 500076. Tel 1800-202-4545 Email care@annaidemo.example
FSSAI Lic. No. 10022015000421
""".strip()
        + "\n",
    },
    {
        "id": "incomplete_namkeen",
        "title": "Namkeen — several declarations missing",
        "blurb": "No veg mark, no allergen line, no licence, no use-by, no added sugar or sodium, no care e-mail.",
        "image": True,
        "text": """
SYNTHETIC SAMPLE — NOT A REAL PRODUCT
AnnAI Demo Foods

Name of food: Classic namkeen

Ingredients: wheat flour, roasted peanuts, milk solids, vegetable oil (palmolein), salt, spices, emulsifier (INS 322).

Nutritional information per 100 g
Energy 520 kcal
Protein 8 g
Carbohydrate 50 g
Total sugars 6 g
Total fat 32 g
Saturated fat 12 g
Trans fat 0.2 g
Serving size: 30 g
Number of servings: 5
Per serve % RDA: Energy 8%

Manufactured by: AnnAI Demo Foods, Plot 2, Snack Lane, Indore, Madhya Pradesh 452001, India

Net Qty: 150 g
MRP Rs. 40.00 inclusive of all taxes
Batch No.: NK02
Date of manufacture: 11/11/2026
Best before: 11/05/2027

Customer care: Tel 1800-202-4545
""".strip()
        + "\n",
    },
    {
        "id": "hindi_biscuits",
        "title": "Masala biscuit — Hindi and English",
        "blurb": "Devanagari headings with the English nutrient and allergen words the regulations also accept.",
        "image": True,
        "text": """
SYNTHETIC SAMPLE — NOT A REAL PRODUCT
AnnAI Demo Foods

Name of food: मसाला बिस्कुट

शाकाहारी — green filled circle inside a green square

सामग्री: गेहूं का आटा, चीनी, वनस्पति तेल (पामोलीन), दूध ठोस, नमक, इमल्सीफायर (INS 322).

एलर्जन: Contains wheat, milk.

पोषण संबंधी जानकारी per 100 g
ऊर्जा 450 kcal
प्रोटीन 7 g
कार्बोहाइड्रेट 70 g
कुल शर्करा 18 g
अतिरिक्त शर्करा 16 g
कुल वसा 14 g
संतृप्त वसा 6 g
ट्रांस वसा 0.1 g
सोडियम 220 mg
Serving size: 20 g
Number of servings: 8
Per serve % RDA: Energy 5%

द्वारा निर्मित: AnnAI Demo Foods, Plot 4, Biscuit Lane, Pune, Maharashtra 411001, India

निवल मात्रा: 160 grams
MRP Rs. 40.00 inclusive of all taxes
बैच संख्या: MB11
निर्माण तिथि: 02/10/2026
समाप्ति तिथि: 02/04/2027
ग्राहक सेवा: AnnAI Demo Foods, Plot 4, Pune 411001. Tel 1800-202-4545 Email care@annaidemo.example
FSSAI Lic. No. 11521001000991
""".strip()
        + "\n",
    },
    {
        "id": "telugu_avakaya",
        "title": "Avakaya pickle — Telugu and English",
        "blurb": "Telugu headings on a vegetarian pickle label. Mustard is not in the regulation 5(14) allergen list.",
        "image": True,
        "text": """
SYNTHETIC SAMPLE — NOT A REAL PRODUCT
AnnAI Demo Foods

Name of food: ఆవకాయ పచ్చడి (avakaya pickle)

శాకాహారం — green filled circle inside a green square

పదార్థాలు: mango, mustard seed, chilli, iodised salt, fenugreek, vegetable oil (palmolein).

పోషకాహార సమాచారం per 100 g
Energy 170 kcal
Protein 2 g
Carbohydrate 8 g
Total sugars 6 g
Added sugars 0 g
Total fat 14 g
Saturated fat 4 g
Trans fat 0.1 g
Sodium 900 mg
Serving size: 10 g
Number of servings: 20
Per serve % RDA: Energy 1%

తయారీదారు: AnnAI Demo Foods, Plot 9, Pickle Road, Vijayawada, Andhra Pradesh 520001, India

నికర పరిమాణం: 200 grams
MRP Rs. 85.00 inclusive of all taxes
బ్యాచ్ సంఖ్య: AV09
తయారీ తేదీ: 15/09/2026
వాడుకోవలసిన చివరి తేదీ: 15/03/2027
కస్టమర్ కేర్: AnnAI Demo Foods, Plot 9, Vijayawada 520001. Tel 1800-202-4545 Email care@annaidemo.example
FSSAI Lic. No. 10024001000333
""".strip()
        + "\n",
    },
    {
        "id": "imported_cocoa_bar",
        "title": "Imported cocoa bar — country of origin missing",
        "blurb": "An Indian importer is named. The country where the chocolate was made is not.",
        "image": True,
        "text": """
SYNTHETIC SAMPLE — NOT A REAL PRODUCT
AnnAI Demo Imports

Name of food: Dark cocoa bar

VEGETARIAN — green filled circle inside a green square

Ingredients: sugar, cocoa mass, cocoa butter, milk solids, emulsifier (soy lecithin INS 322).

Allergen: Contains milk, soy.

Nutritional information per 100 g
Energy 540 kcal
Protein 7 g
Carbohydrate 50 g
Total sugars 42 g
Added sugars 40 g
Total fat 34 g
Saturated fat 20 g
Trans fat 0.1 g
Sodium 40 mg
Serving size: 20 g
Number of servings: 5
Per serve % RDA: Energy 5%

Imported by: AnnAI Demo Imports, 22 Harbour Road, Chennai, Tamil Nadu 600001, India
Manufactured by: Demo Chocolates, 8 Cocoa Street, Antwerp

Net Qty: 100 g
MRP Rs. 180.00 inclusive of all taxes
Batch No.: DC77
Date of manufacture: 01/08/2026
Use by: 01/08/2027

Customer care: AnnAI Demo Imports, 22 Harbour Road, Chennai 600001. Tel 1800-202-4545 Email care@annaidemo.example
FSSAI Lic. No. 12423008000111
""".strip()
        + "\n",
    },
    {
        "id": "nonveg_chicken_soup",
        "title": "Chicken soup — veg mark missing",
        "blurb": "Chicken and egg are in the ingredients. The brown-triangle declaration is not.",
        "image": True,
        "text": """
SYNTHETIC SAMPLE — NOT A REAL PRODUCT
AnnAI Demo Foods

Name of food: Chicken and egg soup

Ingredients: water, chicken meat, egg, wheat flour, salt, spice, vegetable oil (palmolein).

Allergen: Contains egg, wheat.

Nutritional information per 100 g
Energy 60 kcal
Protein 4 g
Carbohydrate 5 g
Total sugars 1 g
Added sugars 0.5 g
Total fat 2 g
Saturated fat 0.6 g
Trans fat 0.1 g
Sodium 320 mg
Serving size: 150 g
Number of servings: 2
Per serve % RDA: Energy 4%

Manufactured by: AnnAI Demo Foods, Plot 3, Soup Lane, Delhi 110001, India

Net Qty: 300 g
MRP Rs. 75.00 inclusive of all taxes
Batch No.: CS18
Date of manufacture: 20/11/2026
Use by: 20/05/2027

Customer care: AnnAI Demo Foods, Plot 3, Soup Lane, Delhi 110001. Tel 1800-202-4545 Email care@annaidemo.example
FSSAI Lic. No. 13322002000444
""".strip()
        + "\n",
    },
    {
        "id": "bad_licence",
        "title": "Oats — licence number the wrong length",
        "blurb": "Everything else is filled in. The licence number has 13 digits.",
        "image": False,
        "text": """
SYNTHETIC SAMPLE — NOT A REAL PRODUCT
AnnAI Demo Foods

Name of food: Plain oats

VEGETARIAN — green filled circle inside a green square

Ingredients: Rolled oats.

Nutritional information per 100 g
Energy 370 kcal
Protein 13 g
Carbohydrate 60 g
Total sugars 1 g
Added sugars 0 g
Total fat 7 g
Saturated fat 1 g
Trans fat 0 g
Sodium 5 mg
Serving size: 40 g
Number of servings: 8
Per serve % RDA: Energy 7%

Manufactured by: AnnAI Demo Foods, Plot 12, Food Park, Hyderabad 500076, India

Net Qty: 400 g
MRP Rs. 80.00 inclusive of all taxes
Batch No.: PO01
Date of manufacture: 01/06/2026
Use by: 01/12/2026

Customer care: AnnAI Demo Foods, Plot 12, Hyderabad 500076. Tel 1800-202-4545 Email care@annaidemo.example
FSSAI Lic. No. 1002201500042
""".strip()
        + "\n",
    },
    {
        "id": "iodised_salt",
        "title": "Iodised salt — nutrition labelling exempt",
        "blurb": "Salt and salt substitutes do not need the nutrition panel. The veg mark is still required.",
        "image": False,
        "text": """
SYNTHETIC SAMPLE — NOT A REAL PRODUCT
AnnAI Demo Foods

Name of food: Iodised salt

VEGETARIAN — green filled circle inside a green square

Ingredients: Iodised salt.

Manufactured by: AnnAI Demo Foods, Plot 8, Salt Road, Ahmedabad, Gujarat 380015, India

Net Qty: 1 kg
MRP Rs. 28.00 inclusive of all taxes
Batch No.: SL04
Date of manufacture: 01/01/2026
Use by: 01/01/2028

Customer care: AnnAI Demo Foods, Plot 8, Ahmedabad 380015. Tel 1800-202-4545 Email care@annaidemo.example
FSSAI Lic. No. 10718004000666
""".strip()
        + "\n",
    },
    {
        "id": "aspartame_cola",
        "title": "Diet cola — aspartame warning missing",
        "blurb": "Caffeine is declared. The phenylketonurics warning for aspartame is not.",
        "image": False,
        "text": """
SYNTHETIC SAMPLE — NOT A REAL PRODUCT
AnnAI Demo Beverages

Name of food: Diet cola

VEGETARIAN — green filled circle inside a green square

Ingredients: carbonated water, caramel colour (INS 150d), phosphoric acid (INS 338), sweetener (aspartame), caffeine, acidity regulator (INS 331).

Contains caffeine.

Nutritional information per 100 ml
Energy 1 kcal
Protein 0 g
Carbohydrate 0 g
Total sugars 0 g
Added sugars 0 g
Total fat 0 g
Saturated fat 0 g
Trans fat 0 g
Sodium 12 mg
Serving size: 250 ml
Number of servings: 1
Per serve % RDA: Energy 0%

Manufactured by: AnnAI Demo Beverages, Plot 6, Cola Road, Bengaluru, Karnataka 560001, India

Net Qty: 250 ml
MRP Rs. 35.00 inclusive of all taxes
Batch No.: DC25
Date of manufacture: 05/11/2026
Use by: 05/05/2027

Customer care: AnnAI Demo Beverages, Plot 6, Bengaluru 560001. Tel 1800-202-4545 Email care@annaidemo.example
FSSAI Lic. No. 11225003000555
""".strip()
        + "\n",
    },
    {
        "id": "best_before_only",
        "title": "Besan — best before used instead of use by",
        "blurb": "Best before is optional extra information. It does not replace expiry or use by.",
        "image": False,
        "text": """
SYNTHETIC SAMPLE — NOT A REAL PRODUCT
AnnAI Demo Foods

Name of food: Besan flour

VEGETARIAN — green filled circle inside a green square

Ingredients: Gram flour.

Nutritional information per 100 g
Energy 380 kcal
Protein 22 g
Carbohydrate 58 g
Total sugars 6 g
Added sugars 0 g
Total fat 6 g
Saturated fat 1 g
Trans fat 0 g
Sodium 20 mg
Serving size: 20 g
Number of servings: 25
Per serve % RDA: Energy 4%

Manufactured by: AnnAI Demo Foods, Plot 5, Mill Road, Jaipur, Rajasthan 302001, India

Net Qty: 500 g
MRP Rs. 70.00 inclusive of all taxes
Batch No.: BF19
Date of manufacture: 01/03/2026
Best before: 01/09/2026

Customer care: AnnAI Demo Foods, Plot 5, Jaipur 302001. Tel 1800-202-4545 Email care@annaidemo.example
FSSAI Lic. No. 12219005000777
""".strip()
        + "\n",
    },
]


def main() -> None:
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    catalog = []
    for sample in SAMPLES:
        path = TEXT_DIR / f"{sample['id']}.txt"
        path.write_text(sample["text"], encoding="utf-8")
        image_name = None
        if sample["image"]:
            image_name = f"{sample['id']}.png"
            render_label(sample["text"], IMAGE_DIR / image_name, sample["title"])
        catalog.append(
            {
                "id": sample["id"],
                "title": sample["title"],
                "blurb": sample["blurb"],
                "text": f"texts/{sample['id']}.txt",
                "image": f"images/{image_name}" if image_name else None,
            }
        )
    (ROOT / "samples" / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(catalog)} samples")


def render_label(text: str, path: Path, title: str) -> None:
    width = 1100
    margin = 48
    body_size = 28
    line_gap = 40
    fonts = {key: ImageFont.truetype(str(file), body_size) for key, file in FONTS.items() if key != "en-bold"}
    fonts["en-bold"] = ImageFont.truetype(str(FONTS["en-bold"]), 30)
    banner_font = ImageFont.truetype(str(FONTS["en-bold"]), 26)
    wrapped = []
    for raw_line in text.splitlines():
        wrapped.extend(_wrap(raw_line, fonts, width - margin * 2) or [""])
    height = 150 + line_gap * (len(wrapped) + 2)
    image = Image.new("RGB", (width, height), "#fffaf3")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, width, 78), fill="#0e3b2e")
    draw.text((margin, 22), "SYNTHETIC SAMPLE  ·  NOT A REAL PRODUCT", font=banner_font, fill="#f4f0e6")
    draw.rectangle((24, 98, width - 24, height - 24), outline="#c65d12", width=3)
    y = 118
    for line in wrapped:
        if line.strip().upper().startswith("SYNTHETIC"):
            continue
        if "green filled circle" in line.lower():
            draw.rounded_rectangle((margin, y, margin + 34, y + 34), radius=3, outline="#1F7A4D", width=3)
            draw.ellipse((margin + 8, y + 8, margin + 26, y + 26), fill="#1F7A4D")
            _draw_mixed(draw, (margin + 46, y), line, fonts, "#1F1A14")
        elif line.lower().startswith("name of food"):
            _draw_mixed(draw, (margin, y), line, fonts, "#0e3b2e", bold=True)
        else:
            _draw_mixed(draw, (margin, y), line, fonts, "#1F1A14")
        y += line_gap
    image.save(path, "PNG")


def _wrap(line: str, fonts: dict, max_width: int) -> list[str]:
    if not line.strip():
        return [""]
    words = line.split(" ")
    rows: list[str] = []
    current = ""
    for word in words:
        trial = word if not current else current + " " + word
        if _length(trial, fonts) <= max_width:
            current = trial
        else:
            if current:
                rows.append(current)
            current = word
    if current:
        rows.append(current)
    return rows


def _draw_mixed(draw, origin, text: str, fonts: dict, fill: str, bold: bool = False) -> None:
    x, y = origin
    for kind, chunk in _runs(text):
        font = fonts["en-bold"] if bold and kind == "en" else fonts[kind]
        draw.text((x, y), chunk, font=font, fill=fill)
        x += font.getlength(chunk)


def _length(text: str, fonts: dict) -> float:
    total = 0.0
    for kind, chunk in _runs(text):
        total += fonts[kind].getlength(chunk)
    return total


def _runs(text: str):
    def kind(char: str) -> str:
        code = ord(char)
        if 0x0900 <= code <= 0x097F:
            return "hi"
        if 0x0C00 <= code <= 0x0C7F:
            return "te"
        return "en"

    if not text:
        return []
    runs = [[kind(text[0]), text[0]]]
    for char in text[1:]:
        this = kind(char)
        if this == runs[-1][0]:
            runs[-1][1] += char
        else:
            runs.append([this, char])
    return runs


if __name__ == "__main__":
    main()
