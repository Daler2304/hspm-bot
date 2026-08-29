from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def cancel_entering_user_id():
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="Отменить", callback_data="cancel_entering_user_id", style="danger"))
    return builder.as_markup()

def cancel_entering_message_to_user(submit=False):
    builder = InlineKeyboardBuilder()
    if submit:
        builder.add(InlineKeyboardButton(text="Отправить", callback_data="submit_entering_message_to_user", style="success"))
    builder.add(InlineKeyboardButton(text="Отменить", callback_data="cancel_entering_message_to_user", style="danger"))
    return builder.as_markup()
