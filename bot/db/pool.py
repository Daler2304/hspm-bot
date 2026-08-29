# db/pool.py
import asyncio
import logging

import config
from psycopg_pool import AsyncConnectionPool

pool: AsyncConnectionPool | None = None

async def init_pool() -> AsyncConnectionPool:
    global pool
    if pool is None:
        pool = AsyncConnectionPool(
            config.DB_CONFIG["url"],
            min_size=4,
            max_size=10,
            timeout=60,
            open=False
        )
        for attempt in range(3):  # Retry 3 раза с паузой
            try:
                await pool.open()
                logging.info("Pool opened successfully")
                return pool
            except Exception as e:
                logging.error(f"Failed to open pool (attempt {attempt+1}/3): {str(e)}")
                if attempt < 2:
                    await asyncio.sleep(5)  # Пауза 5 сек перед retry
                else:
                    raise  # Если все retry failed, raise
    return pool

async def close_pool() -> None:
    global pool
    if pool is not None:
        await pool.close()
        pool = None

async def get_pool():
    global pool
    return pool if pool is not None else await init_pool()
