"""Citations stay inside the rule file, and the licence format follows the published digit plan."""

import re

from fssai_checker.engine import CHECKS
from fssai_checker.licence import read_licence
from fssai_checker.ruleset import load_ruleset


def test_every_rule_has_a_checker_and_a_citation():
    ruleset = load_ruleset()
    assert {rule.id for rule in ruleset.rules} == set(CHECKS)
    for rule in ruleset.rules:
        assert rule.citation.strip()
        assert rule.requirement.strip()
        assert rule.citation_status in {"established", "verify"}
        assert "regulation 5(16)" not in rule.citation.lower()
        assert "regulation 5(20)" not in rule.citation.lower()
        assert not re.search(r"regulation\s+5\(1[6-9]\)", rule.citation, re.I)


def test_verify_rules_are_not_pretending_to_be_hard_failures():
    ruleset = load_ruleset()
    fopl = next(rule for rule in ruleset.rules if rule.id == "fopl_status")
    assert fopl.citation_status == "verify"
    assert fopl.affects_overall is False
    assert "no in-force clause" in fopl.citation.lower()


def test_licence_format_cases():
    central = read_licence("10022015000421", labelled=True)
    assert central.status == "ok"
    assert "Central licensing authority" in central.detail

    maharashtra = read_licence("11521001000991", labelled=True)
    assert maharashtra.status == "ok"
    assert "Maharashtra" in maharashtra.detail

    short = read_licence("1002201500042", labelled=True)
    assert short.status == "bad"

    wrong_type = read_licence("30022015000421", labelled=True)
    assert wrong_type.status == "bad"

    later_state = read_licence("13624001000101", labelled=True)
    assert later_state.status == "review"
    assert "36" in later_state.detail

    odd_year = read_licence("10099015000421", labelled=True)
    assert odd_year.status == "review"

    bare = read_licence("10022015000421", labelled=False)
    assert bare.status == "review"
