import aiosqlite
from typing import Optional, List
from models import User, Lesson
from config import DATABASE_PATH


async def init_db():
    """Инициализация базы данных"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        # Таблица пользователей
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                group_name TEXT,
                notifications_enabled INTEGER DEFAULT 1
            )
        """)
        
        # Таблица расписания
        await db.execute("""
            CREATE TABLE IF NOT EXISTS schedule (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_name TEXT NOT NULL,
                weekday INTEGER NOT NULL,
                lesson_number INTEGER NOT NULL,
                subject TEXT NOT NULL,
                teacher TEXT,
                room TEXT,
                UNIQUE(group_name, weekday, lesson_number)
            )
        """)
        
        await db.commit()


# ============= Работа с пользователями =============

async def get_user(user_id: int) -> Optional[User]:
    """Получить пользователя по ID"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute(
            "SELECT user_id, username, group_name, notifications_enabled FROM users WHERE user_id = ?",
            (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return User(
                    user_id=row[0],
                    username=row[1],
                    group_name=row[2],
                    notifications_enabled=bool(row[3])
                )
    return None


async def create_or_update_user(user_id: int, username: Optional[str] = None, 
                                group_name: Optional[str] = None):
    """Создать или обновить пользователя"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        existing = await get_user(user_id)
        
        if existing:
            if group_name is not None:
                await db.execute(
                    "UPDATE users SET group_name = ? WHERE user_id = ?",
                    (group_name, user_id)
                )
        else:
            await db.execute(
                "INSERT INTO users (user_id, username, group_name) VALUES (?, ?, ?)",
                (user_id, username, group_name)
            )
        
        await db.commit()


async def toggle_notifications(user_id: int) -> bool:
    """Переключить уведомления для пользователя. Возвращает новое состояние."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE users SET notifications_enabled = NOT notifications_enabled WHERE user_id = ?",
            (user_id,)
        )
        await db.commit()
        
        async with db.execute(
            "SELECT notifications_enabled FROM users WHERE user_id = ?",
            (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return bool(row[0]) if row else False


async def get_users_by_group(group_name: str) -> List[User]:
    """Получить всех пользователей группы с включенными уведомлениями"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute(
            """SELECT user_id, username, group_name, notifications_enabled 
               FROM users 
               WHERE group_name = ? AND notifications_enabled = 1""",
            (group_name,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [
                User(user_id=r[0], username=r[1], group_name=r[2], notifications_enabled=bool(r[3]))
                for r in rows
            ]


async def get_all_subscribed_groups() -> List[str]:
    """Получить список всех групп, на которые есть подписки"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute(
            """SELECT DISTINCT group_name FROM users 
               WHERE group_name IS NOT NULL AND notifications_enabled = 1"""
        ) as cursor:
            rows = await cursor.fetchall()
            return [r[0] for r in rows]


# ============= Работа с расписанием =============

async def add_lesson(group_name: str, weekday: int, lesson_number: int,
                     subject: str, teacher: Optional[str] = None, 
                     room: Optional[str] = None):
    """Добавить или обновить занятие в расписании"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            INSERT OR REPLACE INTO schedule 
            (group_name, weekday, lesson_number, subject, teacher, room)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (group_name, weekday, lesson_number, subject, teacher, room))
        await db.commit()


async def delete_lesson(group_name: str, weekday: int, lesson_number: int):
    """Удалить занятие из расписания"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            DELETE FROM schedule 
            WHERE group_name = ? AND weekday = ? AND lesson_number = ?
        """, (group_name, weekday, lesson_number))
        await db.commit()


async def get_lesson(group_name: str, weekday: int, lesson_number: int) -> Optional[Lesson]:
    """Получить конкретное занятие"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute(
            """SELECT id, group_name, weekday, lesson_number, subject, teacher, room
               FROM schedule 
               WHERE group_name = ? AND weekday = ? AND lesson_number = ?""",
            (group_name, weekday, lesson_number)
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return Lesson(
                    id=row[0], group_name=row[1], weekday=row[2],
                    lesson_number=row[3], subject=row[4], teacher=row[5], room=row[6]
                )
    return None


async def get_schedule_for_day(group_name: str, weekday: int) -> List[Lesson]:
    """Получить расписание группы на день"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute(
            """SELECT id, group_name, weekday, lesson_number, subject, teacher, room
               FROM schedule 
               WHERE group_name = ? AND weekday = ?
               ORDER BY lesson_number""",
            (group_name, weekday)
        ) as cursor:
            rows = await cursor.fetchall()
            return [
                Lesson(id=r[0], group_name=r[1], weekday=r[2],
                       lesson_number=r[3], subject=r[4], teacher=r[5], room=r[6])
                for r in rows
            ]


async def get_full_schedule(group_name: str) -> dict[int, List[Lesson]]:
    """Получить полное расписание группы на неделю"""
    schedule = {}
    for weekday in range(7):
        lessons = await get_schedule_for_day(group_name, weekday)
        if lessons:
            schedule[weekday] = lessons
    return schedule


async def clear_schedule(group_name: str):
    """Очистить расписание группы"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("DELETE FROM schedule WHERE group_name = ?", (group_name,))
        await db.commit()


# ============= Демо-данные =============

async def load_demo_schedule():
    """Загрузить демонстрационное расписание для тестирования"""
    demo_data = [
        # ИС-11 - Понедельник
        ("ИС-11", 0, 1, "Математический анализ", "Иванов И.И.", "101"),
        ("ИС-11", 0, 2, "Программирование", "Петров П.П.", "305"),
        ("ИС-11", 0, 3, "Физика", "Сидоров С.С.", "202"),
        
        # ИС-11 - Вторник
        ("ИС-11", 1, 1, "Английский язык", "Смирнова А.А.", "410"),
        ("ИС-11", 1, 2, "Базы данных", "Козлов К.К.", "308"),
        ("ИС-11", 1, 3, "Алгоритмы", "Петров П.П.", "305"),
        
        # ИС-11 - Среда
        ("ИС-11", 2, 2, "Математический анализ", "Иванов И.И.", "101"),
        ("ИС-11", 2, 3, "Программирование", "Петров П.П.", "305"),
        ("ИС-11", 2, 4, "Физкультура", None, "Спортзал"),
        
        # ИС-12 - Понедельник
        ("ИС-12", 0, 1, "Физика", "Сидоров С.С.", "202"),
        ("ИС-12", 0, 2, "Математический анализ", "Иванов И.И.", "101"),
        ("ИС-12", 0, 3, "Программирование", "Петров П.П.", "306"),
        
        # ПИ-11 - Понедельник
        ("ПИ-11", 0, 1, "Экономика", "Федорова Ф.Ф.", "205"),
        ("ПИ-11", 0, 2, "Менеджмент", "Николаев Н.Н.", "207"),
        ("ПИ-11", 0, 3, "Информатика", "Петров П.П.", "305"),
    ]
    
    for data in demo_data:
        await add_lesson(*data)

