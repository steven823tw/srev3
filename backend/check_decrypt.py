import asyncio
from app.core.credentials import get_credential_manager

async def check():
    cm = get_credential_manager()
    import sqlite3
    conn = sqlite3.connect('data/sre.db')
    cur = conn.cursor()
    cur.execute('SELECT id, name, password FROM platforms')
    for row in cur.fetchall():
        try:
            pw = cm.decrypt_password(row[2])
            print(f'[{row[0]}] {row[1]}: decrypted OK, pw={pw}')
        except Exception as e:
            print(f'[{row[0]}] {row[1]}: DECRYPT FAILED: {e}')
    conn.close()

asyncio.run(check())
