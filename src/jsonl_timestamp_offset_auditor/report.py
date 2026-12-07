"""File auditing and reporting functions."""

import json
from datetime import datetime, timezone
from .offset_check import audit_record

def audit_file(path, timestamp_field="timestamp", expected_offset_minutes=None, anchors=None, tolerance_seconds=60) -> dict:
    """Audit a JSONL file and return a report dictionary."""
    report = {
        "file": path,
        "total_lines": 0,
        "parsed": 0,
        "findings": [],
        "summary": {},
        "generated_at_utc": datetime.now(timezone.utc).isoformat()
    }
    
    verdict_counts = {}
    malformed_count = 0
    skipped_blank = 0
    
    try:
        with open(path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                if line.strip() == "":
                    skipped_blank += 1
                    continue
                    
                report["total_lines"] += 1 # Count non-empty lines as total processed? 
                # Prompt: "total_lines" usually means lines in file. 
                # "skip blank lines". "Counted under summary[malformed_lines]" for bad JSON.
                # Let's increment total_lines for every non-blank line attempt.
                
                try:
                    record = json.loads(line)
                    if not isinstance(record, dict):
                        raise ValueError("JSON line is not an object")
                        
                    report["parsed"] += 1
                    
                    findings = audit_record(
                        record,
                        timestamp_field=timestamp_field,
                        expected_offset_minutes=expected_offset_minutes,
                        anchors=anchors,
                        tolerance_seconds=tolerance_seconds,
                    )
                    
                    for f in findings:
                        f["line"] = line_num
                        report["findings"].append(f)
                        
                        v = f.get("verdict")
                        if v:
                            verdict_counts[v] = verdict_counts.get(v, 0) + 1
                        
                except json.JSONDecodeError:
                    malformed_count += 1
                except Exception:
                    malformed_count += 1
                    
    except FileNotFoundError:
        report["status"] = "FILE_NOT_FOUND"
        report["error"] = f"File not found: {path}"
        return report
    except Exception as e:
        report["status"] = "ERROR"
        report["error"] = str(e)
        return report
        
    report["summary"] = {
        "malformed_lines": malformed_count,
        "blank_lines_skipped": skipped_blank,
        **verdict_counts
    }
    
    return report

def format_report(report: dict, fmt: str = "text") -> str:
    """Format the report into text or JSON string."""
    if fmt == "json":
        return json.dumps(report, indent=2, ensure_ascii=False)
        
    # Text Format
    lines = []
    lines.append(f"Audit Report: {report.get('file', 'Unknown')}")
    lines.append(f"Generated at: {report.get('generated_at_utc', 'N/A')}")
    lines.append("-" * 40)
    
    if "error" in report:
        lines.append(f"ERROR: {report['error']}")
        return "\n".join(lines)
        
    total = report.get("total_lines", 0)
    parsed = report.get("parsed", 0)
    malformed = report.get("summary", {}).get("malformed_lines", 0)
    
    lines.append(f"Total Non-Blank Lines: {total}")
    lines.append(f"Parsed Records: {parsed}")
    lines.append(f"Malformed Lines: {malformed}")
    lines.append("-" * 40)
    lines.append("Summary of Verdicts:")
    
    summary = report.get("summary", {})
    for key, val in summary.items():
        if key != "malformed_lines" and key != "blank_lines_skipped":
            lines.append(f"  {key}: {val}")
            
    lines.append("-" * 40)
    lines.append("Findings:")
    
    findings = report.get("findings", [])
    if not findings:
        lines.append("  No findings.")
    else:
        for f in findings:
            line_num = f.get("line", "?")
            field = f.get("field", "?")
            verdict = f.get("verdict", "?")
            detail = f.get("detail", "")
            value = f.get("value", "")
            lines.append(f"Line {line_num} [Field: {field}]: {verdict}")
            lines.append(f"  Value: {value}")
            lines.append(f"  Detail: {detail}")
            
    return "\n".join(lines)
