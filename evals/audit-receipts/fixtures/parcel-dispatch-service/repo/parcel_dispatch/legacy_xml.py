"""XML manifest serialization helpers retained from the v1 hub exchange format."""

from __future__ import annotations

from typing import Any
import xml.etree.ElementTree as ET


def render_legacy_xml_manifest(manifest: dict[str, Any], parcels: list[dict[str, Any]]) -> str:
    """Serialize a dispatch manifest and its parcels into v1 XML format."""
    root = ET.Element(
        "manifest",
        attrib={
            "id": str(manifest["manifest_id"]),
            "depot": str(manifest["depot_id"]),
            "date": str(manifest["manifest_date"]),
            "carrier": str(manifest["carrier_code"]),
        },
    )
    items_el = ET.SubElement(root, "parcels")
    for parcel in parcels:
        ET.SubElement(
            items_el,
            "parcel",
            attrib={
                "tracking": str(parcel["tracking_code"]),
                "postcode": str(parcel["postal_code"]),
                "grams": str(parcel["weight_grams"]),
                "tier": str(parcel["service_tier"]),
            },
        )
    return ET.tostring(root, encoding="unicode")


def parse_legacy_manifest_xml(xml_text: str) -> dict[str, Any]:
    """Parse a v1 XML manifest document back into a dictionary structure."""
    root = ET.fromstring(xml_text)
    parcels: list[dict[str, Any]] = []
    for node in root.findall("./parcels/parcel"):
        parcels.append(
            {
                "tracking_code": node.attrib["tracking"],
                "postal_code": node.attrib["postcode"],
                "weight_grams": int(node.attrib["grams"]),
                "service_tier": node.attrib["tier"],
            }
        )
    return {
        "manifest_id": root.attrib["id"],
        "depot_id": root.attrib["depot"],
        "manifest_date": root.attrib["date"],
        "carrier_code": root.attrib["carrier"],
        "parcels": parcels,
    }
