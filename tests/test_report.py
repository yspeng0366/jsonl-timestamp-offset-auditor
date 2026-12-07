"""Tests for report module."""
import pytest
import json
from jsonl_timestamp_offset_auditor.report import audit_file, format_report

def test_audit_file_basic(tmp_path):
    f = tmp_path / "test.jsonl"
    f.write_text('{"timestamp": "2026-01-02T03:04:05+08:00"}\n')
    rep = audit_file(str(f))
    assert rep["total_lines"] == 1
    assert rep["parsed"] == 1

def test_audit_file_malformed(tmp_path):
    f = tmp_path / "test.jsonl"
    f.write_text('{"timestamp": "2026-01-02T03:04:05+08:00"}\nnot-json\n')
    rep = audit_file(str(f))
    assert rep["summary"]["malformed_lines"] == 1

def test_audit_file_blank(tmp_path):
    f = tmp_path / "test.jsonl"
    f.write_text('{"timestamp": "2026-01-02T03:04:05+08:00"}\n\n')
    rep = audit_file(str(f))
    assert rep["summary"]["blank_lines_skipped"] == 1

def test_audit_file_tolerance(tmp_path):
    f = tmp_path / "test.jsonl"
    f.write_text('{"timestamp": "2026-01-02T03:04:05+08:00", "event_id": "e1"}\n')
    anchors = {"e1": "2026-01-02T03:05:06+08:00"}
    rep = audit_file(str(f), anchors=anchors, tolerance_seconds=60)
    assert rep["summary"].get("MISMATCH") == 1
    rep2 = audit_file(str(f), anchors=anchors, tolerance_seconds=120)
    assert rep2["summary"].get("ok") == 1

def test_format_report_json():
    rep = {"file": "test", "total_lines": 1, "parsed": 1, "findings": [], "summary": {}, "generated_at_utc": "now"}
    s = format_report(rep, fmt="json")
    data = json.loads(s)
    assert data["file"] == "test"

def test_format_report_text():
    rep = {"file": "test", "total_lines": 1, "parsed": 1, "findings": [], "summary": {}, "generated_at_utc": "now"}
    s = format_report(rep, fmt="text")
    assert "Audit Report" in s
