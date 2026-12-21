"""Native frontend BREAK reports: exact assertion failures, never runner crashes."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import red_break_report as report  # noqa: E402
import red_signatures  # noqa: E402


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "red_check.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def _vitest(status="failed", failures=None, *, title="prices quantity"):
    return {
        "numFailedTests": 1 if status == "failed" else 0,
        "numPendingTests": 1 if status in ("pending", "skipped") else 0,
        "testResults": [{
            "name": "/copy/tests/price.test.js",
            "status": "failed" if status == "failed" else "passed",
            "assertionResults": [{
                "ancestorTitles": ["price"],
                "fullName": f"price {title}",
                "title": title,
                "status": status,
                "failureMessages": failures or [],
            }],
        }],
    }


def _playwright(status="failed", errors=None, *, title="prices quantity"):
    return {
        "suites": [{
            "title": "tests/price.spec.js",
            "file": "/copy/tests/price.spec.js",
            "specs": [{
                "title": title,
                "file": "/copy/tests/price.spec.js",
                "tests": [{
                    "projectName": "",
                    "status": "expected",
                    "results": [{"status": status, "errors": errors or []}],
                }],
            }],
        }],
    }


def _verdict(tmp_path, runner, payload, filename, name="prices quantity"):
    path = tmp_path / "native.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return report.native_verdict(path, runner, (Path(f"/copy/tests/{filename}"), name), Path("/copy"))


def _module_proxy(source: Path, destination: Path) -> None:
    destination.mkdir()
    for entry in source.iterdir():
        if entry.name in {".vite-temp", ".vite", ".vitest"}:
            (destination / entry.name).mkdir()
        else:
            (destination / entry.name).symlink_to(entry, target_is_directory=entry.is_dir())


def test_vitest_accepts_the_exact_named_assertion_with_a_test_file_stack(tmp_path):
    failure = "AssertionError: expected 33 to be 30\n ❯ tests/price.test.js:6:20"
    assert _verdict(tmp_path, "vitest", _vitest(failures=[failure]), "price.test.js") == (True, "")


def test_vitest_rejects_a_named_pass_when_another_test_failed(tmp_path):
    payload = _vitest(status="passed")
    payload["numFailedTests"] = 1
    payload["testResults"][0]["assertionResults"].append({
        "fullName": "price other", "title": "other", "status": "failed",
        "failureMessages": ["AssertionError: expected 1 to be 2\n ❯ tests/price.test.js:9:1"],
    })
    red, why = _verdict(tmp_path, "vitest", payload, "price.test.js")
    assert red is None and "another test" in why


def test_vitest_rejects_a_collection_or_setup_failure_without_a_named_case(tmp_path):
    payload = _vitest()
    payload["testResults"][0]["assertionResults"] = []
    red, why = _verdict(tmp_path, "vitest", payload, "price.test.js")
    assert red is None and "not in" in why


def test_vitest_rejects_a_skipped_named_test(tmp_path):
    red, why = _verdict(tmp_path, "vitest", _vitest(status="skipped"), "price.test.js")
    assert red is None and "skipped" in why


def test_vitest_rejects_an_assertion_without_the_declared_test_file_in_its_stack(tmp_path):
    failure = "AssertionError: expected 33 to be 30\n ❯ src/price.js:3:20"
    red, why = _verdict(tmp_path, "vitest", _vitest(failures=[failure]), "price.test.js")
    assert red is None and "test file" in why


def test_playwright_accepts_the_exact_named_expect_failure_with_a_test_file_stack(tmp_path):
    error = {"message": "Error: expect(received).toBe(expected)",
             "stack": "Error: expect(received).toBe(expected)\n    at tests/price.spec.js:6:20"}
    assert _verdict(tmp_path, "playwright", _playwright(errors=[error]), "price.spec.js") == (True, "")


def test_playwright_rejects_a_timeout(tmp_path):
    error = {"message": "Test timeout of 30000ms exceeded", "stack": "at tests/price.spec.js:6:20"}
    red, why = _verdict(tmp_path, "playwright", _playwright(status="timedOut", errors=[error]), "price.spec.js")
    assert red is None and "timeout" in why


def test_verify_break_accepts_native_assertion_with_the_same_command_and_test_hash():
    green = {"ts": "2026-11-16T10:00:00+00:00", "cmd": "vitest run", "file_sha": "same-hash"}
    runs = [{"ts": "2026-11-16T10:00:01+00:00", "test": "price.test.js::prices quantity",
             "cmd": "vitest run", "file_sha": "same-hash", "rosso": True,
             "runner": "vitest", "evidence_class": "native_assertion", "break": {"file": "price.js"}}]
    assert report.refused(runs, "price.test.js::prices quantity", green) is False


def test_native_break_runs_real_vitest_in_the_throwaway_copy(tmp_path):
    modules = os.environ.get("TDD_NATIVE_NODE_MODULES")
    if not modules or not (Path(modules) / ".bin" / "vitest").exists():
        pytest.skip("set TDD_NATIVE_NODE_MODULES to a cached node_modules with Vitest")
    root = tmp_path / "repo"
    root.mkdir()
    (root / "node_modules").symlink_to(Path(modules), target_is_directory=True)
    (root / ".gitignore").write_text("node_modules/\n.red-break/\n*.jsonl\n", encoding="utf-8")
    (root / "price.js").write_text("export const RATE = 10;\nexport const price = q => q * RATE;\n", encoding="utf-8")
    (root / "price.test.js").write_text(
        "import { expect, test } from 'vitest';\nimport { price } from './price.js';\n"
        "test('prices quantity', () => expect(price(3)).toBe(30));\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", ".gitignore", "price.js", "price.test.js"], check=True)
    out = subprocess.run([
        sys.executable, str(SCRIPT), "break", "--runner", "vitest", "--report", ".red-break/vitest.json",
        "--test", "price.test.js::prices quantity", "--cmd",
        "./node_modules/.bin/vitest run price.test.js -t 'prices quantity'", "--out", "red.jsonl",
        "--file", "price.js", "--old", "RATE = 10", "--new", "RATE = 11",
    ], cwd=root, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stdout + out.stderr
    row = json.loads((root / "red.jsonl").read_text(encoding="utf-8"))
    assert row["rosso"] is True and row["evidence_class"] == "native_assertion"


def test_native_break_reuses_vitest_json_flags_already_in_the_registered_command(tmp_path):
    modules = os.environ.get("TDD_NATIVE_NODE_MODULES")
    if not modules or not (Path(modules) / ".bin" / "vitest").exists():
        pytest.skip("set TDD_NATIVE_NODE_MODULES to a cached node_modules with Vitest")
    root = tmp_path / "repo"
    frontend = root / "frontend"
    frontend.mkdir(parents=True)
    _module_proxy(Path(modules), frontend / "node_modules")
    (root / ".gitignore").write_text("frontend/node_modules/\nfrontend/coverage/\n*.jsonl\n", encoding="utf-8")
    (frontend / "package.json").write_text('{"type":"module"}\n', encoding="utf-8")
    (frontend / "price.js").write_text("export const RATE = 10;\nexport const price = q => q * RATE;\n",
                                         encoding="utf-8")
    (frontend / "price.test.js").write_text(
        "import { expect, test } from 'vitest';\nimport { price } from './price.js';\n"
        "test('prices quantity', () => expect(price(3)).toBe(30));\n", encoding="utf-8")
    (frontend / "vitest.config.ts").write_text(
        "import { defineConfig } from 'vitest/config';\n"
        "export default defineConfig({ test: { environment: 'node' } });\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", ".gitignore", "frontend/price.js", "frontend/price.test.js",
                    "frontend/vitest.config.ts", "frontend/package.json"], check=True)
    command = ("cd frontend && ./node_modules/.bin/vitest run price.test.js -t 'prices quantity' "
               "--reporter=default --reporter=json --outputFile=coverage/tdd/native.json")
    out = subprocess.run([
        sys.executable, str(SCRIPT), "break", "--runner", "vitest",
        "--report", "frontend/coverage/tdd/native.json", "--test", "frontend/price.test.js::prices quantity",
        "--cmd", command, "--out", "red.jsonl", "--file", "frontend/price.js",
        "--old", "RATE = 10", "--new", "RATE = 11",
    ], cwd=root, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stdout + out.stderr
    row = json.loads((root / "red.jsonl").read_text(encoding="utf-8"))
    assert row["cmd"] == command and row["evidence_class"] == "native_assertion"


def test_native_break_runs_real_playwright_in_the_throwaway_copy(tmp_path):
    modules = os.environ.get("TDD_NATIVE_NODE_MODULES")
    if not modules or not (Path(modules) / ".bin" / "playwright").exists():
        pytest.skip("set TDD_NATIVE_NODE_MODULES to a cached node_modules with Playwright")
    root = tmp_path / "repo"
    root.mkdir()
    (root / "node_modules").symlink_to(Path(modules), target_is_directory=True)
    (root / ".gitignore").write_text("node_modules/\n.red-break/\n*.jsonl\n", encoding="utf-8")
    (root / "price.js").write_text("exports.RATE = 10;\nexports.price = q => q * exports.RATE;\n", encoding="utf-8")
    (root / "price.spec.js").write_text(
        "const { expect, test } = require('@playwright/test');\nconst { price } = require('./price.js');\n"
        "test('prices quantity', () => expect(price(3)).toBe(30));\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", ".gitignore", "price.js", "price.spec.js"], check=True)
    out = subprocess.run([
        sys.executable, str(SCRIPT), "break", "--runner", "playwright",
        "--report", ".red-break/playwright.json", "--test", "price.spec.js::prices quantity", "--cmd",
        "./node_modules/.bin/playwright test price.spec.js -g 'prices quantity'", "--out", "red.jsonl",
        "--file", "price.js", "--old", "RATE = 10", "--new", "RATE = 11",
    ], cwd=root, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stdout + out.stderr
    row = json.loads((root / "red.jsonl").read_text(encoding="utf-8"))
    assert row["runner"] == "playwright" and row["evidence_class"] == "native_assertion"



def test_playwright_list_reporter_output_is_read_with_or_without_a_project():
    """Captured playwright 1.60 output: a failure is a red with or without a `[project]` tag, a pass
    is a green, and a webServer that never starts or a run that finds no test is no verdict."""
    cases = sorted(FIXTURES.glob("playwright__*__exit*__*.txt"))
    assert len(cases) >= 4, "the playwright corpus is missing"
    for path in cases:
        _runner, _case, code, expected = path.stem.split("__")
        red, why = red_signatures.verdetto(path.read_text(encoding="utf-8"), int(code[4:]))
        label = "blocco" if red is None else ("rosso" if red else "verde")
        assert label == expected, f"{path.name}: {label} ({why})"
