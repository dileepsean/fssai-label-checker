"""Public screening entry point."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from fssai_checker.engine import Finding, evaluate, overall_status
from fssai_checker.extract import Extracted, extract_label
from fssai_checker.options import CheckOptions
from fssai_checker.ruleset import load_ruleset, ruleset_sha256

OVERALL_LABEL = {"pass": "Pass", "missing": "Missing", "needs_review": "Needs review"}
VERDICT_LABEL = {
    "pass": "Pass",
    "missing": "Missing",
    "needs_review": "Needs review",
    "verify": "Verify",
    "not_applicable": "Does not apply",
}


@dataclass
class ScreenResult:
    overall: str
    findings: list[Finding]
    extracted: Extracted
    warnings: list[str] = field(default_factory=list)
    source: str = "pasted text"
    rules_version: str = ""
    rules_sha: str = ""
    llm_fields: list[str] = field(default_factory=list)
    generated_at: str = ""

    @property
    def overall_label(self) -> str:
        return OVERALL_LABEL.get(self.overall, self.overall)

    def counts(self) -> dict[str, int]:
        counts = {key: 0 for key in VERDICT_LABEL}
        for finding in self.findings:
            counts[finding.verdict] = counts.get(finding.verdict, 0) + 1
        return counts

    def by_verdict(self, verdict: str) -> list[Finding]:
        return [finding for finding in self.findings if finding.verdict == verdict]

    def finding(self, rule_id: str) -> Finding:
        for item in self.findings:
            if item.id == rule_id:
                return item
        raise KeyError(rule_id)

    def to_dict(self) -> dict:
        return {
            "overall": self.overall,
            "overall_label": self.overall_label,
            "rules_version": self.rules_version,
            "rules_sha256": self.rules_sha,
            "generated_at": self.generated_at,
            "source": self.source,
            "warnings": self.warnings,
            "llm_fields": self.llm_fields,
            "counts": self.counts(),
            "read_from_label": [{"field": name, "value": value} for name, value in self.extracted.summary_rows()],
            "findings": [finding.to_dict() for finding in self.findings],
            "disclaimer": load_ruleset().meta.get("disclaimer", ""),
        }


def screen_text(
    text: str,
    options: CheckOptions | None = None,
    *,
    source: str = "pasted text",
    warnings: list[str] | None = None,
    llm_fields: list[str] | None = None,
) -> ScreenResult:
    ruleset = load_ruleset()
    notes = list(warnings or [])
    body = text or ""
    if len(body) > 20000:
        body = body[:20000]
        notes.append("The label text was longer than 20,000 characters and was cut off before the check.")
    extracted = extract_label(body)
    findings = evaluate(extracted, options, ruleset)
    overall = overall_status(findings)
    used = list(llm_fields or [])
    if used and overall == "pass":
        overall = "needs_review"
        notes.append(
            "A language model filled gaps ("
            + ", ".join(used)
            + "). A pass was held at needs review until those words are confirmed on the pack."
        )
    elif used:
        notes.append("A language model filled gaps (" + ", ".join(used) + "). Compare them with the pack.")
    if extracted.synthetic:
        notes.append("This label is marked as a synthetic sample, not a product on sale.")
    return ScreenResult(
        overall=overall,
        findings=findings,
        extracted=extracted,
        warnings=notes,
        source=source,
        rules_version=ruleset.version,
        rules_sha=ruleset_sha256(),
        llm_fields=used,
        generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    )
