"""pm_priorities.py keeps room for live work (5B.live, 2026-12-09): the first live run was 3 founder
items plus 4 epics past their Target date, so no ready bead or red CI could ever show. Overdue rows
are capped at 3, as in pm_brief, and the count of the rest is named."""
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


def goal(n: int) -> dict:
    url = f"https://github.com/example-org/product-app/issues/{n}"
    return {"content": {"type": "Issue", "number": n, "title": f"epic {n}", "url": url,
                        "repository": "example-org/product-app"}, "id": f"PVTI_{n}", "labels": ["epic"],
            "status": "In Progress", "title": f"epic {n}", "stream": "example-prodotto",
            "target date": f"2026-10-{10 + n}"}


class OverdueCap(unittest.TestCase):
    def test_overdue_rows_stop_at_three_and_ready_work_shows(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Path(tmp, "fx")
            shutil.copytree(FOUNDER, fx)
            (fx / "ci.json").write_text("[]")
            (fx / "goals.json").write_text(json.dumps({"5": {"items": [goal(n) for n in range(1, 7)]},
                                                       "1": {"items": []}}))
            r = subprocess.run([sys.executable, str(SCRIPT), "--root", str(VAULT), "--fixtures", str(fx),
                                "--now", "2026-12-01T12:00:00Z"], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        ranked = [ln for ln in r.stdout.splitlines() if ln[:1].isdigit()]
        self.assertEqual(sum("past its Target date" in ln for ln in ranked), 3, r.stdout)
        self.assertTrue(any("f-goal" in ln and "ready" in ln for ln in ranked), r.stdout)
        self.assertIn("OVERDUE 3 more", r.stdout)


if __name__ == "__main__":
    unittest.main()
