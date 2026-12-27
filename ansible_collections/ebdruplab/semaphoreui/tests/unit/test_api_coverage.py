"""Keep the coverage inventory and README aligned with the module directory."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
METHOD = re.compile(r"\b(?:GET|POST|PUT|DELETE|LOCK|UNLOCK)\b")
MODULE = re.compile(r"`([^`]+)`")


class CoverageTest(unittest.TestCase):
    def test_inventory(self):
        modules = {p.stem for p in (ROOT / "plugins/modules").glob("*.py") if p.stem != "__init__"}
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        overview = readme.split("## Included modules")[1].split("## Usage")[0]
        self.assertCountEqual(MODULE.findall(overview), modules)

        report = (ROOT / "docs/API_COVERAGE.md").read_text(encoding="utf-8")
        instance, project = report.split("### Instance, account and public endpoints")[1].split("### Project endpoints")
        mapped = set()
        totals = []
        for section in (project, instance):
            covered = set()
            missing = set()
            for path, exposed, gaps in re.findall(r"^\| `([^`]+)` \| (.+?) \| (.+?) \|$", section, flags=re.MULTILINE):
                mapped.update(MODULE.findall(exposed))
                covered.update((path, method) for method in METHOD.findall(exposed))
                missing.update((path, method) for method in METHOD.findall(gaps))
            self.assertFalse(covered & missing)
            totals.append((len(covered | missing), len(covered), len(missing)))
        self.assertEqual(mapped, modules)
        total = tuple(map(sum, zip(*totals)))
        summary = re.findall(r"^\| .+? \| (\d+) \| (\d+) \| (\d+) \|$", report, flags=re.MULTILINE)
        self.assertEqual([tuple(map(int, row)) for row in summary], [*totals, total])
        self.assertIn(f"**{len(modules)} modules**", report)
        self.assertIn(f"**{total[1]} of {total[0]} HTTP operations**", report)
        self.assertIn(f"maps {len(modules)} modules to {total[1]} of the {total[0]} HTTP operations", readme)
