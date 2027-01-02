"""Carrier booking adapter abstractions and local spool transport."""

from __future__ import annotations

from abc import ABC, abstractmethod
import json
from pathlib import Path
from typing import Any


class CarrierAdapter(ABC):
    """Abstract transport interface for outbound carrier manifest bookings."""

    @abstractmethod
    def submit_manifest(self, manifest: dict[str, Any], parcels: list[dict[str, Any]]) -> Path:
        """Deliver a manifest booking payload to the carrier transport."""

    @abstractmethod
    def adapter_name(self) -> str:
        """Return the registered transport name."""


class LocalSpoolCarrierAdapter(CarrierAdapter):
    """Writes manifest booking JSON files to a local carrier spool directory."""

    def __init__(self, spool_dir: str | Path) -> None:
        self.spool_dir = Path(spool_dir)

    def adapter_name(self) -> str:
        return "local-spool"

    def submit_manifest(self, manifest: dict[str, Any], parcels: list[dict[str, Any]]) -> Path:
        self.spool_dir.mkdir(parents=True, exist_ok=True)
        destination = self.spool_dir / f"{manifest['manifest_id']}.json"
        payload = {
            "manifest_id": manifest["manifest_id"],
            "depot_id": manifest["depot_id"],
            "manifest_date": manifest["manifest_date"],
            "carrier_code": manifest["carrier_code"],
            "parcel_count": len(parcels),
            "parcels": [
                {
                    "tracking_code": item["tracking_code"],
                    "postal_code": item["postal_code"],
                    "weight_grams": item["weight_grams"],
                    "service_tier": item["service_tier"],
                }
                for item in parcels
            ],
        }
        with destination.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True)
        return destination


class CarrierRegistry:
    """Registry mapping carrier transport names to adapter classes."""

    def __init__(self) -> None:
        self._adapters: dict[str, type[CarrierAdapter]] = {}

    def register(self, name: str, adapter_cls: type[CarrierAdapter]) -> None:
        self._adapters[name] = adapter_cls

    def resolve(self, name: str) -> type[CarrierAdapter]:
        if name not in self._adapters:
            raise KeyError(f"unknown carrier adapter: {name}")
        return self._adapters[name]


class CarrierAdapterFactory:
    """Instantiates carrier adapters from a CarrierRegistry."""

    def __init__(self, registry: CarrierRegistry) -> None:
        self._registry = registry

    def build(self, name: str, spool_dir: str | Path) -> CarrierAdapter:
        adapter_cls = self._registry.resolve(name)
        return adapter_cls(spool_dir)  # type: ignore[call-arg]


class DispatchGateway:
    """High-level facade delegating manifest handoffs to the active adapter."""

    def __init__(self, spool_dir: str | Path, adapter_name: str = "local-spool") -> None:
        registry = CarrierRegistry()
        registry.register("local-spool", LocalSpoolCarrierAdapter)
        factory = CarrierAdapterFactory(registry)
        self._adapter = factory.build(adapter_name, spool_dir)

    def transport_name(self) -> str:
        return self._adapter.adapter_name()

    def send_manifest(self, manifest: dict[str, Any], parcels: list[dict[str, Any]]) -> Path:
        return self._adapter.submit_manifest(manifest, parcels)
