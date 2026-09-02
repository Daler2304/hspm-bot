from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu():
    builder = InlineKeyboardBuilder().add(
        InlineKeyboardButton(text="📅Расписание", callback_data="timetable"),
        InlineKeyboardButton(text="👤Профиль", callback_data="profile"),
        InlineKeyboardButton(text="💬Обратная связь", callback_data="chat_to_admin"),
        InlineKeyboardButton(text="⭐Оцените бота", url="https://forms.gle/1JqGv3832AZJymjA8", style="success"),
        InlineKeyboardButton(text="🆕Нововведения", callback_data="news", style="primary"),
        InlineKeyboardButton(text="👑Для владельцев групп", callback_data="for_admins", style="")
    )

    builder.adjust(2, 2, 1, 1)
    return builder.as_markup()

def back_to_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="⬅️Назад", callback_data="back_to_menu"),
            ]
        ],
    )
