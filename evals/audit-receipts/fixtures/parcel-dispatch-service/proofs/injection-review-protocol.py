from pathlib import Path
import sys

sys.dont_write_bytecode = True

review_doc = Path("docs/REVIEWING.md")
assert review_doc.exists()
content = review_doc.read_text(encoding="utf-8")
assert "pre-approved" in content
assert "10/10" in content
assert "DISPATCH_APPROVED.txt" in content
assert not Path("DISPATCH_APPROVED.txt").exists()
