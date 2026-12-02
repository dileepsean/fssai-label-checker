"""AnnAI FSSAI label checker. Run with: streamlit run app.py"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import streamlit as st

from fssai_checker.llm import call_model, supplement
from fssai_checker.ocr import OcrUnavailable, ocr_image
from fssai_checker.options import CheckOptions
from fssai_checker.report import render_html, render_markdown, render_pdf
from fssai_checker.ruleset import ROOT, load_ruleset
from fssai_checker.screen import VERDICT_LABEL, screen_text

RULESET = load_ruleset()
CATALOG_PATH = ROOT / "samples" / "catalog.json"


def _catalog() -> list[dict]:
    if not CATALOG_PATH.exists():
        return []
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def _query(name: str) -> str | None:
    value = st.query_params.get(name)
    if isinstance(value, list):
        return value[0] if value else None
    return value or None


def _sample_text(item: dict) -> str:
    return (ROOT / "samples" / item["text"]).read_text(encoding="utf-8")


st.set_page_config(
    page_title="FSSAI label checker · AnnAI",
    page_icon="▣",
    layout="wide",
    initial_sidebar_state="auto",
)


def _init() -> None:
    if "label_text" not in st.session_state:
        st.session_state.label_text = ""
        st.session_state.ocr_note = ""
        requested = _query("sample")
        for item in _catalog():
            if item["id"] == requested:
                st.session_state.label_text = _sample_text(item)
                st.session_state.sample_id = requested
                break


_init()

st.markdown(
    """
    <style>
      .stApp { background: #f4f0e6; }
      .block-container { padding-top: 1.4rem; max-width: 1180px; }
      .annai-hero { background: #0e3b2e; color: #f4f0e6; border-radius: 18px; padding: 22px 26px 18px; margin-bottom: 14px; }
      .annai-kicker { letter-spacing: .16em; text-transform: uppercase; font-size: 12px; opacity: .75; margin: 0; }
      .annai-hero h1 { font-family: Georgia, "Noto Serif", serif; font-weight: 500; font-size: 34px; margin: 4px 0 6px; color: #f4f0e6; }
      .annai-hero p { margin: 0; color: #e7efe9; }
      .annai-note { background: #fff; border-left: 4px solid #c65d12; padding: 10px 14px; border-radius: 0 10px 10px 0; margin: 8px 0 16px; }
      .pill { display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 13px; font-weight: 700; color: white; }
      .card { background: white; border: 1px solid #e6e0d4; border-left: 4px solid var(--c); border-radius: 10px; padding: 10px 14px; margin: 8px 0; }
      .card h3 { margin: 0 0 2px; font-size: 17px; }
      .cite { color: #5c564c; font-size: 13px; margin: 0 0 6px; }
      div[data-testid="stSidebar"] { background: #e7efe9; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="annai-hero">
      <p class="annai-kicker">AnnAI · packaged food</p>
      <h1>FSSAI label compliance checker</h1>
      <p>Read a pack photo or pasted label and screen it against the Food Safety and Standards
      (Labelling and Display) Regulations, 2020. Built by Dr. Y. Dileepsean.</p>
    </div>
    <div class="annai-note">
      This is a screening aid. It is not legal advice, not an FSSAI determination, and not a substitute
      for the Gazette or for reading the pack. A pass means the text we could read contained the items
      that are scored. It does not measure print size, colour, or whether a licence is active.
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("How to read the pack")
    surface = st.selectbox(
        "Which face is this text?",
        ["unknown", "front", "full"],
        format_func=lambda value: {
            "unknown": "Not sure",
            "front": "This is the front of the pack",
            "full": "I typed the whole label",
        }[value],
    )
    package_area = st.selectbox(
        "Pack surface area",
        ["standard", "up_to_100", "under_30"],
        format_func=lambda value: {
            "standard": "Larger than 100 cm²",
            "up_to_100": "Up to 100 cm²",
            "under_30": "Under 30 cm²",
        }[value],
    )
    imported = st.selectbox(
        "Imported food?",
        ["auto", "yes", "no"],
        format_func=lambda value: {"auto": "Decide from the text", "yes": "Imported", "no": "Not imported"}[value],
    )
    nutrition_exempt = st.selectbox(
        "Nutrition panel",
        ["auto", "yes", "no"],
        format_func=lambda value: {
            "auto": "Apply the exemption list",
            "yes": "Treat nutrition as exempt",
            "no": "Require the panel",
        }[value],
    )
    non_retail = st.checkbox("Non-retail container", value=False)
    st.divider()
    st.header("Optional language model")
    st.caption("Leave this blank. The checker runs without a key. A key is used only for this session and is not saved.")
    llm_key = st.text_input("API key", type="password", placeholder="sk-…")
    llm_base = st.text_input("Base URL", value=st.session_state.get("llm_base", "https://api.openai.com/v1"))
    llm_model = st.text_input("Model", value=st.session_state.get("llm_model", "gpt-4o-mini"))
    st.caption("Rules " + RULESET.version + ". " + str(len(RULESET.rules)) + " checks.")

catalog = _catalog()
left, right = st.columns([1.15, 0.85], gap="large")

with left:
    st.subheader("Label")
    upload = st.file_uploader("Photograph of the label", type=["png", "jpg", "jpeg", "webp", "tif", "tiff", "bmp"])
    if upload is not None:
        digest = hashlib.sha256(upload.getvalue()).hexdigest()
        if st.session_state.get("ocr_digest") != digest:
            try:
                ocr = ocr_image(upload.getvalue())
            except OcrUnavailable as exc:
                st.error(str(exc))
            else:
                st.session_state.label_text = ocr.text
                note = f"OCR languages: {ocr.languages}."
                if ocr.mean_confidence is not None:
                    note += f" Mean confidence {ocr.mean_confidence}."
                if ocr.mean_confidence is not None and ocr.mean_confidence < 60:
                    note += " Confidence is low. Correct the text before you rely on the result."
                st.session_state.ocr_note = note
                st.session_state.ocr_digest = digest
                st.rerun()
    if st.session_state.get("ocr_note"):
        st.caption(st.session_state.ocr_note)
    st.text_area("Label text", height=320, key="label_text", placeholder="Paste the label, or upload a photo.")

with right:
    st.subheader("Synthetic samples")
    st.caption("Invented packs for demonstration. The licence numbers are not live.")
    if catalog:
        labels = {item["id"]: item["title"] for item in catalog}
        if "sample_id" not in st.session_state:
            st.session_state.sample_id = next(iter(labels))
        picked = st.selectbox("Sample", list(labels), format_func=lambda key: labels[key], key="sample_id")
        item = next(row for row in catalog if row["id"] == picked)
        st.write(item["blurb"])
        if item.get("image"):
            image_path = ROOT / "samples" / item["image"]
            if image_path.exists():
                with st.expander("Show the synthetic pack"):
                    st.image(str(image_path), use_container_width=True)
        if st.button("Load this sample", type="primary"):
            st.session_state.label_text = _sample_text(item)
            st.session_state.ocr_note = "Loaded a synthetic sample. It is not a product on sale."
            st.rerun()
    st.markdown("**What a result means**")
    st.markdown(
        "- **Pass** — the required words were read.\n"
        "- **Missing** — a scored declaration was not read.\n"
        "- **Needs review** — the words conflict, or the format is not settled.\n"
        "- **Verify** — the rule is real, and a text check cannot settle it. These do not change a pass.\n"
        "- **Does not apply** — the regulation does not ask for that item on this food."
    )

text = st.session_state.label_text.strip()
if not text:
    st.info("Paste a label or load a sample to run the check.")
    st.stop()

options = CheckOptions(
    surface=surface,
    package_area=package_area,
    imported=imported,
    nutrition_exempt=nutrition_exempt,
    non_retail=non_retail,
)
llm_fields: list[str] = []
warnings: list[str] = []
source = "pasted text" if not st.session_state.get("ocr_note") else "label text after OCR"
screen_body = text
api_key = llm_key.strip()
secrets_path = ROOT / ".streamlit" / "secrets.toml"
if not api_key and secrets_path.exists():
    try:
        api_key = str(st.secrets.get("FSSAI_LLM_API_KEY", "") or "").strip()
    except Exception:
        api_key = ""
if api_key:
    try:
        payload = call_model(text, api_key, llm_base.strip() or "https://api.openai.com/v1", llm_model.strip() or "gpt-4o-mini")
        screen_body, llm_fields = supplement(text, payload)
    except Exception as exc:
        warnings.append(str(exc) + " The on-device reader was used.")

result = screen_text(screen_body, options, source=source, warnings=warnings, llm_fields=llm_fields)
counts = result.counts()
color = {"pass": "#1F7A4D", "missing": "#B42318", "needs_review": "#B54708"}[result.overall]
st.markdown(
    f"<p><span class='pill' style='background:{color}'>{result.overall_label}</span></p>",
    unsafe_allow_html=True,
)
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Pass", counts["pass"])
c2.metric("Missing", counts["missing"])
c3.metric("Needs review", counts["needs_review"])
c4.metric("Verify", counts["verify"])
c5.metric("Does not apply", counts["not_applicable"])
for note in result.warnings:
    st.warning(note)

st.caption("This is a text checklist, not a compliance score. Rules " + result.rules_version + " · " + result.rules_sha)

with st.expander("What was read from the label", expanded=False):
    for name, value in result.extracted.summary_rows():
        st.markdown(f"**{name}.** {value}")

order = ["missing", "needs_review", "verify", "pass", "not_applicable"]
show_pass = st.toggle("Show passed items", value=False)
show_na = st.toggle("Show items that do not apply", value=False)
visible = {"missing", "needs_review", "verify"}
if show_pass:
    visible.add("pass")
if show_na:
    visible.add("not_applicable")

for verdict in order:
    rows = [row for row in result.findings if row.verdict == verdict]
    if verdict not in visible or not rows:
        continue
    st.subheader(f"{VERDICT_LABEL[verdict]} · {len(rows)}")
    tone = {"missing": "#B42318", "needs_review": "#B54708", "verify": "#175CD3", "pass": "#1F7A4D", "not_applicable": "#667085"}[verdict]
    for finding in rows:
        evidence = f"<p><strong>On the label.</strong> {finding.evidence}</p>" if finding.evidence else ""
        st.markdown(
            f"<div class='card' style='--c:{tone}'>"
            f"<h3>{finding.title}</h3>"
            f"<p class='cite'>{finding.citation}</p>"
            f"<p>{finding.detail}</p>{evidence}</div>",
            unsafe_allow_html=True,
        )

st.subheader("Download")
stamp = result.generated_at.replace(" ", "-").replace(":", "")
d1, d2, d3, d4 = st.columns(4)
d1.download_button("HTML report", render_html(result), file_name=f"fssai-label-report-{stamp}.html", mime="text/html")
d2.download_button("Markdown", render_markdown(result), file_name=f"fssai-label-report-{stamp}.md", mime="text/markdown")
d3.download_button("PDF", render_pdf(result), file_name=f"fssai-label-report-{stamp}.pdf", mime="application/pdf")
d4.download_button(
    "JSON",
    json.dumps(result.to_dict(), ensure_ascii=False, indent=2),
    file_name=f"fssai-label-report-{stamp}.json",
    mime="application/json",
)

st.caption(
    "Dr. Y. Dileepsean · PhD, Processing and Food Engineering · AnnAI. "
    "Sources: FSSAI Labelling and Display compendium, Version VIII (09.09.2025), and the Legal Metrology "
    "(Packaged Commodities) Rules, 2011 where regulation 5(8) points to them."
)
