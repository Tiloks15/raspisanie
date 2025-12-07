from dataclasses import dataclass
from typing import Optional


@dataclass
class User:
    """Модель пользователя бота"""
    user_id: int
    username: Optional[str]
    group_name: Optional[str]
    notifications_enabled: bool = True


@dataclass
class Lesson:
    """Модель занятия"""
    id: int
    group_name: str
    weekday: int  # 0-6 (Пн-Вс)
    lesson_number: int  # Номер пары (1-7)
    subject: str
    teacher: Optional[str]
    room: Optional[str]
    
    def __str__(self):
        parts = [f"📚 {self.subject}"]
        if self.teacher:
            parts.append(f"👨‍🏫 {self.teacher}")
        if self.room:
            parts.append(f"🚪 Аудитория: {self.room}")
        return "\n".join(parts)

