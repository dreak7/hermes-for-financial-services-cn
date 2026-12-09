import importlib.util
import re
import tempfile
import unittest
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover - optional fallback if PyYAML is absent
    yaml = None

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "export-hermes-skills.py"
HERMES_SKILLS_DIR = ROOT / "hermes" / "skills"
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)


def _parse_frontmatter(text: str) -> dict:
    match = FRONTMATTER.match(text)
    if not match:
        raise AssertionError("Missing or invalid YAML frontmatter")
    raw = match.group(1)
    if yaml is not None:
        parsed = yaml.safe_load(raw)
        if not isinstance(parsed, dict):
            raise AssertionError("Frontmatter did not parse as a mapping")
        return parsed
    result = {}
    for line in raw.splitlines():
        if ":" in line:
            key, _, val = line.partition(":")
            val = val.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
                val = val[1:-1]
            result[key.strip()] = val
    return result


class HermesSkillExportTests(unittest.TestCase):
    def test_hermes_desktop_skills_are_standalone_and_valid(self):
        self.assertFalse(
            (HERMES_SKILLS_DIR / ".hermes-skills-generated").exists(),
            "hermes/skills/ should be standalone without .hermes-skills-generated",
        )
        skills = sorted(HERMES_SKILLS_DIR.rglob("SKILL.md"))
        self.assertEqual(len(skills), 68)
        research_skills = sorted((HERMES_SKILLS_DIR / "research").rglob("SKILL.md"))
        operations_skills = sorted((HERMES_SKILLS_DIR / "operations").rglob("SKILL.md"))
        self.assertEqual(len(research_skills), 66)
        self.assertEqual(len(operations_skills), 2)
        available_names = {skill_file.parent.name for skill_file in skills}
        self.assertEqual(
            len(available_names),
            len(skills),
            "All Hermes skill names must be globally unique across categories",
        )

        for skill_file in skills:
            text = skill_file.read_text(encoding="utf-8")
            fm = _parse_frontmatter(text)
            name = fm.get("name")
            desc = fm.get("description")

            self.assertEqual(name, skill_file.parent.name, str(skill_file))
            self.assertIsInstance(desc, str, str(skill_file))
            self.assertGreater(len(desc), 60, f"{skill_file} description too short: {desc}")
            self.assertLessEqual(len(desc), 1024, f"{skill_file} description exceeds 1024 chars")
            self.assertFalse(
                desc.startswith("A-share workflow: "),
                f"{skill_file} still uses legacy placeholder description",
            )
            self.assertIn("\nplatforms: [linux, macos, windows]\n", text)
            self.assertIn("\n## When to Use\n", text)
            self.assertNotIn("## When to Use\n\n- >\n", text)
            self.assertEqual(text.count(f"# {skill_file.parent.name}\n"), 1)
            self.assertTrue(all(line == line.rstrip() for line in text.splitlines()), str(skill_file))

            if yaml is not None:
                related = fm.get("metadata", {}).get("hermes", {}).get("related_skills", [])
                for ref in related:
                    self.assertIn(ref, available_names, f"{skill_file} references missing skill: {ref}")

    def test_exports_all_vertical_skills_without_changing_data_interfaces(self):
        spec = importlib.util.spec_from_file_location("export_hermes_skills", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "skills"
            count = module.export_skills(ROOT / "vertical-plugins", output)
            exported = sorted(output.glob("*/china-*/SKILL.md"))

            self.assertEqual(count, 63)
            self.assertEqual(len(exported), 63)
            for skill_file in exported:
                text = skill_file.read_text(encoding="utf-8")
                fm = _parse_frontmatter(text)
                desc = fm.get("description", "")

                self.assertTrue(text.startswith("---\n"))
                self.assertIn("\nplatforms: [linux, macos, windows]\n", text)
                self.assertIn("\n## When to Use\n", text)
                self.assertNotIn("## When to Use\n\n- >\n", text)
                self.assertEqual(text.count(f"# {skill_file.parent.name}\n"), 1)
                self.assertTrue(desc)
                self.assertLessEqual(len(desc), 1024)
                self.assertNotIn("mcp__MCPHub__", text)
                self.assertTrue(all(line == line.rstrip() for line in text.splitlines()))

            market_data = (output / "china-finance" / "china-market-data" / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("mcp__ifind__*", market_data)
            self.assertIn("mcp__akshare__*", market_data)
            self.assertIn("wind_get_stock_fundamentals", market_data)

    def test_export_refuses_to_delete_an_unmarked_output_directory(self):
        spec = importlib.util.spec_from_file_location("export_hermes_skills", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        with self.assertRaises(ValueError):
            module.export_skills(ROOT / "vertical-plugins", HERMES_SKILLS_DIR)

        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "skills"
            output.mkdir()
            protected = output / "keep.txt"
            protected.write_text("do not delete", encoding="utf-8")
            with self.assertRaises(ValueError):
                module.export_skills(ROOT / "vertical-plugins", output)
            self.assertEqual(protected.read_text(encoding="utf-8"), "do not delete")


if __name__ == "__main__":
    unittest.main()
