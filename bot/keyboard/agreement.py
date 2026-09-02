from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def agreement_keyboard():
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="✅Принять", callback_data="accept_agreement", style="success"))
    builder.add(InlineKeyboardButton(text="❌Отменить", callback_data="reject_agreement", style="danger"))

    return builder.as_markup()

def agreement_link():
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="📕 Пользовательское соглашение", url="https://telegra.ph/Polzovatelskoe-soglashenie-bota-hspm-robot-02-07", style="primary"))
    return builder.as_markup()
