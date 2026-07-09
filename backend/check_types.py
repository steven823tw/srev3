import sqlite3
conn = sqlite3.connect('data/sre.db')
cur = conn.cursor()
cur.execute('SELECT DISTINCT asset_type FROM assets')
for row in cur.fetchall():
    print(f'  {repr(row[0])}')
conn.close()
