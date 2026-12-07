# jsonl-timestamp-offset-auditor
A tiny CLI that audits JSONL logs for timestamps whose timezone‑offset label does not match the instant they actually represent.

## What it detects
The tool scans each line of a JSONL file, extracts the field defined by `timestamp_field`, and determines whether the timestamp is trustworthy. It reports one of the following verdicts:

- **ok** – the timestamp’s offset label matches the instant when compared with an anchor.
- **OFFSET_LABEL_LIES** – the offset label (e.g. `+08:00`) is inconsistent with the actual instant; the label is misleading.
- **NAIVE_TIMESTAMP** – the timestamp lacks any offset information, making verification impossible without an anchor.
- **UNPARSEABLE** – the timestamp string cannot be parsed by the standard library.
- **MISMATCH** – the timestamp differs from the anchor beyond the allowed tolerance.

Detection is based on *cross‑source anchor comparison*: the same logical event appears in another source (the “anchor”) with a known‑correct timestamp. By aligning the two instants, the auditor can tell whether the label is lying.

## How it differs from json-time-unit-audit
`b69ca/json-time-unit-audit` checks for mixed **epoch time units** (seconds vs. milliseconds) inside a JSONL file.  
**jsonl-timestamp-offset-auditor does NOT inspect epoch units**; instead it verifies whether the **timezone offset label itself is lying**, using cross‑source anchors. The two mechanisms address different problems and are complementary.

## Quick start
```bash
# Install the package in editable mode
pip install -e .

# Run the audit on a sample file, expecting a +08:00 offset (480 minutes)
jsonl-audit example.jsonl --expected-offset-minutes 480

# Or drive everything from a config file (see config.example.yaml)
jsonl-audit example.jsonl --config config.example.yaml
```
Exit codes:
- `0` – all timestamps are ok, or only NAIVE_TIMESTAMP / UNPARSEABLE (non‑critical).
- `1` – at least one OFFSET_LABEL_LIES or MISMATCH found.
- `2` – fatal error (e.g., missing config, unreadable file).

## Configuration
The tool can be driven by a config file (`--config config.example.yaml`,
flat `key: value` format, no extra dependency). Explicit CLI flags
(`--field`, `--expected-offset-minutes`, `--tolerance-seconds`,
`--anchors`) override the config file. `config.example.yaml` shows all options.

| Field                    | Meaning |
|--------------------------|---------|
| `timestamp_field`        | Name of the JSON key that holds the timestamp string. |
| `expected_offset_minutes`| Desired offset in minutes (e.g. `480` for `+08:00`). |
| `tolerance_seconds`     | Maximum allowed difference between a timestamp and its anchor. |
| `anchors_file`          | Path to a JSON file mapping event IDs to anchor timestamps. |

## How anchor checking works
1. **Parse both instants** – The auditor parses the log timestamp (respecting its offset label) and the corresponding anchor timestamp (assumed correct).
2. **Compare the instants** – If the absolute difference is ≤ `tolerance_seconds`, the log entry is considered *OK*.
3. **Re‑interpret with anchor’s offset** – The log’s raw datetime value is re‑parsed *without* its original offset, then the anchor’s offset is applied. A second comparison determines whether the original offset label was lying, yielding `OFFSET_LABEL_LIES` when the re‑interpreted instant matches the anchor but the original did not.

## Example output
```
File: synthetic.log.jsonl
1️⃣ 2026-01-02T03:04:05+08:00  →  OFFSET_LABEL_LIES (expected +08:00, actual instant is UTC)
✅ 2026-01-02T11:04:05+08:00  →  ok
⚠️ 2026-01-02T15:04:05        →  NAIVE_TIMESTAMP (no offset)
❌ 2026-01-02T99:99:99+08:00 →  UNPARSEABLE
```

## Limitations
- **Anchor quality decides everything** – If anchors are inaccurate or missing, the audit cannot certify timestamps.
- **Bare epoch numbers are out of scope** – a bare number like `1735700000` carries no offset label to check, so it is reported UNPARSEABLE; mixed epoch units (seconds vs milliseconds) are `json-time-unit-audit`'s job, not this tool's.
- **Naive timestamps cannot be judged** without an anchor providing the true offset.
- This is a **shell‑level project**: core detection is intentionally minimal, intended to be extended (e.g., richer source correlation, batch processing).

## Contributing
Contributions are welcome! Fork the repository, make your improvements (tests, features, docs), and submit a pull request. Please follow the existing code style and ensure the test suite passes.

## License
MIT License (see `LICENSE` file).
