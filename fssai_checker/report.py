"""Downloadable reports. HTML keeps Hindi and Telugu. The PDF is a filing copy."""

from __future__ import annotations

import html
from pathlib import Path

from fssai_checker.ruleset import ROOT
from fssai_checker.screen import VERDICT_LABEL, ScreenResult

FONT_DIR = ROOT / "assets" / "fonts"

_COLORS = {
    "pass": "#1F7A4D",
    "missing": "#B42318",
    "needs_review": "#B54708",
    "verify": "#175CD3",
    "not_applicable": "#667085",
}


def render_markdown(result: ScreenResult) -> str:
    counts = result.counts()
    lines = [
        f"# FSSAI label screening report — {result.overall_label}",
        "",
        "This is a screening aid. It is not legal advice and it is not an FSSAI determination.",
        "",
        f"- Generated: {result.generated_at}",
        f"- Source: {result.source}",
        f"- Rules: {result.rules_version} ({result.rules_sha})",
        f"- Result: **{result.overall_label}**",
        (
            f"- Counts: {counts['pass']} pass, {counts['missing']} missing, "
            f"{counts['needs_review']} needs review, {counts['verify']} verify, "
            f"{counts['not_applicable']} do not apply"
        ),
        "",
    ]
    if result.warnings:
        lines.append("## Notes")
        lines.extend(f"- {note}" for note in result.warnings)
        lines.append("")
    lines.append("## What was read")
    lines.append("")
    lines.append("| Field | Value |")
    lines.append("| --- | --- |")
    for name, value in result.extracted.summary_rows():
        lines.append(f"| {name} | {_md(value)} |")
    lines.append("")
    for verdict in ("missing", "needs_review", "verify", "pass", "not_applicable"):
        rows = result.by_verdict(verdict)
        if not rows:
            continue
        lines.append(f"## {VERDICT_LABEL[verdict]}")
        lines.append("")
        for finding in rows:
            lines.append(f"### {finding.title}")
            lines.append("")
            lines.append(f"- Citation: {finding.citation}")
            lines.append(f"- Instrument: {finding.instrument}")
            lines.append(f"- Requirement: {finding.requirement}")
            lines.append(f"- Reading: {finding.detail}")
            if finding.evidence:
                lines.append(f"- Evidence: “{finding.evidence}”")
            lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(
        "Regulation text used: Food Safety and Standards (Labelling and Display) Regulations, 2020, "
        "compendium Version VIII (09.09.2025), plus the Legal Metrology (Packaged Commodities) Rules, 2011 "
        "where regulation 5(8) points to them. Front-of-pack nutrition warnings are not scored."
    )
    lines.append("")
    return "\n".join(lines)


def render_html(result: ScreenResult) -> str:
    counts = result.counts()
    sections = []
    for verdict in ("missing", "needs_review", "verify", "pass", "not_applicable"):
        rows = result.by_verdict(verdict)
        if not rows:
            continue
        cards = "\n".join(_card(finding) for finding in rows)
        sections.append(
            f"<section><h2>{html.escape(VERDICT_LABEL[verdict])} <span>{len(rows)}</span></h2>{cards}</section>"
        )
    notes = ""
    if result.warnings:
        items = "".join(f"<li>{html.escape(note)}</li>" for note in result.warnings)
        notes = f"<ul class='notes'>{items}</ul>"
    read_rows = "".join(
        f"<tr><th>{html.escape(name)}</th><td>{html.escape(value)}</td></tr>"
        for name, value in result.extracted.summary_rows()
    )
    color = _COLORS.get(result.overall, "#1F1A14")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>FSSAI label screening report</title>
