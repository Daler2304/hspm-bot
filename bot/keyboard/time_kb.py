from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

def time_kb(time):
    hour = time.strftime("%H")
    minute = time.strftime("%M")

    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="🔼", callback_data="hour_up"))
    builder.add(InlineKeyboardButton(text="🔼", callback_data="minute_up"))

    builder.add(InlineKeyboardButton(text=f"{hour}", callback_data=f"{hour}"))
    builder.add(InlineKeyboardButton(text=f"{minute}", callback_data=f"{minute}"))

    builder.add(InlineKeyboardButton(text="🔽", callback_data="hour_down"))
    builder.add(InlineKeyboardButton(text="🔽", callback_data="minute_down"))

    builder.add(InlineKeyboardButton(text="🔕 Выключить уведомления", callback_data="turn_notify"))
    builder.add(InlineKeyboardButton(text="✏️ Ввести вручную", callback_data="enter_notify_time"))
    builder.add(InlineKeyboardButton(text="⬅️ Назад", callback_data="profile"))

    builder.adjust(2,2,2,1,1)
    return builder.as_markup(resize_keyboard=True)

def enable_time_kb(text):
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text=text, callback_data=f"turn_notify"))
    builder.add(InlineKeyboardButton(text="⬅️Назад", callback_data=f"profile"))
    builder.adjust(1,1)
    return builder.as_markup(resize_keyboard=True)
