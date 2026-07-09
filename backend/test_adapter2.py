import asyncio
import traceback

async def test():
    try:
        from app.core.credentials import get_credential_manager
        cm = get_credential_manager()
        
        import sqlite3
        conn = sqlite3.connect('data/sre.db')
        cur = conn.cursor()
        cur.execute('SELECT id, name, platform_type, host, port, username, password FROM platforms WHERE id=5')
        row = cur.fetchone()
        conn.close()
        
        if not row:
            print("No platform found with id=5")
            return
        
        print(f"Platform: {row[1]} ({row[2]})")
        print(f"Host: {row[3]}:{row[4]}")
        print(f"Username: {row[5]}")
        
        try:
            pw = cm.decrypt_password(row[6])
            print(f"Password decrypted: OK (len={len(pw)})")
        except Exception as e:
            print(f"Password decrypt FAILED: {e}")
            return
        
        from app.platforms.factory import get_adapter
        from app.platforms import PlatformType
        
        config = {
            "host": row[3],
            "port": row[4],
            "username": row[5],
            "password": pw,
            "verify_ssl": False,
        }
        
        print(f"Creating adapter for {row[2]}...")
        adapter = get_adapter(PlatformType(row[2]), config)
        print(f"Adapter: {type(adapter).__name__}")
        
        print("Testing connection...")
        result = await adapter.test_connection()
        print(f"Result: success={result.success} error={result.error}")
        if result.data:
            print(f"Data: {result.data}")
        
        await adapter.close()
        
    except Exception as e:
        print(f"ERROR: {e}")
        traceback.print_exc()

asyncio.run(test())
