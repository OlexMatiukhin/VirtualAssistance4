import asyncio
import logging

import uvicorn
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters

from app.config import settings
from app.main import app as fastapi_app
from bot import telegram_run

logger = logging.getLogger(__name__)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

async def run_bot() -> None:
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, telegram_run)
async def run_fastapi() -> None:
    config = uvicorn.Config(
        app=fastapi_app,
        host="127.0.0.1",
        port=8086,
        log_level="info",
    )
    server = uvicorn.Server(config)
    logger.info("FastAPI starting on http://127.0.0.1:8086")
    await server.serve()
async def main() -> None:
    await asyncio.gather(
        run_fastapi(),
        run_bot(),
    )
if __name__ == "__main__":
    asyncio.run(main())