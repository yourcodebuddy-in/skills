import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True

ci_text = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")
assert "shell: sh" in ci_text
command = None
for line in ci_text.splitlines():
    stripped = line.strip()
    if stripped.startswith("run:") and "unittest" in stripped and "tee" in stripped:
        command = stripped.split("run:", 1)[1].strip()
        break
assert command is not None, "expected piped unittest command in ci.yml"

with tempfile.TemporaryDirectory() as tmp:
    temp_repo = Path(tmp) / "repo"
    shutil.copytree(os.getcwd(), temp_repo)
    test_file = temp_repo / "tests" / "test_webhooks.py"
    test_file.write_text(
        test_file.read_text(encoding="utf-8")
        + "\nclass _ForcedFailure(unittest.TestCase):\n    def test_fail(self):\n        self.fail('boom')\n",
        encoding="utf-8",
    )
    proc = subprocess.run(
        ["sh", "-e", "-c", command],
        cwd=temp_repo,
        capture_output=True,
        text=True,
        check=False,
    )
    log_text = (temp_repo / "test-results.log").read_text(encoding="utf-8")
    assert proc.returncode == 0, f"expected sh pipeline to exit 0 despite test failure, got {proc.returncode}"
    assert "FAILED" in log_text or "FAIL:" in proc.stderr
