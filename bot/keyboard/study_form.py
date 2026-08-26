from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import FORMS

def study_form():
    builder = InlineKeyboardBuilder()
    for form in FORMS:
        builder.add(InlineKeyboardButton(text=form, callback_data=f"{form}"))
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True)