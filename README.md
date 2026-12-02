# FSSAI label compliance checker

A screening tool for packaged-food labels against the **Food Safety and Standards (Labelling and Display) Regulations, 2020**. Paste the label or upload a photo. The app reads English, Hindi and Telugu, then returns a pass / missing / needs-review report with the regulation citation for each item and a file you can download.

It runs with no API key. An optional language-model key can fill gaps the on-device reader missed. A pass that depends on those gaps is held at **needs review**.

This is the flagship label tool of the **AnnAI** platform.

**Author:** Dr. Y. Dileepsean, PhD, Processing and Food Engineering.

![A complete synthetic label screening as Pass](docs/screenshots/checker-pass.png)

A Hindi pack photo, read by Tesseract, screens the same way. The Devanagari name is in the evidence.

![Hindi biscuit photograph screened as a pass](docs/screenshots/checker-ocr.png)

## What you get

- A photo or pasted text goes in. A structured report comes out.
- Each item is **Pass**, **Missing**, **Needs review**, **Verify**, or **Does not apply**.
- Every scored item names the regulation it comes from. Clause numbers that were not read are not invented. Unsettled items are marked **Verify** and do not turn a pass into a failure.
- Download the report as HTML (keeps Hindi and Telugu), Markdown, PDF or JSON.
- Ten synthetic labels, six of them drawn as pack images and marked **not a real product**. Licence numbers in the samples are examples. They are not live licences.

| Result | Meaning |
| --- | --- |
| Pass | The required words were read. |
| Missing | A scored declaration was not read. |
| Needs review | The words conflict, or the number is not in the published format. |
| Verify | The duty is real, and a text check cannot settle it. Font size, symbol geometry, and front-of-pack nutrition warnings live here. |
| Does not apply | The regulation does not ask for that item on this food. Salt, for example, does not need the nutrition panel. |

A pass is not a compliance score and not an FSSAI determination.

## What is checked

The rule file is [`fssai_checker/data/rules.yaml`](fssai_checker/data/rules.yaml). The engine does not keep a second list of clause numbers.

Scored when the text can support it:

