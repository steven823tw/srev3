import sqlite3, json
conn = sqlite3.connect('data/sre.db')
cur = conn.cursor()
cur.execute('SELECT name, asset_type, metadata FROM assets ORDER BY asset_type, name')
for row in cur.fetchall():
    meta = json.loads(row[2]) if row[2] else {}
    print(f'{row[1]:12s} {row[0]:40s} {meta}')
conn.close()
