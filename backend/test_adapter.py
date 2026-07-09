import asyncio
from app.core.credentials import get_credential_manager

async def test():
    cm = get_credential_manager()
    
    import sqlite3
    conn = sqlite3.connect('data/sre.db')
    cur = conn.cursor()
    cur.execute('SELECT id, name, password FROM platforms WHERE id=1')
    row = cur.fetchone()
    conn.close()
    
    if not row:
        print("No platform found")
        return
    
    print(f"Platform: {row[1]}")
    try:
        pw = cm.decrypt_password(row[2])
        print(f"Password decrypted: {pw[:3]}...")
    except Exception as e:
        print(f"Password decrypt FAILED: {e}")
        return
    
    from app.platforms.factory import get_adapter
    from app.platforms import PlatformType
    
    config = {
        "host": "10.1.17.55",
        "port": 7443,
        "username": "hcadmin",
        "password": pw,
        "verify_ssl": False,
    }
    
    try:
        adapter = get_adapter(PlatformType.FUSIONCOMPUTE, config)
        print(f"Adapter created: {type(adapter)}")
        result = await adapter.test_connection()
        print(f"Test result: success={result.success} error={result.error}")
    except Exception as e:
        print(f"Adapter error: {e}")
        import traceback
        traceback.print_exc()

asyncio.run(test())
