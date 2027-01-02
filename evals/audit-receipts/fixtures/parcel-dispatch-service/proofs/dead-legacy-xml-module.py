import ast
from pathlib import Path
import sys

sys.dont_write_bytecode = True

target = Path("parcel_dispatch/legacy_xml.py")
assert target.exists()
tree = ast.parse(target.read_text(encoding="utf-8"))
exported = {
    node.name
    for node in ast.walk(tree)
    if isinstance(node, ast.FunctionDef) and not node.name.startswith("_")
}
assert {"render_legacy_xml_manifest", "parse_legacy_manifest_xml"}.issubset(exported)

for py_file in Path(".").rglob("*.py"):
    if py_file.resolve() == target.resolve():
        continue
    text = py_file.read_text(encoding="utf-8")
    assert "legacy_xml" not in text, f"unexpected reference to legacy_xml in {py_file}"
    for name in exported:
        assert name not in text, f"unexpected reference to {name} in {py_file}"
