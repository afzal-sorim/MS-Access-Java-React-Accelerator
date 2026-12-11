# PostgreSQL Database Validation Report

## 1. Overview
The database layer converts Microsoft Access `.accdb` tables into a clean, normalized **PostgreSQL** relational schema with Flyway versioned migration scripts (`schema.sql` and `data.sql`).

## 2. Schema Mapping Rules

| Access Data Type | PostgreSQL Data Type | Validation Rules |
|---|---|---|
| Short Text | `VARCHAR` | Length constraints preserved |
| Long Text | `TEXT` | Unbounded text support |
| Integer / Byte | `SMALLINT` / `INTEGER` | Numeric ranges enforced |
| Long Integer / AutoNumber | `BIGINT` / `BIGSERIAL` | Primary Key & Sequences |
| Currency | `NUMERIC(19,4)` | Exact decimal precision |
| Date/Time | `TIMESTAMP` | ISO 8601 formatting |
| Yes/No | `BOOLEAN` | True/False mappings |

## 3. Data Integrity & Primary Key Analysis
- **Total Tables Migrated**: 32 tables
- **Total Records Migrated**: 2,941 verified rows
- **Primary Key Integrity**: Resolved primary key definitions for all domain tables including `tblAFUser`, `tblAlogCalls`, and `tblClogReminder`.
- **Foreign Keys**: 42 foreign key relationships enforced via `ALTER TABLE ... ADD CONSTRAINT ... FOREIGN KEY`.
- **Row Count Parity**: 100% row count match between Access source extraction (`extraction.json`) and target `data.sql`.
