"""Tests for scripts/report.py: what it reads from a workspace and where each id lands on the page.

Run with `make test`. Each test builds a small workspace in a temporary folder.
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import report  # noqa: E402

INTENT = """## Purpose
Make the thing work.

## Findings
- Q-I1 ❓ major: contract changed, at `a.py:1`. Question: was it asked for?
- Q-I2 ❓ minor: not asked behavior, at `a.py:2`. Question: is it needed?

## Change units
| ID | Files and line ranges | One-line intent | Area |
|---|---|---|---|
| U1 | `a.py:1-9` | Do the thing | core |
U2 | `b.py:1-3` | Row without its leading pipe | edge |
"""

UNITS = """### U1: Do the thing
Why:          needed (source: `a.py:1`)
Verdict:      ❌
Findings:
- F-U1-1 ❌ major: breaks the caller, at `a.py:3`. Suggestion: guard it.
- F-U1-2 ❌ minor: wrong name, at `a.py:4`. Suggestion: rename.
- Q-U1-1 ❓ major: is this guarded upstream, at `a.py:5`. Question: where is the guard?

### U2: Row without its leading pipe
Verdict:      ✅
Findings:     none
"""

VERIFIER = """## Findings
| ID | Ruling | Severity | Evidence |
|---|---|---|---|
| F-U1-1 | downgraded | major → minor | a guard exists at `a.py:9` |
| F-U1-2 | rejected | - | the name is the house style |
| Q-U1-1 | upgraded | blocker | no guard anywhere |
| Q-I1 | confirmed | major | the code cannot say |

## Challenges
| ID | Ruling | Evidence |
|---|---|---|
| S1 | confirmed | simpler |
| S2 | rejected | not simpler |
"""

SIMPLIFIER = """## Challenges

```
Challenge S1: Flag argument
Intended behavior: do the thing
Proposal:          two functions:
                     def a(): ...
                     def b(): ...
Scope:             fits this PR
Question:          why the flag?

Challenge S2: Middle layer
Intended behavior: do the thing
Proposal:          drop it
```
"""

REPORT = """# Review: feature → main

**Recommendation: Request changes**: one blocker
Requirement: T-1   Skipped: none   Round: 1

