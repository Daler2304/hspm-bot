from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def institutes_keyboard():
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="Институт медиатехнологий", callback_data="imt"))
    builder.add(InlineKeyboardButton(text="Институт полиграфических технологий и оборудования", callback_data="ipto"))
    builder.add(InlineKeyboardButton(text="⬅️Назад", callback_data="back_to_study_form"))
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True)
