import sqlite3
conn = sqlite3.connect('data/sre.db')
cur = conn.cursor()

# Delete all old assets
cur.execute('DELETE FROM assets')
print(f'Deleted all assets')

# Check platform enum values
cur.execute('SELECT DISTINCT platform FROM assets')
print(f'Platforms: {cur.fetchall()}')

conn.commit()
conn.close()
print('Done')
