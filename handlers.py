from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder
from datetime import datetime

import database as db
from config import GROUPS, WEEKDAYS, SCHEDULE_TIMES

router = Router()


def get_groups_keyboard():
    """Клавиатура с выбором группы"""
    builder = InlineKeyboardBuilder()
    for group in GROUPS:
        builder.button(text=group, callback_data=f"select_group:{group}")
    builder.adjust(2)  # 2 кнопки в ряд
    return builder.as_markup()


def get_main_keyboard():
    """Главная клавиатура"""
    builder = InlineKeyboardBuilder()
    builder.button(text="📅 Расписание на сегодня", callback_data="schedule_today")
    builder.button(text="📆 Расписание на неделю", callback_data="schedule_week")
    builder.button(text="🔄 Сменить группу", callback_data="change_group")
    builder.button(text="🔔 Настройки уведомлений", callback_data="notifications")
    builder.adjust(1)
    return builder.as_markup()


def get_weekday_keyboard():
    """Клавиатура выбора дня недели"""
    builder = InlineKeyboardBuilder()
    for day_num, day_name in WEEKDAYS.items():
        if day_num < 6:  # Без воскресенья
            builder.button(text=day_name, callback_data=f"schedule_day:{day_num}")
    builder.button(text="◀️ Назад", callback_data="back_to_menu")
    builder.adjust(3)
    return builder.as_markup()


# ============= Команды =============

@router.message(CommandStart())
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    await db.create_or_update_user(message.from_user.id, message.from_user.username)
    
    await message.answer(
        "👋 Привет! Я бот для уведомлений о начале пар.\n\n"
        "🎓 Выбери свою группу из списка:",
        reply_markup=get_groups_keyboard()
    )


@router.message(Command("menu"))
async def cmd_menu(message: Message):
    """Показать главное меню"""
    user = await db.get_user(message.from_user.id)
    
    if not user or not user.group_name:
        await message.answer(
            "⚠️ Сначала выберите группу:",
            reply_markup=get_groups_keyboard()
        )
        return
    
    await message.answer(
        f"📋 Главное меню\n\nВаша группа: {user.group_name}",
        reply_markup=get_main_keyboard()
    )


@router.message(Command("schedule"))
async def cmd_schedule(message: Message):
    """Показать расписание на сегодня"""
    user = await db.get_user(message.from_user.id)
    
    if not user or not user.group_name:
        await message.answer(
            "⚠️ Сначала выберите группу:",
            reply_markup=get_groups_keyboard()
        )
        return
    
    await show_schedule_for_day(message, user.group_name, datetime.now().weekday())


@router.message(Command("week"))
async def cmd_week(message: Message):
    """Показать расписание на неделю"""
    user = await db.get_user(message.from_user.id)
    
    if not user or not user.group_name:
        await message.answer(
            "⚠️ Сначала выберите группу:",
            reply_markup=get_groups_keyboard()
        )
        return
    
    await show_full_schedule(message, user.group_name)


@router.message(Command("group"))
async def cmd_group(message: Message):
    """Сменить группу"""
    await message.answer(
        "🎓 Выберите группу:",
        reply_markup=get_groups_keyboard()
    )


