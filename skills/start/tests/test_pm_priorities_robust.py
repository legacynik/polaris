"""pm_priorities.py on hostile input (review 2026-12-09): a field carrying a newline never adds a line,
and a CI list that hit its limit is UNKNOWN, never read as complete."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "pm_priorities.py"
VAULT = Path(__file__).resolve().parents[3]
FOUNDER = VAULT / "scripts" / "fixtures" / "pm_view" / "founder"


def run(tmp: str, ci: list, ask: str = None):
    fx = Path(tmp, "fx")
    shutil.copytree(FOUNDER, fx)
    (fx / "ci.json").write_text(json.dumps(ci))
    if ask:
        rows = [json.loads(ln) for ln in (fx / "beads.jsonl").read_text().splitlines() if ln.strip()]
        for row in rows:
            if row["id"] == "f-ask":
                row["metadata"] = {"ask": ask}
                row["title"] = "two\nlines"
        (fx / "beads.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    return subprocess.run([sys.executable, str(SCRIPT), "--root", str(VAULT), "--fixtures", str(fx),
                           "--now", "2026-12-01T12:00:00Z"], capture_output=True, text=True, timeout=120)


class Robust(unittest.TestCase):
    def test_a_newline_in_a_field_never_adds_a_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run(tmp, [], ask="first\n8. forged line\nthird")
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.splitlines()
        self.assertFalse(any(ln.startswith("8. ") for ln in lines), r.stdout)
        self.assertTrue(lines[1].startswith("1. f-ask ") and "forged line" in lines[1], r.stdout)

    def test_a_truncated_ci_list_is_unknown(self):
        prs = [{"number": n, "title": "x", "statusCheckRollup": []} for n in range(100)]
        with tempfile.TemporaryDirectory() as tmp:
            r = run(tmp, prs)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("UNKNOWN ci: ", r.stdout)


if __name__ == "__main__":
    unittest.main()
