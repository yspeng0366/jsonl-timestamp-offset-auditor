"""Tests for offset checking module."""
import pytest
from jsonl_timestamp_offset_auditor.offset_check import check_offset_label, cross_source_anchor_check, audit_record

def test_check_offset_ok():
    res = check_offset_label("2026-01-02T03:04:05+08:00", 480)
    assert res["verdict"] == "ok"
    assert res["delta_minutes"] == 0

def test_check_offset_lies():
    res = check_offset_label("2026-01-02T03:04:05+08:00", 0)
    assert res["verdict"] == "OFFSET_LABEL_LIES"
    assert res["delta_minutes"] == 480

def test_check_offset_naive():
    res = check_offset_label("2026-01-02T03:04:05", 0)
    assert res["verdict"] == "NAIVE_TIMESTAMP"

def test_cross_source_anchor_consistent():
    # Same instant, same offset
    val = "2026-01-02T03:04:05+08:00"
    anc = "2026-01-02T03:04:05+08:00"
    res = cross_source_anchor_check(val, anc)
    assert res["verdict"] == "ok"

def test_cross_source_anchor_tolerance_boundary():
    # Exactly at tolerance -> ok; one second over -> MISMATCH (no
    # re-interpretation can explain a 61s gap for a 60s tolerance).
    val = "2026-01-02T03:04:05+08:00"
    assert cross_source_anchor_check(val, "2026-01-02T03:05:05+08:00", tolerance_seconds=60)["verdict"] == "ok"
    assert cross_source_anchor_check(val, "2026-01-02T03:05:06+08:00", tolerance_seconds=60)["verdict"] == "MISMATCH"

def test_cross_source_anchor_naive_value():
    res = cross_source_anchor_check("2026-01-02T03:04:05", "2026-01-02T03:04:05Z")
    assert res["verdict"] == "NAIVE_TIMESTAMP"

def test_cross_source_anchor_naive_anchor():
    res = cross_source_anchor_check("2026-01-02T03:04:05+08:00", "2026-01-02T03:04:05")
    assert res["verdict"] == "NAIVE_TIMESTAMP"

def test_check_offset_invalid_offset():
    res = check_offset_label("2026-01-02T03:04:05+99:99", 480)
    assert res["verdict"] == "UNPARSEABLE"

def test_cross_source_anchor_lies():
    # Value claims +08:00, but anchor says it's actually UTC (03:04:05Z)
    # If value is parsed as 11:04 UTC, and anchor is 03:04 UTC, they differ by 8 hours.
    # If we reinterpret value's local time (03:04) with anchor's offset (Z/0), we get 03:04 UTC. Match.
    val = "2026-01-02T03:04:05+08:00"
    anc = "2026-01-02T03:04:05Z"
    res = cross_source_anchor_check(val, anc)
    assert res["verdict"] == "OFFSET_LABEL_LIES"

def test_cross_source_anchor_mismatch():
    # Value 03:04+08:00 (11:04Z). Anchor 10:00Z.
    # Reinterpret: 03:04Z. Diff from 10:00Z is 7h. Mismatch.
    val = "2026-01-02T03:04:05+08:00"
    anc = "2026-01-02T10:00:00Z"
    res = cross_source_anchor_check(val, anc)
    assert res["verdict"] == "MISMATCH"

def test_cross_source_anchor_unparseable():
    res = cross_source_anchor_check("bad", "2026-01-02T03:04:05Z")
    assert res["verdict"] == "UNPARSEABLE"

def test_audit_record_missing_field():
    rec = {}
    findings = audit_record(rec)
    assert len(findings) == 1
    assert findings[0]["verdict"] == "MISSING_FIELD"

def test_audit_record_anchor_lies():
    rec = {"timestamp": "2026-01-02T03:04:05+08:00", "event_id": "e1"}
    anchors = {"e1": "2026-01-02T03:04:05Z"}
    findings = audit_record(rec, anchors=anchors)
    assert len(findings) == 1
    assert findings[0]["verdict"] == "OFFSET_LABEL_LIES"

def test_audit_record_naive():
    rec = {"timestamp": "2026-01-02T03:04:05"}
    findings = audit_record(rec)
    assert findings[0]["verdict"] == "NAIVE_TIMESTAMP"
