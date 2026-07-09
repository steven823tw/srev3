import asyncio
from app.core.database import _get_engine
from app.models import Base

async def init():
    engine = _get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Tables created successfully")
    # List tables
    from sqlalchemy import inspect
    async with engine.connect() as conn:
        def list_tables(sync_conn):
            inspector = inspect(sync_conn)
            return inspector.get_table_names()
        tables = await conn.run_sync(list_tables)
        print(f"Tables: {tables}")

asyncio.run(init())
