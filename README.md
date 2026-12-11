# Swynex Embedded Systems Internship — Task 01: Define Interfaces

**Student Name:** Gowtham S  
**Track:** Embedded Systems Internship (Curriculum V2 / Task 01)  
**Deliverable:** Virtual Sensor Interface Specification, Validator Implementation, Input-to-Output Workflow, and Validation Evidence  

---

## 1. Repository / Package Structure

```text
swynex-embedded-task01-define-interfaces/
├── README.md                              # Project documentation, workflow, assumptions, and limitations
├── INTERFACE_SPEC.md                      # Formal virtual sensor interface & engineering unit specification
├── validation-results.csv                 # Completed test validation matrix (T01, T02, T03)
├── src/
│   └── sensor_interface_validator.py      # Reproducible Python 3 interface validator & normalizer
├── input/                                 # Unmodified original practice inputs (synthetic)
│   ├── practice-data.csv                  # Supplied 24-record practice input
│   ├── data-dictionary.csv                # Supplied field definitions
│   ├── mock-input.json                    # Supplied JSON equivalent of practice data
│   └── validation-template.csv            # Supplied validation template
├── test-inputs/                           # Clearly labeled synthetic edge-case & fault test files
│   ├── test-empty-records.csv             # Synthetic empty-record test (T02-A)
│   ├── test-missing-values.csv            # Synthetic missing-field test (T02-B)
│   └── test-constraint-violation.csv      # Synthetic range/enum violation test (T03)
├── output/                                # Generated interface-compliant outputs from T01
│   ├── validated-sensor-output.csv        # Normalized CSV output with physical units & breach flags
│   └── validated-sensor-output.json       # Structured JSON output with interface metadata
└── evidence/
    └── validation-test-log.txt            # Verbatim CLI execution logs for T01, T02, and T03
```

---

## 2. Tools & Environment Setup

* **Language & Runtime:** Python 3 (`python3`, standard library modules only: `csv`, `json`, `datetime`, `os`, `sys`, `typing` — zero external third-party dependencies required).
* **Environment:** Local isolated sandbox workspace; synthetic inputs only; no network calls, credentials, or production endpoints.

---

## 3. Original-to-Output Workflow

1. **Baseline Inspection & Assumption Recording:**
   * Inspected `input/practice-data.csv` (24 records, 6 fields: `sample_id`, `timestamp`, `sensor`, `value`, `threshold`, `status`), `input/data-dictionary.csv`, and `input/mock-input.json`.
   * Confirmed `practice-data.csv` and `mock-input.json` represent the same 24 synthetic hourly samples (`SAMPLE-0001` through `SAMPLE-0024`) across three virtual sensor channels (`voltage`, `current`, `temperature`).
2. **Interface & Physical Unit Specification (`INTERFACE_SPEC.md`):**
   * Assigned unambiguous engineering units (`V` for `voltage`, `mA` for `current`, `°C` for `temperature`), operating range limits (`[0, 100] V`, `[0, 100] mA`, `[-40, 125] °C`), ISO-8601 UTC timestamp format rules, and strict non-replacement rules for missing values.
3. **Validator Implementation (`src/sensor_interface_validator.py`):**
   * Built a deterministic CLI validator that verifies required columns, non-empty values, ID syntax, ISO-8601 UTC timestamps, allowed sensor channels, physical unit bounds, and allowed status values (`open`, `pending`, `closed`).
   * For valid batches, appends `unit`, `threshold_unit`, `threshold_exceeded` (`value > threshold`), and `interface_validation` (`PASS`) without altering original input values.
4. **Verification & Evidence Generation:**
   * Executed `T01` (normal input), `T02` (empty dataset and missing values), and `T03` (constraint violations), capturing stdout/exit codes in `evidence/validation-test-log.txt` and recording outcomes in `validation-results.csv`.

---

## 4. Key Assumptions

1. **Synthetic Data Origin:** All records in `practice-data.csv` (`SAMPLE-0001`–`SAMPLE-0024`) and `test-inputs/*.csv` (`SAMPLE-9001`–`SAMPLE-9104`) are synthetic practice telemetry.
2. **Physical Unit Mapping:** Because `data-dictionary.csv` listed `value` and `threshold` as unitless practice integers, standard low-power embedded engineering units were standardized as Volts (`V`) for `voltage`, Milliamperes (`mA`) for `current`, and Degrees Celsius (`°C`) for `temperature`.
3. **Threshold Comparison Semantics:** Both `value` and `threshold` in a given row share the same engineering unit, and `threshold_exceeded` evaluates strictly as `value > threshold` (13 of 24 records in `practice-data.csv` exceed their threshold).
4. **Fail-Fast Batch Integrity:** If any record in a batch contains missing fields or violates an interface constraint, the validator returns exit code `2` and does not emit partial output files.

---

## 5. Limitations

* **Static Thresholds per Sample:** Thresholds are evaluated per individual record (`value > threshold`) without hysteresis, moving-window debouncing, or rate-of-change (`dV/dt`, `dT/dt`) filtering.
* **Single-Node Batch Processing:** The reference validator processes CSV batches offline rather than streaming live hardware frames over UART, SPI, I2C, or MQTT.
* **Integer/Float Numeric Precision:** Practice values are whole numbers, though the interface supports floating-point readings; fixed-point ADC raw-count scaling is out of scope for Task 01.

---

## 6. How to Reproduce

Run the following commands from the root of `swynex-embedded-task01-define-interfaces/`:

```bash
# 1. Normal validation & output generation (Expected exit code: 0)
python3 src/sensor_interface_validator.py input/practice-data.csv output/validated-sensor-output.csv output/validated-sensor-output.json

# 2. Empty dataset & missing value checks (Expected exit code: 2)
python3 src/sensor_interface_validator.py test-inputs/test-empty-records.csv
python3 src/sensor_interface_validator.py test-inputs/test-missing-values.csv

# 3. Constraint violation check (Expected exit code: 2)
python3 src/sensor_interface_validator.py test-inputs/test-constraint-violation.csv
```