@router.message(Command("notifications"))
async def cmd_notifications(message: Message):
    """Настройки уведомлений"""
    user = await db.get_user(message.from_user.id)
    
    if not user:
        await message.answer("⚠️ Сначала запустите бота командой /start")
        return
    
    status = "✅ включены" if user.notifications_enabled else "❌ выключены"
    
    builder = InlineKeyboardBuilder()
    btn_text = "🔕 Выключить" if user.notifications_enabled else "🔔 Включить"
    builder.button(text=btn_text, callback_data="toggle_notifications")
    builder.button(text="◀️ Назад", callback_data="back_to_menu")
    builder.adjust(1)
    
    await message.answer(
        f"🔔 Настройки уведомлений\n\n"
        f"Текущий статус: {status}\n\n"
        f"Группа: {user.group_name or 'не выбрана'}",
        reply_markup=builder.as_markup()
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Помощь"""
    await message.answer(
        "📖 <b>Доступные команды:</b>\n\n"
        "/start - Начать работу с ботом\n"
        "/menu - Главное меню\n"
        "/schedule - Расписание на сегодня\n"
        "/week - Расписание на неделю\n"
        "/group - Сменить группу\n"
        "/notifications - Настройки уведомлений\n"
        "/help - Эта справка\n\n"
        "🔔 Бот будет присылать уведомления о начале пар за 15 минут до их начала.",
        parse_mode="HTML"
    )


# ============= Callback-обработчики =============

@router.callback_query(F.data.startswith("select_group:"))
async def callback_select_group(callback: CallbackQuery):
    """Выбор группы"""
    group_name = callback.data.split(":")[1]
    
    await db.create_or_update_user(
        callback.from_user.id, 
        callback.from_user.username,
        group_name
    )
    
    await callback.message.edit_text(
        f"✅ Отлично! Вы выбрали группу: <b>{group_name}</b>\n\n"
        f"Теперь вы будете получать уведомления о начале пар.\n\n"
        f"Используйте /menu для доступа к расписанию.",
        parse_mode="HTML",
        reply_markup=get_main_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data == "change_group")
async def callback_change_group(callback: CallbackQuery):
    """Смена группы"""
    await callback.message.edit_text(
        "🎓 Выберите группу:",
        reply_markup=get_groups_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data == "schedule_today")
async def callback_schedule_today(callback: CallbackQuery):
    """Расписание на сегодня"""
    user = await db.get_user(callback.from_user.id)
    
    if not user or not user.group_name:
        await callback.answer("Сначала выберите группу!", show_alert=True)
        return
    
    await show_schedule_for_day(callback.message, user.group_name, datetime.now().weekday(), edit=True)
    await callback.answer()


@router.callback_query(F.data == "schedule_week")
async def callback_schedule_week(callback: CallbackQuery):
    """Расписание на неделю"""
    user = await db.get_user(callback.from_user.id)
    
    if not user or not user.group_name:
        await callback.answer("Сначала выберите группу!", show_alert=True)
        return
    
    await show_full_schedule(callback.message, user.group_name, edit=True)
    await callback.answer()


@router.callback_query(F.data.startswith("schedule_day:"))
async def callback_schedule_day(callback: CallbackQuery):
    """Расписание на конкретный день"""
    user = await db.get_user(callback.from_user.id)
    
    if not user or not user.group_name:
        await callback.answer("Сначала выберите группу!", show_alert=True)
        return
    
    weekday = int(callback.data.split(":")[1])
    await show_schedule_for_day(callback.message, user.group_name, weekday, edit=True)
    await callback.answer()


@router.callback_query(F.data == "select_day")
async def callback_select_day(callback: CallbackQuery):
    """Выбор дня недели"""
    await callback.message.edit_text(
        "📆 Выберите день недели:",
        reply_markup=get_weekday_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data == "notifications")
async def callback_notifications(callback: CallbackQuery):
    """Настройки уведомлений"""
    user = await db.get_user(callback.from_user.id)
    
    if not user:
        await callback.answer("Сначала запустите бота!", show_alert=True)
        return
    
    status = "✅ включены" if user.notifications_enabled else "❌ выключены"
    
    builder = InlineKeyboardBuilder()
    btn_text = "🔕 Выключить" if user.notifications_enabled else "🔔 Включить"
    builder.button(text=btn_text, callback_data="toggle_notifications")
    builder.button(text="◀️ Назад", callback_data="back_to_menu")
    builder.adjust(1)
    
    await callback.message.edit_text(
        f"🔔 Настройки уведомлений\n\n"
        f"Текущий статус: {status}\n\n"
        f"Группа: {user.group_name or 'не выбрана'}",
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data == "toggle_notifications")
async def callback_toggle_notifications(callback: CallbackQuery):
    """Переключить уведомления"""
    new_status = await db.toggle_notifications(callback.from_user.id)
    
    status = "✅ включены" if new_status else "❌ выключены"
    
    builder = InlineKeyboardBuilder()
    btn_text = "🔕 Выключить" if new_status else "🔔 Включить"
    builder.button(text=btn_text, callback_data="toggle_notifications")
    builder.button(text="◀️ Назад", callback_data="back_to_menu")
    builder.adjust(1)
    
    user = await db.get_user(callback.from_user.id)
    
    await callback.message.edit_text(
        f"🔔 Настройки уведомлений\n\n"
        f"Текущий статус: {status}\n\n"
        f"Группа: {user.group_name or 'не выбрана'}",
        reply_markup=builder.as_markup()
    )
    await callback.answer("Настройки обновлены!")


@router.callback_query(F.data == "back_to_menu")
async def callback_back_to_menu(callback: CallbackQuery):
    """Вернуться в главное меню"""
    user = await db.get_user(callback.from_user.id)
    group_text = user.group_name if user and user.group_name else "не выбрана"
    
    await callback.message.edit_text(
        f"📋 Главное меню\n\nВаша группа: {group_text}",
        reply_markup=get_main_keyboard()
    )
    await callback.answer()


# ============= Вспомогательные функции =============

async def show_schedule_for_day(message: Message, group_name: str, weekday: int, edit: bool = False):
    """Показать расписание на конкретный день"""
    lessons = await db.get_schedule_for_day(group_name, weekday)
    
    builder = InlineKeyboardBuilder()
    builder.button(text="📆 Другой день", callback_data="select_day")
    builder.button(text="◀️ Назад", callback_data="back_to_menu")
    builder.adjust(2)
    
    if not lessons:
        text = f"📅 {WEEKDAYS[weekday]} - группа {group_name}\n\n😴 Пар нет! Отдыхаем 🎉"
    else:
        text = f"📅 <b>{WEEKDAYS[weekday]}</b> - группа <b>{group_name}</b>\n\n"
        
        for lesson in lessons:
            time = SCHEDULE_TIMES.get(lesson.lesson_number, "??:??")
            text += f"⏰ <b>{lesson.lesson_number} пара ({time})</b>\n"
            text += f"{lesson}\n\n"
    
    if edit:
        await message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    else:
        await message.answer(text, parse_mode="HTML", reply_markup=builder.as_markup())


async def show_full_schedule(message: Message, group_name: str, edit: bool = False):
    """Показать расписание на всю неделю"""
    schedule = await db.get_full_schedule(group_name)
    
    builder = InlineKeyboardBuilder()
    builder.button(text="◀️ Назад", callback_data="back_to_menu")
    
    if not schedule:
        text = f"📆 Расписание группы {group_name}\n\n😴 Расписание пока не заполнено"
    else:
        text = f"📆 <b>Расписание группы {group_name}</b>\n\n"
        
        for weekday in range(6):  # Пн-Сб
            if weekday in schedule:
                text += f"━━━ <b>{WEEKDAYS[weekday]}</b> ━━━\n"
                for lesson in schedule[weekday]:
                    time = SCHEDULE_TIMES.get(lesson.lesson_number, "??:??")
                    text += f"  {lesson.lesson_number}. ({time}) {lesson.subject}\n"
                text += "\n"
    
    if edit:
        await message.edit_text(text, parse_mode="HTML", reply_markup=builder.as_markup())
    else:
        await message.answer(text, parse_mode="HTML", reply_markup=builder.as_markup())

