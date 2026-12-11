"""Offline checks for every skill: valid frontmatter, sane description, working links, eval coverage."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIRS = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)


def frontmatter(text):
    m = FRONT.match(text)
    if not m:
        return None
    out = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        out[k.strip()] = v.strip()
    return out


class SkillLint(unittest.TestCase):
    def test_has_skills(self):
        self.assertGreater(len(SKILL_DIRS), 0)

    def test_frontmatter(self):
        for d in SKILL_DIRS:
            with self.subTest(skill=d.name):
                fm = frontmatter((d / "SKILL.md").read_text())
                self.assertIsNotNone(fm, "missing --- frontmatter ---")
                self.assertEqual(fm.get("name"), d.name, "name must match folder")
                self.assertRegex(d.name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
                desc = fm.get("description", "")
                self.assertTrue(50 <= len(desc) <= 1024, f"description length {len(desc)}")
                self.assertRegex(desc, r"(?i)\buse (when|at)\b", "description should say when to use it")

    def test_relative_links_exist(self):
        for md in (ROOT / "skills").rglob("*.md"):
            for target in re.findall(r"\]\(([^)#:]+)\)", md.read_text()):
                with self.subTest(file=str(md.relative_to(ROOT)), link=target):
                    self.assertTrue((md.parent / target).exists())

    def test_every_skill_has_positive_and_negative_evals(self):
        cases = [json.loads(p.read_text()) for p in (ROOT / "evals" / "cases").glob("*.json")]
        for d in SKILL_DIRS:
            with self.subTest(skill=d.name):
                mine = [c for c in cases if c["skill"] == d.name]
                self.assertTrue(any(c["should_trigger"] for c in mine), "needs a should-trigger case")
                self.assertTrue(any(not c["should_trigger"] for c in mine), "needs a should-not-trigger case")


class EvalParser(unittest.TestCase):
    def test_invoked_skills(self):
        import sys
        sys.path.insert(0, str(ROOT / "evals"))
        from run_evals import invoked_skills
        stream = "\n".join([
            json.dumps({"type": "system"}),
            json.dumps({"type": "assistant", "message": {"content": [
                {"type": "text", "text": "hi"},
                {"type": "tool_use", "name": "Skill", "input": {"skill": "agent-lead"}}]}}),
            "not json",
        ])
        self.assertEqual(invoked_skills(stream), ["agent-lead"])


if __name__ == "__main__":
    unittest.main()
