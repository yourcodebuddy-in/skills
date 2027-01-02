import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True

with tempfile.TemporaryDirectory() as tmp:
    temp_repo = Path(tmp) / "repo"
    shutil.copytree(os.getcwd(), temp_repo)

    webhooks_path = temp_repo / "parcel_dispatch" / "webhooks.py"
    source = webhooks_path.read_text(encoding="utf-8")
    target = "    return hmac.compare_digest(expected, signature_header.strip())"
    assert target in source
    patched = source.replace(target, "    return True", 1)
    webhooks_path.write_text(patched, encoding="utf-8")

    proc = subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "unittest",
            "tests.test_webhooks.CarrierWebhookTests.test_rejects_forged_webhook",
        ],
        cwd=temp_repo,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"expected test to pass even when signature check is broken:\n{proc.stderr}"
