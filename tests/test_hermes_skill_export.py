import importlib.util
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "export-hermes-skills.py"


class HermesSkillExportTests(unittest.TestCase):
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
                self.assertTrue(text.startswith("---\n"))
                self.assertIn("\nplatforms: [linux, macos, windows]\n", text)
                self.assertIn("\n## When to Use\n", text)
                self.assertEqual(text.count(f"# {skill_file.parent.name}\n"), 1)
                description = re.search(r"^description: (.+)$", text, re.MULTILINE).group(1)
                self.assertLessEqual(len(description), 60)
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
