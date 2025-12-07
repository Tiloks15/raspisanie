import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import BOT_TOKEN
import database as db
from handlers import router
from scheduler import NotificationScheduler

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


async def on_startup(bot: Bot, scheduler: NotificationScheduler):
    """Действия при запуске бота"""
    logger.info("Инициализация базы данных...")
    await db.init_db()
    
    # Запускаем планировщик уведомлений
    scheduler.start()
    
    logger.info("Бот запущен и готов к работе!")


async def on_shutdown(scheduler: NotificationScheduler):
    """Действия при остановке бота"""
    scheduler.stop()
    logger.info("Бот остановлен")


async def main():
    """Главная функция запуска бота"""
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN не установлен! Создайте файл .env с токеном бота.")
        sys.exit(1)
    
    # Создаём бота и диспетчер
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()
    
    # Регистрируем роутер с обработчиками
    dp.include_router(router)
    
    # Создаём планировщик уведомлений
    scheduler = NotificationScheduler(bot)
    
    # Выполняем действия при запуске
    await on_startup(bot, scheduler)
    
    try:
        # Запускаем polling
        logger.info("Запуск polling...")
        await dp.start_polling(bot)
    finally:
        await on_shutdown(scheduler)
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())

