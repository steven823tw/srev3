import sqlite3
conn = sqlite3.connect('data/sre.db')
cur = conn.cursor()
cur.execute("UPDATE assets SET asset_type = LOWER(asset_type)")
print(f'Updated {cur.rowcount} rows')
conn.commit()
conn.close()
