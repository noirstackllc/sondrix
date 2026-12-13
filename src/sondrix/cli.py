"""Command-line interface for sondrix."""
import argparse
import json

from .algorithm import ALGORITHM_VERSION
from .io import process_csv
from .models import SondeParameters


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="sondrix",
        description="Vibrating-wire sonde post-processing for merged flight data.")
    parser.add_argument("--version", action="version", version=ALGORITHM_VERSION)
    sub = parser.add_subparsers(dest="command", required=True)

    process = sub.add_parser("process", help="process one merged flight CSV")
    process.add_argument("--input", required=True)
    process.add_argument("--output", required=True)
    process.add_argument("--median-diameter-um", type=float, default=25.0)
    process.add_argument("--gel-wire-um", type=float, default=710.0)
    process.add_argument("--slwc-wire-um", type=float, default=610.0)
    process.add_argument("--base-wire-um", type=float, default=330.0)
    process.add_argument("--efficiency-rise-rate", choices=["middle", "newest"], default="middle")
    process.add_argument("--min-average-rise-rate", type=float, default=1.0)
    process.add_argument("--force", action="store_true", help="overwrite an existing output")
    process.add_argument("--no-manifest", action="store_true", help="do not write the manifest")
    process.add_argument("--manifest", default=None, help="manifest output path")

    args = parser.parse_args(argv)
    if args.command == "process":
        params = SondeParameters(
            median_volume_diameter_um=args.median_diameter_um,
            gel_wire_diameter_um=args.gel_wire_um,
            slwc_wire_diameter_um=args.slwc_wire_um,
            base_wire_diameter_um=args.base_wire_um,
            efficiency_rise_rate=args.efficiency_rise_rate,
            min_average_rise_rate=args.min_average_rise_rate,
        )
        manifest = process_csv(
            args.input, args.output, params,
            force=args.force,
            write_manifest=not args.no_manifest,
            manifest_path=args.manifest,
        )
        print(json.dumps(manifest.to_dict(), ensure_ascii=False, indent=2))
        return 0
    return 1