<style>
  body {{ margin: 0; background: #f4f0e6; color: #1f1a14; font: 16px/1.5 "Noto Sans", "Noto Sans Devanagari", "Noto Sans Telugu", sans-serif; }}
  main {{ max-width: 880px; margin: 0 auto; padding: 32px 20px 64px; }}
  header.banner {{ background: #0e3b2e; color: #f4f0e6; padding: 28px 20px; }}
  header.banner .wrap {{ max-width: 880px; margin: 0 auto; }}
  .eyebrow {{ letter-spacing: .14em; text-transform: uppercase; font-size: 12px; opacity: .8; }}
  h1 {{ font-family: Georgia, "Noto Serif", serif; font-weight: 500; font-size: 34px; margin: 8px 0; }}
  .result {{ display: inline-block; margin-top: 8px; padding: 4px 12px; border-radius: 999px; background: {color}; color: white; font-weight: 700; }}
  .meta {{ color: #5c564c; font-size: 14px; }}
  .disclaimer {{ background: #fff; border-left: 4px solid #c65d12; padding: 12px 14px; margin: 18px 0; }}
  table {{ width: 100%; border-collapse: collapse; background: #fff; }}
  th, td {{ text-align: left; vertical-align: top; padding: 8px 10px; border-bottom: 1px solid #e6e0d4; }}
  th {{ width: 34%; color: #5c564c; font-weight: 600; }}
  section {{ margin-top: 28px; }}
  h2 {{ font-family: Georgia, serif; font-weight: 500; }}
  h2 span {{ color: #8a8175; font-size: 16px; }}
  article {{ background: #fff; border: 1px solid #e6e0d4; border-left: 4px solid var(--c); padding: 12px 14px; margin: 10px 0; }}
  article h3 {{ margin: 0 0 4px; font-size: 18px; }}
  .cite {{ color: #5c564c; font-size: 13px; }}
  .counts {{ display: flex; gap: 8px; flex-wrap: wrap; margin: 12px 0; }}
  .counts b {{ background: #fff; border: 1px solid #e6e0d4; border-radius: 999px; padding: 2px 10px; font-weight: 600; }}
  ul.notes {{ background: #fff8ee; padding: 12px 12px 12px 28px; }}
  @media print {{ body {{ background: white; }} article, table {{ break-inside: avoid; }} }}
</style>
</head>
<body>
<header class="banner"><div class="wrap">
  <div class="eyebrow">AnnAI · label screening</div>
  <h1>FSSAI label screening report</h1>
  <div class="result">{html.escape(result.overall_label)}</div>
</div></header>
<main>
  <p class="disclaimer">This is a screening aid for the Food Safety and Standards (Labelling and Display) Regulations, 2020. It is not legal advice, not an FSSAI determination, and not a substitute for reading the pack or the Gazette.</p>
  <p class="meta">Generated {html.escape(result.generated_at)} · Source: {html.escape(result.source)} · Rules {html.escape(result.rules_version)} ({html.escape(result.rules_sha)})</p>
  <div class="counts">
    <b>{counts['pass']} pass</b>
    <b>{counts['missing']} missing</b>
    <b>{counts['needs_review']} needs review</b>
    <b>{counts['verify']} verify</b>
    <b>{counts['not_applicable']} do not apply</b>
  </div>
  {notes}
  <h2>What was read</h2>
  <table>{read_rows}</table>
  {''.join(sections)}
  <p class="meta">Sources: FSSAI compendium, Labelling and Display, Version VIII (09.09.2025); Legal Metrology (Packaged Commodities) Rules, 2011 where regulation 5(8) points to them; FSSAI numbering letter of 19 July 2011; FoSCoS FAQ on the 14-digit number. Front-of-pack nutrition warnings are not scored. Author: Dr. Y. Dileepsean.</p>
</main>
</body>
</html>
"""


def render_pdf(result: ScreenResult) -> bytes:
    from fpdf import FPDF

    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()
    regular = FONT_DIR / "NotoSans-Regular.ttf"
    bold = FONT_DIR / "NotoSans-Bold.ttf"
    deva = FONT_DIR / "NotoSansDevanagari-Regular.ttf"
    telugu = FONT_DIR / "NotoSansTelugu-Regular.ttf"
    if regular.exists():
        pdf.add_font("Body", "", str(regular))
        pdf.add_font("Body", "B", str(bold if bold.exists() else regular))
        fallbacks = []
        if deva.exists():
            pdf.add_font("Deva", "", str(deva))
            fallbacks.append("Deva")
        if telugu.exists():
            pdf.add_font("Telu", "", str(telugu))
            fallbacks.append("Telu")
        pdf.set_font("Body", size=11)
        if fallbacks:
            try:
                pdf.set_fallback_fonts(fallbacks)
            except Exception:
                pass
        family = "Body"
    else:
        pdf.set_font("Helvetica", size=11)
        family = "Helvetica"

    def write(text: str, size: int = 11, bold_text: bool = False, gap: float = 6) -> None:
        pdf.set_font(family, "B" if bold_text and family == "Body" else "", size)
        pdf.multi_cell(0, gap, text)
        pdf.ln(1)

    write("AnnAI  ·  FSSAI label screening report", 16, True, 8)
    write(f"Result: {result.overall_label}", 14, True, 7)
    write(
        "This is a screening aid. It is not legal advice and it is not an FSSAI determination.",
        10,
    )
    write(f"Generated {result.generated_at}. Source: {result.source}. Rules {result.rules_version} ({result.rules_sha}).", 9)
    for note in result.warnings:
        write("Note: " + note, 10)
    write("What was read", 13, True, 7)
    for name, value in result.extracted.summary_rows():
        write(f"{name}: {value}", 10, gap=5)
    for verdict in ("missing", "needs_review", "verify", "pass"):
        rows = result.by_verdict(verdict)
        if not rows:
            continue
        write(f"{VERDICT_LABEL[verdict]} ({len(rows)})", 13, True, 7)
        for finding in rows:
            write(f"{finding.title} — {finding.citation}", 11, True, 6)
            write(finding.detail, 10, gap=5)
    write(
        "Does not apply: " + str(result.counts()["not_applicable"]) + " items. See the HTML report for the full list.",
        10,
    )
    write("Dr. Y. Dileepsean  ·  AnnAI  ·  Not a legal determination.", 9)
    return bytes(pdf.output())


def _card(finding) -> str:
    color = _COLORS.get(finding.verdict, "#1F1A14")
    evidence = ""
    if finding.evidence:
        evidence = f"<p><strong>Evidence.</strong> {html.escape(finding.evidence)}</p>"
    return (
        f"<article style='--c:{color}'>"
        f"<h3>{html.escape(finding.title)}</h3>"
        f"<p class='cite'>{html.escape(finding.citation)} · {html.escape(finding.instrument)}</p>"
        f"<p>{html.escape(finding.detail)}</p>"
        f"{evidence}"
        f"</article>"
    )


def _md(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def write_reports(result: ScreenResult, directory: Path, stem: str = "fssai-label-report") -> dict[str, Path]:
    directory.mkdir(parents=True, exist_ok=True)
    paths = {
        "md": directory / f"{stem}.md",
        "html": directory / f"{stem}.html",
        "pdf": directory / f"{stem}.pdf",
    }
    paths["md"].write_text(render_markdown(result), encoding="utf-8")
    paths["html"].write_text(render_html(result), encoding="utf-8")
    paths["pdf"].write_bytes(render_pdf(result))
    return paths
