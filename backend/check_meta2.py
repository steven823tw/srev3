import sqlite3, json
conn = sqlite3.connect('data/sre.db')
cur = conn.cursor()
cur.execute("SELECT name, metadata FROM assets WHERE asset_type='datastore' LIMIT 1")
row = cur.fetchone()
print(f'Name: {row[0]}')
print(f'Metadata raw: {repr(row[1])}')
if row[1]:
    print(f'Metadata parsed: {json.loads(row[1])}')
conn.close()
