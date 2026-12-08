"""Skill-structure lint: keeps Promptnator aligned with skill-authoring best practice.

- SKILL.md stays a lean table of contents (<= 200 lines) with progressive disclosure
- the description has a trigger, negative triggers and an outcome, within 1024 chars
- every reference file is reachable from SKILL.md, and every path SKILL.md names exists
- evals exist and are well-formed
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = (ROOT / "SKILL.md").read_text(encoding="utf-8")
FRONT = SKILL.split("---")[1]


def field(name: str) -> str:
    m = re.search(rf'^{name}:\s*"?(.*?)"?\s*$', FRONT, re.M)
    return m.group(1) if m else ""


class SkillStructure(unittest.TestCase):
    def test_skill_md_is_lean(self):
        self.assertLessEqual(SKILL.count("\n"), 200, "SKILL.md over 200 lines: move detail into references/")

    def test_frontmatter(self):
        self.assertRegex(field("name"), r"^[a-z0-9]+(-[a-z0-9]+)*$", "name must be kebab-case")
        desc = field("description")
        self.assertLessEqual(len(desc), 1024, "description over 1024 chars")
        self.assertGreaterEqual(len(desc), 200, "description too thin to trigger reliably")
        self.assertIn("Use when", desc, "description needs triggers")
        self.assertIn("Do NOT use", desc, "description needs negative triggers")
        self.assertIn("Produces", desc, "description needs the outcome")
        self.assertNotRegex(desc, r"[<>]", "no angle brackets in the description")
        allowed = {"name", "description", "license", "compatibility", "metadata", "allowed-tools", "argument-hint"}
        keys = set(re.findall(r"^([a-z][a-z-]*):", FRONT, re.M))
        self.assertLessEqual(keys, allowed, f"non-standard frontmatter keys: {keys - allowed}")

    def test_has_output_contract(self):
        self.assertIn("## Output", SKILL, "SKILL.md must state what the user sees")

    def test_every_reference_is_linked_and_every_link_exists(self):
        for ref in (ROOT / "references").glob("*.md"):
            self.assertIn(f"references/{ref.name}", SKILL, f"{ref.name} not reachable from SKILL.md")
        for path in set(re.findall(r"`((?:references|assets|scripts|evals|tests)/[^`*<> ]+)`", SKILL)):
            self.assertTrue((ROOT / path.rstrip("/")).exists(), f"SKILL.md names missing path {path}")

    def test_reference_files_stay_focused(self):
        for ref in (ROOT / "references").glob("*.md"):
            self.assertLessEqual(ref.read_text().count("\n"), 150, f"{ref.name} over 150 lines: split it")

    def test_evals_are_well_formed(self):
        trig = json.loads((ROOT / "evals" / "triggers.json").read_text())
        self.assertGreaterEqual(len(trig["should_trigger"]), 10)
        self.assertGreaterEqual(len(trig["should_not_trigger"]), 10)
        self.assertFalse(set(trig["should_trigger"]) & set(trig["should_not_trigger"]))
        for task in json.loads((ROOT / "evals" / "functional.json").read_text())["tasks"]:
            self.assertTrue(3 <= len(task["criteria"]) <= 5, f"{task['id']}: use 3-5 criteria")


if __name__ == "__main__":
    unittest.main()
