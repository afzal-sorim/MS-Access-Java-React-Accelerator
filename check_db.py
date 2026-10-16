import sqlite3

for db in ['converter/converter_jobs_v2.db', 'converter_jobs_v2.db']:
    try:
        conn = sqlite3.connect(db)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [r[0] for r in cursor.fetchall()]
        print(f"{db} tables: {len(tables)} tables")
        if 'migration_jobs' in tables:
            cursor.execute('SELECT COUNT(*) FROM migration_jobs')
            print(f'  migration_jobs count: {cursor.fetchone()[0]}')
            cursor.execute('SELECT id, project_name, state, source_file, tables_count, created_at FROM migration_jobs ORDER BY created_at DESC LIMIT 5')
            for row in cursor.fetchall():
                print('   ', row)
    except Exception as e:
        print(f'{db} error: {e}')
