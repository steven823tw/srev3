import sqlite3

conn = sqlite3.connect('data/sre.db')
cur = conn.cursor()

print('=== TABLES ===')
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cur.fetchall()]
print(tables)

# Find the assets/resources table
for t in tables:
    if 'asset' in t.lower() or 'resource' in t.lower() or 'device' in t.lower():
        print(f'\n=== TABLE: {t} ===')
        cur.execute(f'SELECT * FROM {t} LIMIT 1')
        cols = [d[0] for d in cur.description]
        print(f'Columns: {cols}')
        cur.execute(f'SELECT COUNT(*) FROM {t}')
        print(f'Rows: {cur.fetchone()[0]}')
        
        cur.execute(f'SELECT * FROM {t} ORDER BY id')
        for row in cur.fetchall():
            print(f'  {row}')

conn.close()