- English or Hindi in Devanagari (regulation 4(5)). Another language may be added.
- Name of the food (regulation 5(1)). Placement on the front is scored only if you mark the text as the front.
- Ingredient list, except a single-ingredient food (regulation 5(2)). Descending order by weight is **verify**: the label does not show the weights.
- Additive class with a specific name or INS number (regulation 5(5)).
- Allergens in regulation 5(14): gluten cereals by the cereal’s name, crustacean, milk, egg, fish, nut, soy, and sulphite. “May contain” does not replace “Contains” for an ingredient that is used. Oils derived from those foods are not flagged.
- Nutrition per 100 g or 100 ml, or per single consumption pack: energy, protein, carbohydrate, total sugars, added sugars, total fat, saturated fat, trans fat, sodium, serving size, number of servings, and per-serve RDA (regulation 5(3)). Saturated fat and trans fat are not required when total fat is declared at or below 0.5 g per 100 g, following the proviso.
- Veg or non-veg symbol. A word alone is needs-review. The regulation requires the green circle or the brown triangle (regulation 5(4)). Milk, milk products, honey and beeswax are vegetarian. The short exempt list (waters, alcoholic beverages, liquid milk, milk powders, honey) is applied from the product name.
- Manufacturer or marketer name and address (regulation 5(6)(a)).
- FSSAI word and a 14-digit licence or registration number (regulation 5(7)). The format follows the FSSAI letter of 19 July 2011 and the FoSCoS FAQ: 14 digits, first digit 1 for a licence and 2 for a registration. A matching shape is not an active licence. Check [FoSCoS](https://foscos.fssai.gov.in).
- Net quantity and maximum retail price inclusive of all taxes, and the consumer-care name, address, telephone and e-mail (regulation 5(8) read with the Legal Metrology (Packaged Commodities) Rules, 2011, rules 6(1)(c), 6(1)(e) and 6(2)).
- Lot or batch (regulation 5(9)).
- Date of manufacture or packing, and expiry or use by (regulation 5(10)(a)). Best before is optional and does not replace use by. The two dates are expected together (regulation 5(10)(e)). A month-and-year manufacture date is flagged only when both dates parse and the gap is within three months (regulation 5(10)(b)).
- Importer in India (regulation 5(6)(b)) and country of origin (regulation 5(12)(a)) when the food is imported.
- Conditional Schedule II lines the text can trigger: added caffeine, aspartame and phenylketonurics, monosodium glutamate, plant sterol, milk powder and infants under six months, multi-source edible oil, prohibited “super-refined” wording, coffee-chicory percentages, fortified-with wording, and pan masala or supari warnings.
- A claim that contradicts the panel, such as “no added sugar” beside added sugars above zero (regulation 4(3)).

Not scored as a failure:

- Letter height on the principal display panel (regulation 6(3)). A photo is not scaled to the pack.
- Symbol size and the place next to the name (regulation 5(4)(c) and 5(4)(d)).
- Front-of-pack nutrition warnings. They are **not a notified clause** of the 2020 regulations in compendium Version VIII (09.09.2025). On 26 November 2026 the Supreme Court of India directed FSSAI to finalise a draft red-hexagon scheme. Until a gazette amendment is notified, a missing symbol is **verify**.
- The milk logo inserted by the Second Amendment Regulations, 2026. It was notified on 6 November 2026 and comes into force on **1 July 2028**.
- The First Amendment Regulations, 2026 (notified 24 March 2026, in force **1 July 2027**), covering a wider nutrition exemption and a rewritten non-retail list.
- The Food Safety and Standards (Import) Regulations, 2017, which regulation 5(11) also applies to imported food.
- Other sweeteners (acesulfame potassium, sucralose, saccharin, steviol glycoside, neotame). Schedule II requires a boxed warning. The compendium table does not yield a clean sentence for each, so the checker asks you to confirm the wording instead of inventing it.

Small packs: up to 100 cm², regulation 8(1) can omit the ingredient list, lot, nutrition panel, additives, licence and logo, and the importer’s address on that pack. They still belong on the multi-unit pack. Under 30 cm², regulation 8(1)(a) can also omit the dates on that pack. Turn these on in the sidebar. They are not guessed from a photograph.

## Architecture

![Flow from a photo or pasted text through OCR, the field reader, the rules file, and a downloadable report](docs/architecture.svg)

```mermaid
flowchart LR
  A[Photo or pasted text] --> B[Tesseract eng + hin + tel]
  B --> C[Field reader]
  D[Optional language model] -.-> C
  C --> E[Rules engine]
  F[rules.yaml with citations] --> E
  E --> G[Pass, Missing, Needs review, Verify]
  G --> H[HTML, Markdown, PDF, JSON]
```

OCR is [Tesseract](https://github.com/tesseract-ocr/tesseract) through `pytesseract`, with English, Hindi and Telugu when those language packs are installed. EasyOCR is not used: the PyTorch install is a poor fit for the free Streamlit and Hugging Face tiers. If Tesseract is missing, paste the text. The rest of the checker still runs.

The optional model is any OpenAI-compatible chat endpoint (`FSSAI_LLM_API_KEY`, `FSSAI_LLM_BASE_URL`, `FSSAI_LLM_MODEL`). It may fill an empty field. It may not replace a field the reader already found. If it fills anything, a pass is held at needs review.

## Run it locally

Python 3.10 or newer. 3.12 is what the tests use.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# Debian/Ubuntu. The package names are also in packages.txt for Streamlit Cloud.
sudo apt-get install tesseract-ocr tesseract-ocr-eng tesseract-ocr-hin tesseract-ocr-tel
streamlit run app.py
```

Open the app, load **Masala oats — complete label**, and read the result. Then load **Namkeen — several declarations missing**.

From a terminal, without the browser:

```bash
python -m fssai_checker samples/texts/compliant_masala_oats.txt
python -m fssai_checker samples/texts/incomplete_namkeen.txt --json
```

The command exits 0 on a pass and 1 otherwise.

Rebuild the synthetic images after editing a sample:

```bash
python scripts/build_samples.py
```

### Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The photo tests need Tesseract with English, Hindi and Telugu. They skip if Tesseract is not installed. On a machine with those packs, the oats, biscuit and pickle photographs screen as a pass.

## Deploy

### Streamlit Community Cloud

1. Push this repository to GitHub.
2. In [Streamlit Community Cloud](https://streamlit.io/cloud), create an app from the repo.
3. Main file: `app.py`. Python: 3.12 (`runtime.txt`).
4. Dependencies: `requirements.txt`. Apt packages: `packages.txt` (Tesseract plus Hindi and Telugu).
5. Leave secrets empty. To enable the optional model, add `FSSAI_LLM_API_KEY` in the app secrets. See `.streamlit/secrets.toml.example`. The key is not required.
6. Deploy. The free tier is enough. No GPU.

### Hugging Face Spaces

1. Create a Space with the **Docker** SDK.
2. Point it at this repository, or upload it. `Dockerfile` listens on port **7860**.
3. The image installs Tesseract with English, Hindi and Telugu.
4. Optional: set the secret `FSSAI_LLM_API_KEY` in the Space settings. The app reads a Streamlit secrets file when one exists; on a Space you can also type a key into the sidebar for that session only. It is not written to disk by the app.
5. Build the Space. The first build pulls the language packs.

## Samples

Every sample is fiction. The banner on each image says so.

| Sample | What it shows |
| --- | --- |
| Masala oats | A complete English label. |
| Hindi biscuits | Devanagari headings plus the English allergen and nutrient words. |
| Telugu avakaya | Telugu headings on a vegetarian pickle. |
| Classic namkeen | Missing veg mark, allergens, licence, use-by, added sugars, sodium, and the care e-mail. |
| Dark cocoa bar | Imported, with an Indian importer and no country of origin. |
| Chicken and egg soup | Animal ingredients and no brown-triangle declaration. |
| Plain oats | A 13-digit licence number. |
| Iodised salt | Nutrition panel not required. The veg mark still is. |
| Diet cola | Caffeine declared. Aspartame phenylketonurics warning missing. |
| Besan flour | Best before used in place of use by. |

![Synthetic masala oats label](samples/images/compliant_masala_oats.png)

![Synthetic Hindi biscuit label](samples/images/hindi_biscuits.png)

![Synthetic Telugu pickle label](samples/images/telugu_avakaya.png)

![Namkeen screen, with missing declarations](docs/screenshots/checker-missing.png)

On a narrow screen the sidebar tucks away and the same report stacks.

![Namkeen report on a phone-width screen](docs/screenshots/checker-mobile.png)

The empty screen, before a label is loaded:

![Checker before a label is loaded](docs/screenshots/checker-home.png)

## Regulation sources

Read these, not a blog summary, when a result matters.

- Food Safety and Standards (Labelling and Display) Regulations, 2020. Principal notification F. No. 1-94/FSSAI/SP(Labelling)/2014(Pt-2), dated 17 November 2020.
- FSSAI compendium, Labelling and Display, **Version VIII (09.09.2025)**: [PDF](https://www.fssai.gov.in/upload/uploadfiles/files/Comp_Labelling%20Display_Version%20VIII_09_09_2025.pdf). This is the text the rule file was written against.
- Later amendments, listed by FSSAI: [Labelling and Display amendments](https://www.fssai.gov.in/food-law/regulations/amendments/labelling-display).
  - First Amendment Regulations, 2026, notified 24 March 2026, in force 1 July 2027.
  - Second Amendment Regulations, 2026 (milk logo), notified 6 November 2026, in force 1 July 2028.
- Legal Metrology (Packaged Commodities) Rules, 2011, as compiled by the Department of Consumer Affairs with amendments as on 24 December 2024. Regulation 5(8) points here for net quantity, retail sale price and consumer care. Rule 6(2) is the text substituted by GSR 385(E) dated 14 May 2015, which dropped the words “if available” from the e-mail requirement.
- FSSAI letter No. 23-Dir(Enf)/FSSAI/2011, dated 19 July 2011, on the 14-digit numbering system: [PDF](https://fssai.gov.in/upload/advisories/2018/02/5a968698b3ceb13.pdf).
- FoSCoS FAQ (licence is 14 digits and starts with 1; registration is 14 digits and starts with 2): [FAQ](https://foscos.fssai.gov.in/faqs-license-registration?faqType=LR).

The checker does not call FoSCoS. A well-formed number can still be expired, surrendered, or invented.

## Disclaimer

This software is a screening aid for people who draft or review labels. It is **not legal advice**. It is **not** a decision of the Food Safety and Standards Authority of India, and it does not certify a label. OCR misses graphics, and the reader cannot see colour, contrast, print height, or whether a licence is active. Confirm every finding against the current Gazette text and, where it matters, with a person qualified to advise you. Amendments after compendium Version VIII are recorded in the rule file with their in-force dates and are not applied early.

## Roadmap

- FoSCoS status for a number the user asks to look up, with the result shown as a live register check rather than a format check.
- Measure the veg mark from the photograph: colour, fill, and the minimum size in regulation 5(4)(c).
- Apply the 2027 non-retail amendment and the 2028 milk logo when those dates arrive, as failures rather than notes.
- Score front-of-pack nutrition warnings only after a gazette notification exists, using the clause number in that notification.
- A review queue for a company with many SKUs, with the human decision stored next to the machine reading.

## Licence

MIT. See [LICENSE](LICENSE).

The bundled Noto fonts are under the SIL Open Font License, in [`assets/fonts/OFL.txt`](assets/fonts/OFL.txt). They are used so Hindi and Telugu survive in the PDF.
