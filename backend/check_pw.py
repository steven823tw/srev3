import sqlite3
conn = sqlite3.connect('data/sre.db')
cur = conn.cursor()
cur.execute('SELECT id, name, platform_type, username, password FROM platforms')
for row in cur.fetchall():
    pw = row[4]
    print(f'[{row[0]}] {row[1]} ({row[2]}): user={row[3]} pw_len={len(pw) if pw else 0} pw_start={pw[:20] if pw else "EMPTY"}...')
conn.close()
