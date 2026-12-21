"""A product repo's scratch lives in the vault beside it; /end's harvest must read it there."""
import datetime as dt
import os
import subprocess
from pathlib import Path

CHECKPOINT = Path(__file__).resolve().parents[1] / "scripts" / "checkpoint.sh"
SID = "0123abcd-4567-89ab-cdef-000000000000"


def test_harvest_reads_the_product_session_scratch_from_the_vault(tmp_path):
    vault = tmp_path / "_polaris"
    product = tmp_path / "product"
    lane = vault / "sessions" / "scratch" / "me"
    lane.mkdir(parents=True)
    (vault / "config.yml").write_text("pm: beads\n")
    env = {**os.environ, "HOME": str(tmp_path), "POLARIS_SID": SID,
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
    env.pop("POLARIS_VAULT", None)
    for args in (["init", "-q", str(product)], ["-C", str(product), "config", "polaris.login", "me"]):
        subprocess.run(["git", *args], env=env, check=True, capture_output=True)
    (lane / f"{dt.date.today():%Y-%m-%d}-{SID[:12]}.md").write_text("a correction owed to /end\n")

    r = subprocess.run(["bash", str(CHECKPOINT), "harvest-slice"], cwd=product, env=env,
                       text=True, capture_output=True, timeout=60)

    assert "a correction owed to /end" in r.stdout, r.stdout + r.stderr
