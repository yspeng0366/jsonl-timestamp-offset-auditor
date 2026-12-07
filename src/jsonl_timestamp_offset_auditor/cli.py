"""Command line interface for the auditor."""

import argparse
import json
import sys
from .report import audit_file, format_report

# Verdicts that make the audit fail (exit code 1).
FAIL_VERDICTS = {"OFFSET_LABEL_LIES", "MISMATCH"}


def load_flat_config(path):
    """Load a flat `key: value` YAML subset (no PyYAML needed).

    Only the scalar keys used by this tool are read: timestamp_field,
    expected_offset_minutes, tolerance_seconds, anchors_file. Lines
    starting with '#' and blank lines are ignored.
    """
    config = {}
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#") or ":" not in line:
                continue
            key, _, val = line.partition(":")
            val = val.split("#", 1)[0].strip()
            if key.strip() in (
                "expected_offset_minutes",
                "tolerance_seconds",
            ):
                try:
                    config[key.strip()] = int(val)
                except ValueError:
                    raise ValueError(f"config {key.strip()} must be an integer")
            else:
                config[key.strip()] = val
    return config


def main():
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        description="Audit JSONL files for timestamp offset issues."
    )
    parser.add_argument("file", help="Path to the JSONL file")
    parser.add_argument("--field", default=None, help="Field name containing timestamps")
    parser.add_argument(
        "--expected-offset-minutes",
        type=int,
        default=None,
        help="Expected offset in minutes",
    )
    parser.add_argument(
        "--tolerance-seconds",
        type=int,
        default=None,
        help="Max allowed difference between a timestamp and its anchor",
    )
    parser.add_argument("--anchors", default=None, help="Path to JSON file with anchors")
    parser.add_argument("--config", default=None, help="Path to config file (see config.example.yaml)")
    parser.add_argument(
        "--format", choices=["text", "json"], default="text", help="Output format"
    )
    args = parser.parse_args()

    # Config file first; explicit flags override it.
    field = args.field or "timestamp"
    expected_offset = args.expected_offset_minutes
    tolerance = args.tolerance_seconds if args.tolerance_seconds is not None else 60
    anchors_path = args.anchors
    if args.config:
        try:
            cfg = load_flat_config(args.config)
        except (OSError, ValueError) as e:
            print(f"Error loading config: {e}", file=sys.stderr)
            return 2
        field = args.field or cfg.get("timestamp_field", field)
        if expected_offset is None:
            expected_offset = cfg.get("expected_offset_minutes")
        if args.tolerance_seconds is None:
            tolerance = cfg.get("tolerance_seconds", tolerance)
        anchors_path = anchors_path or cfg.get("anchors_file")

    anchors = None
    if anchors_path:
        try:
            with open(anchors_path, "r", encoding="utf-8") as f:
                anchors = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            print(f"Error loading anchors: {e}", file=sys.stderr)
            return 2

    report = audit_file(
        args.file,
        timestamp_field=field,
        expected_offset_minutes=expected_offset,
        anchors=anchors,
        tolerance_seconds=tolerance,
    )
    if "error" in report:
        print(f"Error: {report['error']}", file=sys.stderr)
        return 2

    print(format_report(report, fmt=args.format))
    summary = report.get("summary", {})
    if any(summary.get(v, 0) > 0 for v in FAIL_VERDICTS):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
