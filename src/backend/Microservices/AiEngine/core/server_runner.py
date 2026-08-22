"""
اجرای uvicorn.

روی Windows، psycopg async با ProactorEventLoop (پیش‌فرض پایتون) کار نمی‌کند.
این ماژول همان نقطهٔ ورود است که loop درست را می‌سازد — جای دیگر شرط نگذارید.
"""
from __future__ import annotations

import asyncio
import sys


def run_uvicorn(app, host: str, port: int, reload: bool = False) -> None:
    import uvicorn

    if sys.platform == "win32":
        if reload:
            print("⚠️ --reload on Windows is disabled (psycopg needs SelectorEventLoop).")
            reload = False
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    config = uvicorn.Config(
        app=app,
        host=host,
        port=port,
        reload=reload,
        loop="asyncio",
        timeout_keep_alive=600,
        timeout_graceful_shutdown=30,
    )
    server = uvicorn.Server(config)

    if sys.platform != "win32":
        server.run()
        return

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(server.serve())
    finally:
        loop.run_until_complete(loop.shutdown_asyncgens())
        loop.close()
