#!/usr/bin/env python3
"""
Virtual Sensor Interface Validator & Normalizer
Swynex Technologies - Embedded Systems Internship (Curriculum V2 / Task 01: Define Interfaces)
Author: Gowtham S
"""

import csv
import json
import sys
import os
from datetime import datetime
from typing import List, Dict, Any, Tuple

# Virtual Sensor Interface Specification Constants
REQUIRED_FIELDS = ["sample_id", "timestamp", "sensor", "value", "threshold", "status"]

SENSOR_SPECS = {
    "voltage": {
        "unit": "V",
        "unit_name": "Volts",
        "min": 0.0,
        "max": 100.0,
        "resolution": 1.0,
        "sampling_rate_hz": 1 / 3600  # 1 sample per hour in practice dataset
    },
    "current": {
        "unit": "mA",
        "unit_name": "Milliamperes",
        "min": 0.0,
        "max": 100.0,
        "resolution": 1.0,
        "sampling_rate_hz": 1 / 3600
    },
    "temperature": {
        "unit": "°C",
        "unit_name": "Degrees Celsius",
        "min": -40.0,
        "max": 125.0,
        "resolution": 1.0,
        "sampling_rate_hz": 1 / 3600
    }
}

ALLOWED_STATUSES = {"open", "pending", "closed"}


def validate_iso8601(ts: str) -> bool:
    if not ts or not isinstance(ts, str):
        return False
    try:
        if ts.endswith("Z"):
            datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")
        else:
            datetime.fromisoformat(ts)
        return True
    except ValueError:
        return False


def validate_record(record: Dict[str, Any], row_num: int) -> Tuple[bool, List[str], Dict[str, Any]]:
    errors = []
    
    # 1. Check required keys and non-empty values (do not silently replace missing values)
    for field in REQUIRED_FIELDS:
        if field not in record or record[field] is None or str(record[field]).strip() == "":
            errors.append(f"Row {row_num}: Missing or empty required field '{field}'.")
    
    if errors:
        return False, errors, {}

    sample_id = str(record["sample_id"]).strip()
    timestamp = str(record["timestamp"]).strip()
    sensor = str(record["sensor"]).strip().lower()
    status = str(record["status"]).strip().lower()

    # 2. Validate sample_id format
    if not sample_id.startswith("SAMPLE-") or len(sample_id) != 11 or not sample_id[7:].isdigit():
        errors.append(f"Row {row_num} ({sample_id}): Invalid sample_id format (expected SAMPLE-XXXX).")

    # 3. Validate timestamp ISO-8601 UTC
    if not validate_iso8601(timestamp):
        errors.append(f"Row {row_num} ({sample_id}): Invalid ISO-8601 timestamp '{timestamp}'.")

    # 4. Validate sensor type
    if sensor not in SENSOR_SPECS:
        errors.append(f"Row {row_num} ({sample_id}): Unsupported sensor '{sensor}'. Allowed: {list(SENSOR_SPECS.keys())}.")

    # 5. Validate numeric value and threshold
    try:
        val = float(record["value"])
    except (ValueError, TypeError):
        errors.append(f"Row {row_num} ({sample_id}): Non-numeric value '{record['value']}'.")
        val = None

    try:
        thresh = float(record["threshold"])
    except (ValueError, TypeError):
        errors.append(f"Row {row_num} ({sample_id}): Non-numeric threshold '{record['threshold']}'.")
        thresh = None

    # 6. Range constraint check against virtual sensor interface bounds
    if sensor in SENSOR_SPECS and val is not None:
        spec = SENSOR_SPECS[sensor]
        if val < spec["min"] or val > spec["max"]:
            errors.append(
                f"Row {row_num} ({sample_id}): Sensor '{sensor}' value {val} {spec['unit']} violates interface range [{spec['min']}, {spec['max']}] {spec['unit']}."
            )

    if sensor in SENSOR_SPECS and thresh is not None:
        spec = SENSOR_SPECS[sensor]
        if thresh < spec["min"] or thresh > spec["max"]:
            errors.append(
                f"Row {row_num} ({sample_id}): Sensor '{sensor}' threshold {thresh} {spec['unit']} violates interface range [{spec['min']}, {spec['max']}] {spec['unit']}."
            )

    # 7. Validate status enum
    if status not in ALLOWED_STATUSES:
        errors.append(f"Row {row_num} ({sample_id}): Invalid status '{status}'. Allowed: {sorted(ALLOWED_STATUSES)}.")

    if errors:
        return False, errors, {}

    spec = SENSOR_SPECS[sensor]
    threshold_exceeded = val > thresh
    enriched = {
        "sample_id": sample_id,
        "timestamp": timestamp,
        "sensor": sensor,
        "value": int(val) if val.is_integer() else val,
        "unit": spec["unit"],
        "threshold": int(thresh) if thresh.is_integer() else thresh,
        "threshold_unit": spec["unit"],
        "threshold_exceeded": threshold_exceeded,
        "status": status,
        "interface_validation": "PASS"
    }
    return True, [], enriched


