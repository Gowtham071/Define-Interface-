# Virtual Sensor Monitor — Interface Specification (`v1.0.0`)

**Program:** Swynex Technologies — Embedded Systems Internship (Curriculum V2 / Task 01: Define Interfaces)  
**Author:** Gowtham S  
**Data Classification:** Synthetic Practice Data Only (No real hardware telemetry, credentials, or PII)  

---

## 1. Purpose & System Scope

This document defines the logical data interface and physical measurement contract between the **Virtual Sensor Node** (producer) and the **Sensor Monitor Ingestion & Validation Service** (consumer). It establishes field schemas, physical engineering units, valid operating envelopes, threshold evaluation rules, and error-handling behavior.

---

## 2. Logical Data Contract (Input Schema)

All incoming telemetry payloads—whether serialized as tabular rows (`practice-data.csv`) or JSON objects (`mock-input.json`)—must contain the exact six fields defined below.

| Field Name | Data Type | Required | Format / Enum Constraint | Engineering Unit | Description & Preservation Rule |
| :--- | :--- | :---: | :--- | :--- | :--- |
| `sample_id` | `string` | Yes | Pattern: `^SAMPLE-[0-9]{4}$` | Dimensionless (ID) | Synthetic unique sample identifier. Must be preserved verbatim as text; never cast to integer. |
| `timestamp` | `string` | Yes | ISO-8601 UTC (`YYYY-MM-DDTHH:MM:SSZ`) | UTC Time | Sample acquisition timestamp. Must represent a valid calendar date and UTC clock time. |
| `sensor` | `string` | Yes | Enum: `voltage`, `current`, `temperature` | Category | Virtual sensor channel identifier (lowercase normalized). |
| `value` | `number` | Yes | Finite IEEE-754 numeric (`int`/`float`) | Sensor-dependent (`V`, `mA`, `°C`) | Measured physical reading from the virtual sensor channel. |
| `threshold` | `number` | Yes | Finite IEEE-754 numeric (`int`/`float`) | Matches `sensor` unit (`V`, `mA`, `°C`) | Configured upper alert limit for the sample in the same physical unit as `value`. |
| `status` | `string` | Yes | Enum: `open`, `pending`, `closed` | State Enum | Operational alert/ticket lifecycle state associated with the sample. |

### 2.1 Missing Value Policy
* **Zero Silent Substitution:** Missing, `null`, `NaN`, or whitespace-only values in any of the six required fields MUST NOT be imputed, defaulted to `0`, or silently dropped. Any record with a missing required field triggers a deterministic validation failure (`status: FAIL`).

---

## 3. Virtual Sensor Channel & Physical Unit Specification

Each virtual sensor channel maps to a defined physical quantity, SI/standard unit, valid operating range, and nominal sampling cadence derived from `practice-data.csv` (24 hourly samples from `2026-01-01T08:00:00Z` to `2026-01-02T07:00:00Z`).

| Sensor Channel (`sensor`) | Physical Quantity | Standard Unit | Symbol | Valid Operating Range | Resolution | Nominal Sampling Period |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| `voltage` | Electric Potential (DC Bus) | Volts | `V` | `0.0 V` to `100.0 V` | `1 V` | `3600 s` (1 sample/hr) |
| `current` | Electric Current (Load) | Milliamperes | `mA` | `0.0 mA` to `100.0 mA` | `1 mA` | `3600 s` (1 sample/hr) |
| `temperature` | Ambient / Board Temperature | Degrees Celsius | `°C` | `-40.0 °C` to `125.0 °C` | `1 °C` | `3600 s` (1 sample/hr) |

### 3.1 Physical Range Justification
* **Voltage (`0.0 V` to `100.0 V`):** Covers standard low-voltage embedded rails (`3.3 V`, `5 V`, `12 V`, `24 V`, `48 V`) up to `100 V` DC bus monitoring; negative voltages are disallowed on this unipolar virtual interface. Observed practice range: `19 V` – `87 V`.
* **Current (`0.0 mA` to `100.0 mA`):** Covers low-power embedded sensor/peripheral current draw; negative reverse-current readings are out of spec. Observed practice range: `9 mA` – `72 mA`.
* **Temperature (`-40.0 °C` to `125.0 °C`):** Aligns with industrial-grade semiconductor operating limits (`-40 °C` to `+125 °C`). Observed practice range: `6 °C` – `92 °C`.

---

## 4. Output Interface Specification (Normalized Output Schema)

When all records in an input batch pass validation, the processor emits normalized CSV (`output/validated-sensor-output.csv`) and JSON (`output/validated-sensor-output.json`) deliverables preserving all original fields and attaching explicit unit metadata and threshold evaluation flags:

| Output Field | Type | Description |
| :--- | :--- | :--- |
| `sample_id` | `string` | Original synthetic ID preserved unchanged (`SAMPLE-0001` .. `SAMPLE-0024`). |
| `timestamp` | `string` | Validated ISO-8601 UTC timestamp. |
| `sensor` | `string` | Validated virtual sensor channel (`voltage`, `current`, `temperature`). |
| `value` | `number` | Validated numeric sensor reading. |
| `unit` | `string` | Explicit engineering unit symbol (`V`, `mA`, or `°C`). |
| `threshold` | `number` | Validated numeric threshold limit. |
| `threshold_unit` | `string` | Explicit unit symbol matching `unit` (`V`, `mA`, or `°C`). |
| `threshold_exceeded` | `boolean` | `true` when `value > threshold`, otherwise `false`. |
| `status` | `string` | Validated lifecycle state (`open`, `pending`, `closed`). |
| `interface_validation` | `string` | Record-level compliance marker (`PASS`). |

---

## 5. Error Handling & Exit Codes

* **Exit Code `0` (`PASS`):** All records satisfy schema, type, timestamp, enum, and physical unit bounds. Output files are written.
* **Exit Code `2` (`FAIL` / `ERROR`):** Input file is empty, missing required columns, contains blank/missing field values, or violates sensor unit range / enum constraints. Output files are withheld and structured error diagnostics are emitted.
