"""Tests for CLI module."""
import pytest
import json
import sys
from unittest.mock import patch
from jsonl_timestamp_offset_auditor.cli import main

def test_cli_exit_0(tmp_path):
    f = tmp_path / "ok.jsonl"
    f.write_text('{"timestamp": "2026-01-02T03:04:05Z"}\n')
    with patch.object(sys, 'argv', ['prog', str(f)]):
        result = main()
    assert result == 0

def test_cli_exit_1(tmp_path):
    f = tmp_path / "bad.jsonl"
    f.write_text('{"timestamp": "2026-01-02T03:04:05+08:00", "event_id": "e1"}\n')
    a = tmp_path / "anchors.json"
    a.write_text('{"e1": "2026-01-02T03:04:05Z"}')
    with patch.object(sys, 'argv', ['prog', str(f), '--anchors', str(a)]):
        result = main()
    assert result == 1

def test_cli_exit_1_mismatch(tmp_path):
    f = tmp_path / "bad.jsonl"
    f.write_text('{"timestamp": "2026-01-02T03:04:05+08:00", "event_id": "e1"}\n')
    a = tmp_path / "anchors.json"
    a.write_text('{"e1": "2026-01-02T10:00:00Z"}')
    with patch.object(sys, 'argv', ['prog', str(f), '--anchors', str(a)]):
        result = main()
    assert result == 1

def test_cli_config_file(tmp_path):
    f = tmp_path / "bad.jsonl"
    f.write_text('{"timestamp": "2026-01-02T03:04:05+08:00"}\n')
    cfg = tmp_path / "config.yaml"
    cfg.write_text("timestamp_field: timestamp\nexpected_offset_minutes: 0  # example value only\ntolerance_seconds: 60  # example value only\n")
    with patch.object(sys, 'argv', ['prog', str(f), '--config', str(cfg)]):
        result = main()
    assert result == 1

def test_cli_tolerance_flag(tmp_path):
    # 61s gap vs anchor: default tolerance 60 -> MISMATCH (exit 1);
    # --tolerance-seconds 120 -> ok (exit 0).
    f = tmp_path / "t.jsonl"
    f.write_text('{"timestamp": "2026-01-02T03:04:05+08:00", "event_id": "e1"}\n')
    a = tmp_path / "anchors.json"
    a.write_text('{"e1": "2026-01-02T03:05:06+08:00"}')
    with patch.object(sys, 'argv', ['prog', str(f), '--anchors', str(a)]):
        assert main() == 1
    with patch.object(sys, 'argv', ['prog', str(f), '--anchors', str(a), '--tolerance-seconds', '120']):
        assert main() == 0

def test_cli_config_anchors_file(tmp_path):
    # anchors_file from the config file must actually be loaded and used.
    f = tmp_path / "bad.jsonl"
    f.write_text('{"timestamp": "2026-01-02T03:04:05+08:00", "event_id": "e1"}\n')
    a = tmp_path / "anchors.json"
    a.write_text('{"e1": "2026-01-02T03:04:05Z"}')
    cfg = tmp_path / "config.yaml"
    cfg.write_text(f"timestamp_field: timestamp\nanchors_file: {a}\n")
    with patch.object(sys, 'argv', ['prog', str(f), '--config', str(cfg)]):
        assert main() == 1

def test_cli_flags_override_config(tmp_path):
    # Config says expected offset 0 and anchors that would fail;
    # explicit flags must win: --expected-offset-minutes 480 and
    # --anchors pointing at matching anchors -> exit 0.
    f = tmp_path / "ok.jsonl"
    f.write_text('{"timestamp": "2026-01-02T03:04:05+08:00", "event_id": "e1"}\n')
    bad_a = tmp_path / "bad_anchors.json"
    bad_a.write_text('{"e1": "2026-01-02T03:04:05Z"}')
    good_a = tmp_path / "good_anchors.json"
    good_a.write_text('{"e1": "2026-01-02T03:04:05+08:00"}')
    cfg = tmp_path / "config.yaml"
    cfg.write_text(f"timestamp_field: timestamp\nexpected_offset_minutes: 0  # example value only\ntolerance_seconds: 60  # example value only\nanchors_file: {bad_a}\n")
    with patch.object(sys, 'argv', ['prog', str(f), '--config', str(cfg),
                                     '--expected-offset-minutes', '480',
                                     '--anchors', str(good_a)]):
        assert main() == 0

def test_cli_field_flag_overrides_config(tmp_path):
    # Config names the wrong field; --field must override it.
    f = tmp_path / "ok.jsonl"
    f.write_text('{"ts": "2026-01-02T03:04:05+08:00"}\n')
    cfg = tmp_path / "config.yaml"
    cfg.write_text("timestamp_field: timestamp\nexpected_offset_minutes: 0  # example value only\n")
    with patch.object(sys, 'argv', ['prog', str(f), '--config', str(cfg)]):
        assert main() == 0  # no 'timestamp' field -> MISSING_FIELD, not a fail verdict
    with patch.object(sys, 'argv', ['prog', str(f), '--config', str(cfg), '--field', 'ts']):
        assert main() == 1  # field found, label +08:00 vs expected 0 -> lies

def test_cli_exit_2_missing_file():
    with patch.object(sys, 'argv', ['prog', 'non_existent_file.jsonl']):
        result = main()
    assert result == 2
