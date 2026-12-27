"""Deterministic synthetic inventory data for demos and model evaluation."""

from __future__ import annotations

import argparse
import random
from pathlib import Path

import pandas as pd

from assetmatch.schema import normalize_records


SOURCES = ["Lansweeper", "ServiceNow CMDB", "SCCM", "Snow", "Flexera"]
_DEVICES = [
    ("Dell", "Latitude 5420", "Windows 11 Pro", "Laptop"),
    ("HP", "EliteBook 840 G8", "Windows 10 Enterprise", "Laptop"),
    ("Lenovo", "ThinkPad T14 Gen 2", "Windows 11 Pro", "Laptop"),
    ("Apple", "MacBook Pro 14", "macOS 14", "Laptop"),
    ("Dell", "OptiPlex 7090", "Windows 10 Enterprise", "Desktop"),
    ("Cisco", "Catalyst 9300", "IOS XE", "Network"),
    ("Microsoft", "Surface Laptop 5", "Windows 11 Pro", "Laptop"),
    ("VMware", "Virtual Machine", "Ubuntu 22.04 LTS", "Virtual machine"),
]


def generate_synthetic_inventory(
    asset_count: int = 60,
    seed: int = 17,
) -> pd.DataFrame:
    """Create reproducible records with hidden ground-truth asset IDs."""
    if asset_count < 2:
        raise ValueError("asset_count must be at least 2.")

    rng = random.Random(seed)
    rows: list[dict[str, str]] = []
    for asset_number in range(1, asset_count + 1):
        asset_id = f"SYN-{asset_number:05d}"
        manufacturer, model, operating_system, device_type = _DEVICES[
            (asset_number - 1) % len(_DEVICES)
        ]
        hostname_base = f"{manufacturer[:3]}-{model.split()[0]}-{asset_number:03d}"
        serial = f"DEMO-{asset_number:06d}"
        source_count = rng.randint(2, min(4, len(SOURCES)))
        for source in rng.sample(SOURCES, source_count):
            hostname = hostname_base
            vendor = manufacturer
            model_name = model
            os_name = operating_system
            if source == "ServiceNow CMDB":
                hostname = hostname.lower().replace("-", "_") + ".example.invalid"
                vendor = {
                    "Dell": "Dell Inc.",
                    "HP": "Hewlett Packard",
                    "Lenovo": "Lenovo Group Ltd.",
                }.get(manufacturer, manufacturer)
                model_name = f"{manufacturer} {model}"
                os_name = f"Microsoft {operating_system}" if operating_system.startswith("Windows") else operating_system
            elif source == "SCCM":
                hostname = hostname.lower()
                os_name = f"Microsoft {operating_system}" if operating_system.startswith("Windows") else operating_system
            elif source in {"Snow", "Flexera"}:
                model_name = model.upper() if rng.random() < 0.5 else model

            if rng.random() < 0.08:
                hostname = ""
            if rng.random() < 0.07:
                serial_value = ""
            else:
                serial_value = serial if rng.random() < 0.96 else f"DEMO-X{asset_number:05d}"

            rows.append(
                {
                    "record_id": f"{source[:3].upper()}-{asset_number:05d}",
                    "source": source,
                    "hostname": hostname,
                    "serial_number": serial_value,
                    "manufacturer": vendor,
                    "model": model_name,
                    "operating_system": os_name,
                    "device_type": device_type,
                    "last_seen": f"2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}",
                    "ground_truth_id": asset_id,
                }
            )

    frame = pd.DataFrame(rows)
    normalized = normalize_records(frame.drop(columns=["ground_truth_id"]))
    frame.loc[:, normalized.columns] = normalized
    return frame


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=int, default=60, help="Number of synthetic devices.")
    parser.add_argument("--seed", type=int, default=17, help="Random seed.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data") / "synthetic_inventory.csv",
        help="Destination CSV path.",
    )
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    generate_synthetic_inventory(args.assets, args.seed).to_csv(args.output, index=False)
    print(f"Wrote {args.assets} synthetic assets to {args.output}")


if __name__ == "__main__":
    main()
