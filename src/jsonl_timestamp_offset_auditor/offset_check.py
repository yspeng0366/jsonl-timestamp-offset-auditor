"""Logic for checking offset labels and cross-source anchors."""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from .parsing import declared_offset_minutes, is_naive, parse_timestamp

AuditFinding = Dict[str, Any]


def check_offset_label(
    value: str, expected_offset_minutes: int, tolerance_minutes: int = 1
) -> dict:
    """Check whether the declared offset label matches the expected offset."""
    result = {
        "value": value,
        "declared_offset_minutes": None,
        "expected_offset_minutes": expected_offset_minutes,
        "verdict": "UNPARSEABLE",
        "delta_minutes": None,
    }
    if not isinstance(value, str):
        return result
    dm = declared_offset_minutes(value)
    result["declared_offset_minutes"] = dm
    if dm is None:
        result["verdict"] = (
            "NAIVE_TIMESTAMP" if is_naive(value) else "UNPARSEABLE"
        )
        return result
    dt = parse_timestamp(value)
    if dt is None or dt.tzinfo is None:
        result["verdict"] = "UNPARSEABLE"
        return result
    delta = dm - expected_offset_minutes
    result["delta_minutes"] = delta
    result["verdict"] = (
        "ok" if abs(delta) <= tolerance_minutes else "OFFSET_LABEL_LIES"
    )
    return result


def cross_source_anchor_check(
    value: str, anchor_value: str, tolerance_seconds: int = 60
) -> dict:
    """Compare a timestamp against a trusted anchor for the same event.

    Verdicts: "ok" (same instant within tolerance), "OFFSET_LABEL_LIES"
    (the instants differ, but re-interpreting the value's wall-clock time
    under the anchor's offset makes them agree — the label lied),
    "MISMATCH" (they differ and no re-interpretation explains it),
    "NAIVE_TIMESTAMP" (value or anchor carries no offset label),
    "UNPARSEABLE" (either side cannot be parsed).
    """
    result = {
        "value": value,
        "anchor_value": anchor_value,
        "verdict": "UNPARSEABLE",
        "delta_seconds": None,
    }
    v_dt = parse_timestamp(value)
    a_dt = parse_timestamp(anchor_value)
    if v_dt is None or a_dt is None:
        return result
    if is_naive(value) or is_naive(anchor_value):
        result["verdict"] = "NAIVE_TIMESTAMP"
        return result
    direct_delta = abs((v_dt - a_dt).total_seconds())
    result["delta_seconds"] = direct_delta
    if direct_delta <= tolerance_seconds:
        result["verdict"] = "ok"
        return result
    # Direct mismatch: strip the value's offset label and re-attach the
    # anchor's offset to the same wall-clock time, then compare again.
    a_dm = declared_offset_minutes(anchor_value)
    if a_dm is None:
        result["verdict"] = "MISMATCH"
        return result
    naive_local = v_dt.replace(tzinfo=None)
    anchor_tz = timezone(timedelta(minutes=a_dm))
    reconstructed = naive_local.replace(tzinfo=anchor_tz)
    if abs((reconstructed - a_dt).total_seconds()) <= tolerance_seconds:
        result["verdict"] = "OFFSET_LABEL_LIES"
    else:
        result["verdict"] = "MISMATCH"
    return result


def audit_record(
    record: dict,
    timestamp_field: str = "timestamp",
    expected_offset_minutes: Optional[int] = None,
    anchors: Optional[dict] = None,
    tolerance_seconds: int = 60,
) -> List[dict]:
    """Audit a single record and return a list of findings."""
    findings: List[dict] = []
    ts_val = record.get(timestamp_field)
    if ts_val is None:
        findings.append(
            {
                "line": None,
                "field": timestamp_field,
                "value": None,
                "verdict": "MISSING_FIELD",
                "detail": f"Field '{timestamp_field}' is missing",
            }
        )
        return findings
    if not isinstance(ts_val, str):
        findings.append(
            {
                "line": None,
                "field": timestamp_field,
                "value": str(ts_val),
                "verdict": "INVALID_TYPE",
                "detail": f"Expected string, got {type(ts_val).__name__}",
            }
        )
        return findings
    anchor_val = None
    if anchors:
        event_id = record.get("event_id")
        if event_id is not None:
            anchor_val = anchors.get(event_id)
    if anchor_val is not None:
        res = cross_source_anchor_check(
            ts_val, anchor_val, tolerance_seconds=tolerance_seconds
        )
        verdict, detail = res["verdict"], f"Anchor check: {res['verdict']}"
    elif expected_offset_minutes is not None:
        res = check_offset_label(ts_val, expected_offset_minutes)
        verdict, detail = res["verdict"], f"Offset check: {res['verdict']}"
    else:
        dt = parse_timestamp(ts_val)
        if dt is None:
            verdict, detail = "UNPARSEABLE", "Cannot parse timestamp"
        elif is_naive(ts_val):
            verdict, detail = "NAIVE_TIMESTAMP", "Timestamp is naive"
        else:
            verdict, detail = "ok", "Parsed successfully"
    findings.append(
        {
            "line": None,
            "field": timestamp_field,
            "value": ts_val,
            "verdict": verdict,
            "detail": detail,
        }
    )
    return findings
