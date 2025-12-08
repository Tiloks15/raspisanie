import asyncio
import logging
from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from aiogram import Bot
import pytz

import database as db
from config import SCHEDULE_TIMES, NOTIFY_BEFORE_MINUTES, WEEKDAYS

logger = logging.getLogger(__name__)


class NotificationScheduler:
    """Планировщик уведомлений о парах"""
    
    def __init__(self, bot: Bot):
        self.bot = bot
        self.timezone = pytz.timezone("Europe/Moscow")
        self.scheduler = AsyncIOScheduler(timezone="Europe/Moscow")
        
    def start(self):
        """Запустить планировщик"""
        # Запускаем проверку каждую минуту
        self.scheduler.add_job(
            self.check_and_send_notifications,
            CronTrigger(minute="*"),  # Каждую минуту
            id="notification_check",
            replace_existing=True
        )
        
        self.scheduler.start()
        logger.info("Планировщик уведомлений запущен")
        
    def stop(self):
        """Остановить планировщик"""
        self.scheduler.shutdown()
        logger.info("Планировщик уведомлений остановлен")
    
    async def check_and_send_notifications(self):
        """Проверить и отправить уведомления о парах"""
        now = datetime.now(self.timezone)
        weekday = now.weekday()
        
        # Воскресенье - выходной
        if weekday == 6:
            return
        
        # Получаем все группы с подписчиками
        groups = await db.get_all_subscribed_groups()
        
        for group_name in groups:
            # Получаем расписание группы на сегодня
            lessons = await db.get_schedule_for_day(group_name, weekday)
            
            for lesson in lessons:
                await self._check_lesson_notification(group_name, lesson, now)
    
    async def _check_lesson_notification(self, group_name: str, lesson, now: datetime):
        """Проверить нужно ли отправлять уведомление о конкретной паре"""
        lesson_time_str = SCHEDULE_TIMES.get(lesson.lesson_number)
        
        if not lesson_time_str:
            return
        
        # Парсим время пары
        lesson_hour, lesson_minute = map(int, lesson_time_str.split(":"))
        lesson_time = now.replace(hour=lesson_hour, minute=lesson_minute, second=0, microsecond=0)
        
        # Время для отправки уведомления (за N минут до пары)
        notify_time = lesson_time - timedelta(minutes=NOTIFY_BEFORE_MINUTES)
        
        # Проверяем попадаем ли мы в минуту отправки
        if now.hour == notify_time.hour and now.minute == notify_time.minute:
            await self._send_lesson_notification(group_name, lesson, lesson_time_str)
    
    async def _send_lesson_notification(self, group_name: str, lesson, time_str: str):
        """Отправить уведомление о паре всем подписчикам группы"""
        users = await db.get_users_by_group(group_name)
        
        if not users:
            return
        
        now = datetime.now(self.timezone)
        weekday_name = WEEKDAYS[now.weekday()]
        
        message_text = (
            f"🔔 <b>Напоминание о паре!</b>\n\n"
            f"⏰ Через {NOTIFY_BEFORE_MINUTES} минут начнётся {lesson.lesson_number} пара ({time_str})\n\n"
            f"📚 <b>{lesson.subject}</b>\n"
        )
        
        if lesson.teacher:
            message_text += f"👨‍🏫 Преподаватель: {lesson.teacher}\n"
        
        if lesson.room:
            message_text += f"🚪 Аудитория: {lesson.room}\n"
        
        message_text += f"\n📅 {weekday_name}, группа {group_name}"
        
        # Отправляем уведомление каждому подписчику
        for user in users:
            try:
                await self.bot.send_message(
                    user.user_id,
                    message_text,
                    parse_mode="HTML"
                )
                logger.info(f"Уведомление отправлено пользователю {user.user_id} о паре {lesson.subject}")
            except Exception as e:
                logger.error(f"Ошибка отправки уведомления пользователю {user.user_id}: {e}")
            
            # Небольшая задержка между отправками, чтобы не превысить лимиты
            await asyncio.sleep(0.05)

