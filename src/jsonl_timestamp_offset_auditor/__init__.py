"""jsonl-timestamp-offset-auditor package."""

from .parsing import parse_timestamp, declared_offset_minutes, is_naive
from .offset_check import check_offset_label, cross_source_anchor_check, audit_record
from .report import audit_file, format_report
from .offset_check import AuditFinding

__version__ = "0.1.0"

__all__ = [
    "parse_timestamp",
    "declared_offset_minutes",
    "is_naive",
    "check_offset_label",
    "cross_source_anchor_check",
    "audit_record",
    "audit_file",
    "format_report",
    "AuditFinding",
    "__version__",
]
