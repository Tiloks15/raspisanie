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
from add_schedule import (
    add_group_24SN1s, add_group_24IV1b, add_group_243T1b, add_group_24IE1b,
    add_group_24IP1b, add_group_24IP2b, add_group_24IP3b, add_group_24ID1b,
    add_group_24IB1b, add_group_24IS1b, add_group_24UK1b, add_group_24UA1b,
    add_schedule_MT_BT
)

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


async def load_all_schedules():
    """Загрузить все расписания в базу данных"""
    logger.info("Загрузка расписаний...")
    await add_group_24SN1s()
    await add_group_24IV1b()
    await add_group_243T1b()
    await add_group_24IE1b()
    await add_group_24IP1b()
    await add_group_24IP2b()
    await add_group_24IP3b()
    await add_group_24ID1b()
    await add_group_24IB1b()
    await add_group_24IS1b()
    await add_group_24UK1b()
    await add_group_24UA1b()
    await add_schedule_MT_BT("24МТ1б")
    await add_schedule_MT_BT("24БТ1б")
    await add_schedule_MT_BT("24ПБ1б")
    await add_schedule_MT_BT("240И1б")
    await add_schedule_MT_BT("24ХБ1б")
    await add_schedule_MT_BT("24ПК1б")
    await add_schedule_MT_BT("24ГГ1б")
    await add_schedule_MT_BT("24ЕН1б")
    await add_schedule_MT_BT("24МЭ1б")
    await add_schedule_MT_BT("24ЭН1б")
    await add_schedule_MT_BT("24ПС1б")
    await add_schedule_MT_BT("240А1б")
    logger.info("Все расписания загружены!")


async def on_startup(bot: Bot, scheduler: NotificationScheduler):
    """Действия при запуске бота"""
    logger.info("Инициализация базы данных...")
    await db.init_db()
    
    # Загружаем расписания
    await load_all_schedules()
    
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

