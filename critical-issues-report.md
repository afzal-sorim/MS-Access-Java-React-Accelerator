# Critical Issues & Resolution Report

## 1. Executive Summary
This document tracks all critical errors, compiler failures, data type discrepancies, and primary key review issues identified during the modernization process, along with their root cause analysis and resolution evidence.

## 2. Resolved Critical Issues

### Issue 1: Angular Compiler Failure (TS2554)
- **Symptom**: `TS2554: Expected 1 arguments, but got 2.` during Angular Sandbox compilation.
- **Root Cause**: Unescaped single quotes inside Access SQL `RowSource` strings (e.g. `SELECT PersonID, LastName & ', ' & FirstName AS FullName FROM tblPeople...`) broke single-quoted TypeScript string literals when interpolated in `components_generator.py`.
- **Resolution**: Updated `components_generator.py` to use `json.dumps()` string encoding for all string parameters (`row_source`, `record_source`, `table_name`), producing valid JavaScript/TypeScript string syntax.
- **Evidence**: `py -3 -m pytest converter/test_angular_generator.py` passed with 0 errors, and Angular Sandbox compiled cleanly with `STATUS: ready`.

### Issue 2: Preview Data Adapter Internal Server Error (HTTP 500)
- **Symptom**: `GET /api/jobs/983d858d/angular-preview/` failed with HTTP 500 Internal Server Error.
- **Root Cause**: `serve_angular_preview` in `main.py` invoked `load_access_table_data(extraction_path, 500)` with a second positional argument, raising a `TypeError` because `load_access_table_data` accepts only 1 argument.
- **Resolution**: Removed the invalid `500` argument in `main.py` and wrapped the table data loader safely with error logging.
- **Evidence**: `load_access_table_data` now successfully loads all 44 extracted tables and 2,941 rows for the browser preview adapter.

### Issue 3: Primary Key Review for Special Tables
- **Symptom**: System tables and legacy tables without explicit PK indexes (`tblAFUser`, `tblAlogCalls`, `tblClogReminder`) fell back to generic surrogate keys.
- **Root Cause**: Access index metadata lacked an explicit `primary=True` flag for these tables.
- **Resolution**: Added fallback PK detection in `PostgresSchemaGenerator._analyze_keys()` in `postgres.py` to detect `auto_number` columns or columns ending in `ID` (e.g., `UserID`, `CallID`, `ReminderID`).
- **Evidence**: `postgres.py` assigns native primary key constraints to all domain tables.

### Issue 4: Angular Sandbox State Persistence
- **Symptom**: Refreshing or reopening a job in the UI reset the Angular Sandbox state to `idle`.
- **Root Cause**: `AngularSandboxService._states` was stored in-memory only.
- **Resolution**: Updated `AngularSandboxService.get_state()` to inspect `outputs/{job_id}/frontend/dist/index.html` on disk and auto-initialize `status = "ready"`.
- **Evidence**: Job status is restored instantly upon page reload without forcing full rebuilds.

## 3. Risk Mitigation & Quality Assurance
- All DDL statements use safe, versioned Flyway migrations (`schema.sql`).
- All reactive forms validate inputs on the client side before dispatching requests.
