from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def profile_keyboard(invite_link="https://t.me/hspm_robot?start"):
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="💳Вывести средства", callback_data="withdrawal"),
        InlineKeyboardButton(text="🧾История выводов", callback_data="withdrawal_list"),
        InlineKeyboardButton(text="🔗Пригласить друга", url=invite_link, style="success"),
        InlineKeyboardButton(text="👥Сменить группу", callback_data="edit_group"),
        InlineKeyboardButton(text="⚙️Настройка уведомлений", callback_data="notification_settings"),
        InlineKeyboardButton(text="⬅️Назад", callback_data="back_to_menu"),)
    builder.adjust(2,2,1,1)

    return builder.as_markup(resize_keyboard=True)

def submit_card_number():
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="✅Подтвердить", callback_data="submit_card_number"))
    return builder.as_markup(resize_keyboard=True)

def cancel_entering_cardnum():
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="❌Отменить", callback_data="profile"))
    return builder.as_markup(resize_keyboard=True)

def back_to_profile():
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="⬅️Назад", callback_data="profile"))
    return builder.as_markup(resize_keyboard=True)
