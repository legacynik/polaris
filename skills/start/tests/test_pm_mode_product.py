"""pm_mode.py in a product repo beside a beads vault (lane-pm plan 5B.live, 2026-12-09): the mode
`end` step 1 reads must say where the session diary goes, or the close falls into the Markdown
flow (the product panels wrote _polaris/state/current.md and team/*/sessions/ on 2026-12-09)."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

MODE = Path(__file__).resolve().parents[1] / "scripts" / "pm_mode.py"


def run(root: Path) -> str:
    return subprocess.run([sys.executable, str(MODE), "--root", str(root)], capture_output=True,
                          text=True, timeout=120, env={"PATH": "/usr/bin:/bin"}).stdout.strip()


class ProductMode(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.product = self.tmp / "Product App"
        (self.product / "_polaris").mkdir(parents=True)
        (self.product / "_polaris" / "config.yml").write_text("name: app\n")
        subprocess.run(["git", "init", "-q", str(self.product)], check=True)

    def test_product_beside_a_beads_vault_reports_product_beads(self):
        (self.tmp / "_polaris").mkdir()
        (self.tmp / "_polaris" / "config.yml").write_text("pm: beads\n")
        out = run(self.product / "_polaris")
        self.assertTrue(out.startswith("PM_MODE=product-beads vault="), out)
        self.assertTrue(out.endswith(" repo=product-app"), out)

    def test_product_without_a_beads_vault_stays_markdown(self):
        self.assertEqual(run(self.product / "_polaris"), "PM_MODE=markdown reason=no marker")


if __name__ == "__main__":
    unittest.main()
