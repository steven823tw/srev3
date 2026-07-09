import sqlite3
conn = sqlite3.connect('data/sre.db')
cur = conn.cursor()

# Fix asset_type: uppercase -> lowercase
cur.execute("UPDATE assets SET asset_type = LOWER(asset_type)")
print(f'Fixed asset_type: {cur.rowcount} rows')

# Fix platform: ensure correct case
cur.execute("UPDATE assets SET platform = 'FusionCompute' WHERE platform = 'OTHER' OR platform = 'FUSIONCOMPUTE' OR platform = 'fusioncompute'")
print(f'Fixed platform: {cur.rowcount} rows')

conn.commit()

# Verify
cur.execute('SELECT DISTINCT asset_type, platform FROM assets')
for row in cur.fetchall():
    print(f'  {row[0]} / {row[1]}')

conn.close()