def process_csv(input_path: str, output_csv_path: str = None, output_json_path: str = None) -> Dict[str, Any]:
    if not os.path.exists(input_path):
        return {"status": "ERROR", "total_records": 0, "valid_records": 0, "invalid_records": 0, "errors": [f"File not found: {input_path}"]}

    with open(input_path, mode="r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            return {"status": "ERROR", "total_records": 0, "valid_records": 0, "invalid_records": 0, "errors": ["Empty CSV file: no header or records found."]}
        
        missing_cols = [c for c in REQUIRED_FIELDS if c not in reader.fieldnames]
        if missing_cols:
            return {"status": "ERROR", "total_records": 0, "valid_records": 0, "invalid_records": 0, "errors": [f"Missing required columns: {missing_cols}"]}

        rows = list(reader)

    if len(rows) == 0:
        return {"status": "ERROR", "total_records": 0, "valid_records": 0, "invalid_records": 0, "errors": ["Empty dataset: 0 data records present."]}

    valid_outputs = []
    all_errors = []

    for idx, row in enumerate(rows, start=1):
        is_valid, errs, enriched = validate_record(row, idx)
        if is_valid:
            valid_outputs.append(enriched)
        else:
            all_errors.extend(errs)

    status = "PASS" if len(all_errors) == 0 else "FAIL"

    if status == "PASS" and output_csv_path:
        fieldnames = [
            "sample_id", "timestamp", "sensor", "value", "unit",
            "threshold", "threshold_unit", "threshold_exceeded",
            "status", "interface_validation"
        ]
        with open(output_csv_path, mode="w", encoding="utf-8", newline="") as out_f:
            writer = csv.DictWriter(out_f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(valid_outputs)

    if status == "PASS" and output_json_path:
        payload = {
            "interface_version": "1.0.0",
            "data_classification": "SYNTHETIC_PRACTICE_DATA",
            "source_file": os.path.basename(input_path),
            "record_count": len(valid_outputs),
            "records": valid_outputs
        }
        with open(output_json_path, mode="w", encoding="utf-8") as jf:
            json.dump(payload, jf, indent=2)

    return {
        "status": status,
        "total_records": len(rows),
        "valid_records": len(valid_outputs),
        "invalid_records": len(rows) - len(valid_outputs),
        "errors": all_errors
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 sensor_interface_validator.py <input.csv> [output.csv] [output.json]")
        sys.exit(1)
    in_file = sys.argv[1]
    out_csv = sys.argv[2] if len(sys.argv) > 2 else None
    out_json = sys.argv[3] if len(sys.argv) > 3 else None
    res = process_csv(in_file, out_csv, out_json)
    print(json.dumps(res, indent=2))
    sys.exit(0 if res["status"] == "PASS" else 2)