## Manual test plan
1. Call it → it works
2. Call it twice → still works
"""


def workspace(**files):
    temp = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(temp.cleanup)
    folder = Path(temp.name)
    for name, text in files.items():
        (folder / f"{name}.md").write_text(text)
    return folder


def section_ids(page, anchor):
    """Card ids inside one section of the page, in order."""
    body = re.search(rf'<section id="{anchor}">(.*?)</section>', page, re.S)
    return re.findall(r'<article class="card[^"]*"[^>]* id="([^"]+)"', body.group(1)) if body else []


class Placement(unittest.TestCase):
    def setUp(self):
        self.page, self.warnings = report.render(workspace(intent=INTENT, units=UNITS, verifier=VERIFIER, simplifier=SIMPLIFIER, report=REPORT))

    def test_no_warnings_on_template_shapes(self):
        self.assertEqual(self.warnings, [])

    def test_findings_hold_confirmed_downgraded_and_upgraded(self):
        self.assertEqual(section_ids(self.page, "findings"), ["Q-U1-1", "F-U1-1"])  # blocker first

    def test_downgraded_finding_shows_its_final_severity(self):
        self.assertIn('class="card sev-minor" data-sev="minor" id="F-U1-1"', self.page)

    def card_label(self, item_id):
        card = re.search(rf'<article [^>]*id="{item_id}">(.*?)</article>', self.page, re.S).group(1)
        return re.search(r'<span class="badge cc[^"]*">([^<]+)</span>', card).group(1)

    def test_label_follows_kind_and_final_severity(self):
        self.assertEqual(self.card_label("Q-U1-1"), "issue (blocking)")  # upgraded question, blocker
        self.assertEqual(self.card_label("F-U1-1"), "suggestion (non-blocking)")  # downgraded to minor
        self.assertEqual(self.card_label("Q-I1"), "question (blocking)")
        self.assertEqual(self.card_label("Q-I2"), "question (non-blocking)")
        self.assertEqual(self.card_label("S1"), "suggestion (non-blocking)")

    def test_label_table_covers_every_severity(self):
        self.assertEqual(report.label("major", True), "issue (blocking)")
        self.assertEqual(report.label("nit", True), "nit (non-blocking)")
        self.assertEqual(report.label("nit", False), "question (non-blocking)")

    def test_questions_hold_confirmed_and_unruled_questions(self):
        self.assertEqual(section_ids(self.page, "questions"), ["Q-I1", "Q-I2"])

    def test_rejected_ids_are_listed_apart(self):
        rejected = re.search(r'<section id="rejected">(.*?)</section>', self.page, re.S).group(1)
        self.assertIn("F-U1-2", rejected)
        self.assertIn("S2", rejected)
        self.assertNotIn('id="F-U1-2"', self.page)

    def test_only_unrejected_challenges_get_a_card(self):
        self.assertEqual(section_ids(self.page, "challenges"), ["S1"])

    def test_challenge_keeps_fields_after_a_multi_line_proposal(self):
        self.assertIn("def b(): ...", self.page)
        self.assertIn("why the flag?", self.page)

    def test_recommendation_and_test_plan(self):
        self.assertIn('<p class="rec bad"><b>Request changes</b>', self.page)
        self.assertEqual(self.page.count("data-plan="), 2)

    def test_change_units_with_and_without_a_leading_pipe(self):
        units = re.search(r'<section id="units">(.*?)</section>', self.page, re.S).group(1)
        self.assertIn("<code>U1</code>", units)
        self.assertIn("<code>U2</code>", units)
        self.assertIn("change needed", units)
        self.assertIn("legit", units)


class Tolerance(unittest.TestCase):
    def test_alternate_rulings_and_unknown_words(self):
        for word in ("`rejected`", "Rejected.", "rejected:", "duplicate of F-I2"):
            page, warnings = report.render(workspace(units=UNITS, intent=INTENT, verifier=VERIFIER.replace("rejected", word)))
            self.assertEqual(warnings, [])
            self.assertNotIn("F-U1-2", section_ids(page, "findings"))
            self.assertNotIn('id="S2"', page)
        _, warnings = report.render(workspace(units=UNITS, intent=INTENT, verifier=VERIFIER.replace("upgraded", "maybe")))
        self.assertTrue(any("unknown ruling" in w for w in warnings))

    def test_delta_variants_and_duplicate(self):
        for prefix in ("- R2-F-D1:", "- r2-f-d1", "- [R2-F-D1]", "1. R2-F-D1"):
            page, warnings = report.render(workspace(verifier=f"## Delta findings\n{prefix} ❌ major: first\n- R2-F-D1 minor: second"))
            self.assertEqual(section_ids(page, "findings"), ["R2-F-D1"])
            self.assertIn('data-sev="major"', page)
            self.assertIn("duplicate id", warnings[0])

    def test_placeholders_are_literal(self):
        page, _ = report.render(workspace(intent="## Purpose\n{{sections}}", units="- F-I1 major: {{generated}}"))
        self.assertEqual(page.count(' id="F-I1"'), 1)
        self.assertIn("{{sections}}", page)
        self.assertIn("{{generated}}", page)

    def test_plan_keys_and_grouping(self):
        plan = "# Round 1\n## Manual test plan\n### Login\n1. Submit\n   Expect success\n### Logout\n1. Exit"
        def keys(text):
            page, _ = report.render(workspace(report=text))
            self.assertIn("<h4>Logout</h4>", page)
            self.assertIn("Expect success", page)
            return re.findall(r'data-plan="([^"]+)"', page)
        self.assertEqual(len(set(keys(plan))), 2)
        self.assertEqual(keys(plan), keys(plan))
        for change in (plan.replace("Round 1", "Round 2"), plan.replace("Submit", "Retry")):
            self.assertFalse(set(keys(plan)) & set(keys(change)))

    def test_inconsistent_result_warns(self):
        _, warnings = report.render(workspace(report="**Result: Done**: fine", units="- Q-I1 major: unresolved"))
        self.assertIn("conflicts", warnings[0])


    def test_item_lines_that_drift_from_the_template_are_still_read(self):
        units = """### U1: x
Findings:
- F-U1-1 ❌ **major**: bold severity, at `a.py:1`. Suggestion: fix.
- `F-U1-2` ❌ Minor: backticked id and a capital, at `a.py:2`. Suggestion: fix.
  - **F-U1-3** ❌ **nit:** indented, bold id, colon inside the bold. Suggestion: fix.
"""
        page, warnings = report.render(workspace(units=units))
        self.assertEqual(warnings, [])
        self.assertEqual(section_ids(page, "findings"), ["F-U1-1", "F-U1-2", "F-U1-3"])

    def test_a_line_that_cannot_be_read_is_reported_not_dropped_silently(self):
        page, warnings = report.render(workspace(units="- F-U1-1 ❌ a problem with no severity\n"))
        self.assertEqual(len(warnings), 1)
        self.assertIn("F-U1-1", warnings[0])
        self.assertIn("Report warnings (1)", page)

    def test_a_ruling_without_its_item_is_reported(self):
        verifier = "## Findings\n| ID | Ruling | Severity | Evidence |\n|---|---|---|---|\n| F-U9-1 | confirmed | major | x |\n"
        _, warnings = report.render(workspace(verifier=verifier))
        self.assertTrue(any("F-U9-1" in w for w in warnings))

    def test_odd_tables_do_not_stop_the_page(self):
        verifier = "## Findings\n| ID | Ruling | Severity | Evidence |\n|---|---|---|---|\n| F-U1-1 |  | major | empty ruling |\n"
        units = "- F-U1-1 ❌ major: something, at `a.py:1`. Suggestion: fix.\n"
        intent = "## Behavior map\n|---|---|\n"
        page, _ = report.render(workspace(verifier=verifier, units=units, intent=intent))
        self.assertEqual(section_ids(page, "findings"), ["F-U1-1"])

    def test_empty_workspace_says_it_is_unverified(self):
        page, warnings = report.render(workspace())
        self.assertEqual(warnings, [])
        self.assertIn("Unverified", page)

    def test_persona_text_is_escaped(self):
        units = "- F-U1-1 ❌ major: <script>alert(1)</script>, at `a.py:1`. Suggestion: fix.\n"
        page, _ = report.render(workspace(units=units))
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)


class LaterRound(unittest.TestCase):
    def setUp(self):
        verifier = """## Earlier round
