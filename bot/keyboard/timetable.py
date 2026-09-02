import validators
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def timetable_keyboard(urls=None) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    # создаём кнопки
    builder.add(
        InlineKeyboardButton(text="◀️", callback_data="prev"),
        InlineKeyboardButton(text="🔄", callback_data="now"),
        InlineKeyboardButton(text="▶️", callback_data="next")
    )
    if urls:
        new_urls = [u for u in urls if u and validators.url(u)]
        buttons = [InlineKeyboardButton(text="📌 Место", url=u) for u in new_urls]
        # добавляем кнопки по одной в ряд
        for btn in buttons:
            builder.row(btn)

    builder.add(InlineKeyboardButton(text="📅Перейти к дате", callback_data="go_to_date"))
    builder.add(InlineKeyboardButton(text="⬅️Назад", callback_data="back_to_menu"))
    builder.adjust(3, 1)
    return builder.as_markup(resize_keyboard=True)

def cancel_entering_date():
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="🚫Отменить", callback_data="cancel_entering_date"),
    )
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True)
