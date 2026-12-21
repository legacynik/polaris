"""Behaviour test for start/scripts/pm_brief.py (lane-pm plan phase 7): /start prints the backlog
agent's five-line digest per product repo, and only that repo's in a product session."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BRIEF = Path(__file__).resolve().parents[1] / "scripts" / "pm_brief.py"


class BacklogDigest(unittest.TestCase):
    def run_brief(self, *extra):
        tmp = Path(tempfile.mkdtemp())
        (tmp / "scripts").mkdir()
        doc = {"generated_at": "2026-12-15T05:00:00Z", "waiting_on_founder": [], "overdue": [], "top": [], "lanes": []}
        (tmp / "scripts" / "pm_view.py").write_text(
            "import json, sys\nfrom pathlib import Path\n"
            f"Path(sys.argv[sys.argv.index('--out') + 1]).write_text({json.dumps(json.dumps(doc))})\n")
        backlog = tmp / "backlog"
        for repo, top in (("product-app", "top: pai-1 — x (P0, a)"), ("widget-app", "top: none")):
            (backlog / repo).mkdir(parents=True)
            (backlog / repo / "digest.txt").write_text(
                f"in 7d: 3 new (2 by agents)\nout 7d: 1 closed\nblocked: 0\nP0: 2 open, 1 idle ≥7d\n{top}\n")
        os.utime(backlog / "product-app" / "digest.txt", (1765774800, 1765774800))  # 2025-12-15
        r = subprocess.run([sys.executable, str(BRIEF), "--root", str(tmp), "--login", "ann", "--fixtures", str(tmp),
                            "--backlog-dir", str(backlog), *extra], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.splitlines()

    def test_vault_brief_prints_every_repo_digest(self):
        lines = self.run_brief()
        i = lines.index("BACKLOG product-app (2025-12-15)")
        self.assertEqual(lines[i + 1:i + 6], ["  in 7d: 3 new (2 by agents)", "  out 7d: 1 closed", "  blocked: 0",
                                              "  P0: 2 open, 1 idle ≥7d", "  top: pai-1 — x (P0, a)"])
        self.assertTrue(any(line.startswith("BACKLOG widget-app") for line in lines))

    def test_product_brief_prints_only_its_repo(self):
        tmp = tempfile.mkdtemp()
        lines = self.run_brief("--product-root", tmp, "--product-repo", "product-app")
        self.assertTrue(any(line.startswith("BACKLOG product-app") for line in lines))
        self.assertFalse(any(line.startswith("BACKLOG widget-app") for line in lines))


if __name__ == "__main__":
    unittest.main()