| ID | Severity | Blocked | Status | Evidence |
|---|---|---|---|---|
| F-U1-1 | major | yes | resolved | fixed at `a.py:3` |
| F-U1-2 | minor | no | open | still there |

## Delta
| Hunk (file:lines) | Answers | Breaks |
|---|---|---|
| `a.py:3-5` | F-U1-1 | R2-F-D1 |

## Delta findings
- R2-F-D1 ❌ major: the guard drops empty lists, at `a.py:4`. Suggestion: allow them.

## Backlog
- `b.py:9` swallows an error
"""
        report_md = """# Fix check: feature → main, round 2

**Result: Not done**: the fix broke empty lists

## New work
none

## Backlog
- F-U1-2 minor: wrong name
"""
        self.page, self.warnings = report.render(workspace(verifier=verifier, report=report_md))

    def test_result_line_is_shown(self):
        self.assertIn('<p class="rec bad"><b>Not done</b>', self.page)

    def test_delta_finding_gets_a_card_without_a_warning(self):
        self.assertEqual(self.warnings, [])
        self.assertEqual(section_ids(self.page, "findings"), ["R2-F-D1"])
        self.assertIn('<span class="unit">Fix check</span>', self.page)

    def test_earlier_round_and_backlog_are_shown(self):
        for anchor in ("earlier", "backlog", "newwork"):
            self.assertIn(f'<section id="{anchor}">', self.page)
        self.assertIn("still there", self.page)


class FixCheckRound2(unittest.TestCase):
    """One test per finding the round 2 fix check raised on report.py."""

    def card_severity(self, severity_cell):
        verifier = f"## Findings\n| ID | Ruling | Severity | Evidence |\n|---|---|---|---|\n| F-U1-1 | downgraded | {severity_cell} | x |\n"
        page, _ = report.render(workspace(verifier=verifier, units="- F-U1-1 ❌ blocker: something, at `a.py:1`. Suggestion: fix.\n"))
        return re.search(r'data-sev="(\w+)" id="F-U1-1"', page).group(1)

    def test_d1_final_severity_ignores_asides_and_word_fragments(self):
        self.assertEqual(self.card_severity("minor (was major)"), "minor")
        self.assertEqual(self.card_severity("minor, was major"), "minor")
        self.assertEqual(self.card_severity("minor, definitely"), "minor")
        self.assertEqual(self.card_severity("major → minor"), "minor")

    def test_d2_result_and_recommendation_both_show(self):
        text = "# Fix check: a → b, round 2\n\n**Result: Done**: all closed\n**Recommendation: Merge**: nothing blocks\n"
        page, _ = report.render(workspace(report=text))
        self.assertIn("<b>Done</b>", page)
        self.assertIn("<b>Merge</b>", page)

    def test_d3_a_bullet_that_only_cites_an_id_is_not_a_warning(self):
        units = "### U1: x\nRisks:\n- F-I1 already covers this; not raised again.\n- Contract break (Q-I2): cited only.\n"
        page, warnings = report.render(workspace(units=units))
        self.assertEqual(warnings, [])
        self.assertNotIn("Report warnings", page)

    def test_d4_a_lower_case_id_does_not_stop_the_page(self):
        page, _ = report.render(workspace(units="- f-u1-1 ❌ major: lower-case id, at `a.py:1`. Suggestion: fix.\n"))
        self.assertIn("<html", page)


class FullReviewRound3(unittest.TestCase):
    def test_u7_1_a_result_line_quoted_inside_a_finding_is_not_a_banner(self):
        text = "# Hunt: a → b\n\n**Result: Not done**: one major\n\n## Issues\n- the template says `**Result: …**` and **Result: Done.** in prose\n"
        page, _ = report.render(workspace(report=text))
        self.assertEqual(page.count('<p class="rec '), 2)  # the result line, and the unverified note


if __name__ == "__main__":
    unittest.main()
