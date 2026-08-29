from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def confirm_keyboard():
    return (InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Начать", callback_data="broadcast_confirm")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="broadcast_cancel")]
    ]))
