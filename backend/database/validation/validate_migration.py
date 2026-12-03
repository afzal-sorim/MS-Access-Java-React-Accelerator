"""Validate an Access -> PostgreSQL data migration (generated).

Compares row counts and per-table checksums between the source Access file
and the migrated PostgreSQL database.

    pip install pyodbc psycopg[binary]
    python validate_migration.py --access path/to/db.accdb --pg "postgresql://user:pw@host/db"
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path


def norm(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def checksum(rows):
    h = hashlib.md5()
    for r in sorted("|".join(norm(v) for v in row) for row in rows):
        h.update(r.encode("utf-8"))
        h.update(b"\n")
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--access", required=True)
    ap.add_argument("--pg", required=True)
    args = ap.parse_args()
    expected = json.loads((Path(__file__).parent / "expected-counts.json").read_text())

    import pyodbc
    import psycopg
    acc = pyodbc.connect(r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};DBQ=" + args.access)
    pg = psycopg.connect(args.pg)
    failures = 0
    report = []
    for table, meta in expected.items():
        a_cols = ", ".join(f"[{c}]" for c in meta["access_columns"]) or "*"
        p_cols = ", ".join(f'"{c}"' for c in meta["columns"]) or "*"
        qt = meta.get("qualified_table") or f'"{table}"'
        a_rows = acc.cursor().execute(f"SELECT {a_cols} FROM [{meta['access_table']}]").fetchall()
        with pg.cursor() as cur:
            cur.execute(f"SELECT {p_cols} FROM {qt}")
            p_rows = cur.fetchall()
            pk = ", ".join(f'"{c}"' for c in meta.get("primary_key", []))
            dup = 0
            if pk:
                cur.execute(f"SELECT COUNT(*) - COUNT(DISTINCT ({pk})) FROM {qt}")
                dup = cur.fetchone()[0]
            nulls = {}
            for c in meta.get("not_null", []):
                cur.execute(f'SELECT COUNT(*) FROM {qt} WHERE "{c}" IS NULL')
                n = cur.fetchone()[0]
                if n:
                    nulls[c] = n
        exp = meta.get("expected_rows")
        ok_count = len(a_rows) == len(p_rows) and (exp is None or exp == len(p_rows))
        ok_sum = checksum(a_rows) == checksum(p_rows)
        ok = ok_count and ok_sum and not dup and not nulls
        status = "OK" if ok else "MISMATCH"
        failures += not ok
        report.append({"table": table, "access_table": meta["access_table"], "expected_rows": exp,
                       "access_rows": len(a_rows), "pg_rows": len(p_rows), "checksum_match": ok_sum,
                       "duplicate_keys": dup, "null_violations": nulls, "status": status})
        print(f"{status:9} {table:40} expected={exp} access={len(a_rows):>8} pg={len(p_rows):>8} "
              f"checksum={'match' if ok_sum else 'DIFF'} dupKeys={dup} nulls={nulls or 0}")
    (Path(__file__).parent / "validation-report.json").write_text(json.dumps(report, indent=2))
    print(f"\n{len(expected) - failures}/{len(expected)} tables validated (validation-report.json)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
