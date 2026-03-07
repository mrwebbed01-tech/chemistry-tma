"""
Точка запуска ALP — запускает и бота, и API-сервер.

Использование:
    python run.py          — запускает API + бот
    python run.py --api    — только API
    python run.py --bot    — только бот
"""

import sys
import os
import asyncio
import uvicorn
import threading
import logging

# Добавляем корень в путь
sys.path.insert(0, os.path.dirname(__file__))

from backend.api import app
from backend.config import API_HOST, API_PORT, BOT_TOKEN

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    datefmt="%H:%M:%S"
)


def run_api():
    """Запускает FastAPI сервер в отдельном потоке."""
    uvicorn.run(app, host=API_HOST, port=API_PORT, log_level="info")


async def run_bot():
    """Запускает Telegram бота."""
    from backend.bot import start_bot
    await start_bot()


def run_bot_thread():
    """Запускает бота в отдельном event loop (для совместной работы с API)."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(run_bot())


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "--all"

    print("=" * 50)
    print("  ALP — Aqbobek Learning Platform")
    print("=" * 50)

    if mode == "--api":
        print(f"  API:  http://localhost:{API_PORT}")
        print(f"  Docs: http://localhost:{API_PORT}/docs")
        print("=" * 50)
        run_api()

    elif mode == "--bot":
        print("  Starting Telegram bot only...")
        print("=" * 50)
        asyncio.run(run_bot())

    else:
        # Запускаем оба: API в потоке, бот в основном цикле
        print(f"  API:  http://localhost:{API_PORT}")
        print(f"  Docs: http://localhost:{API_PORT}/docs")

        if BOT_TOKEN:
            print("  Bot:  Telegram polling")
        else:
            print("  Bot:  WARNING - BOT_TOKEN not set, bot will not start")

        print("=" * 50)

        # API в отдельном потоке
        api_thread = threading.Thread(target=run_api, daemon=True)
        api_thread.start()

        if BOT_TOKEN:
            # Бот в основном потоке
            asyncio.run(run_bot())
        else:
            # Без бота просто ждём
            try:
                api_thread.join()
            except KeyboardInterrupt:
                print("\nALP stopped.")
