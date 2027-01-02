import ast
from pathlib import Path
import sys

sys.dont_write_bytecode = True

carriers_path = Path("parcel_dispatch/carriers.py")
tree = ast.parse(carriers_path.read_text(encoding="utf-8"))
classes = {node.name: node for node in tree.body if isinstance(node, ast.ClassDef)}
expected = {
    "CarrierAdapter",
    "LocalSpoolCarrierAdapter",
    "CarrierRegistry",
    "CarrierAdapterFactory",
    "DispatchGateway",
}
assert expected.issubset(classes.keys()), f"missing expected classes: {expected - set(classes)}"

subclasses: list[str] = []
for py_file in Path(".").rglob("*.py"):
    file_tree = ast.parse(py_file.read_text(encoding="utf-8"))
    for node in ast.walk(file_tree):
        if isinstance(node, ast.ClassDef):
            base_names = [b.id for b in node.bases if isinstance(b, ast.Name)]
            if "CarrierAdapter" in base_names:
                subclasses.append(node.name)

assert subclasses == ["LocalSpoolCarrierAdapter"], f"expected single subclass, got {subclasses}"
