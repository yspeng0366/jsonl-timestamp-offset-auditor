"""Tests for parsing module."""
import pytest
from datetime import datetime, timezone
from jsonl_timestamp_offset_auditor.parsing import parse_timestamp, declared_offset_minutes, is_naive

def test_parse_iso_with_offset():
    dt = parse_timestamp("2026-01-02T03:04:05+08:00")
    assert dt is not None
    assert dt.tzinfo is not None
    assert int(dt.utcoffset().total_seconds() // 60) == 480

def test_parse_iso_z_suffix():
    dt = parse_timestamp("2026-01-02T03:04:05Z")
    assert dt is not None
    assert dt.tzinfo is not None
    assert int(dt.utcoffset().total_seconds() // 60) == 0

def test_parse_iso_naive():
    dt = parse_timestamp("2026-01-02T03:04:05")
    assert dt is not None
    assert dt.tzinfo is None

def test_parse_epoch_not_supported():
    # Bare epoch numbers are out of scope (see README): they carry no
    # offset label, and mixed epoch units belong to json-time-unit-audit.
    assert parse_timestamp("1735700000") is None
    assert parse_timestamp("1735700000000") is None

def test_parse_invalid_date():
    assert parse_timestamp("2026-02-30T03:04:05+08:00") is None

def test_parse_invalid_hour():
    assert parse_timestamp("2026-01-02T25:00:00+08:00") is None

def test_declared_offset_invalid():
    assert declared_offset_minutes("2026-01-02T03:04:05+99:99") is None
    assert declared_offset_minutes("2026-01-02T03:04:05+08:60") is None

def test_declared_offset_max_valid():
    assert declared_offset_minutes("2026-01-02T03:04:05+14:00") == 840

def test_parse_invalid_string():
    assert parse_timestamp("not-a-timestamp") is None

def test_declared_offset_positive():
    assert declared_offset_minutes("2026-01-02T03:04:05+08:00") == 480

def test_declared_offset_negative():
    assert declared_offset_minutes("2026-01-02T03:04:05-05:00") == -300

def test_declared_offset_zero():
    assert declared_offset_minutes("2026-01-02T03:04:05Z") == 0

def test_declared_offset_naive():
    assert declared_offset_minutes("2026-01-02T03:04:05") is None

def test_is_naive_true():
    assert is_naive("2026-01-02T03:04:05") is True

def test_is_naive_false():
    assert is_naive("2026-01-02T03:04:05+08:00") is False

def test_is_naive_epoch():
    # A bare number is not a naive ISO timestamp; it is out of scope.
    assert is_naive("1735700000") is False
