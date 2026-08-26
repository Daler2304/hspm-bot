from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import IPTO_EVENING, IMT_EVENING, IPTO_DAY, IMT_DAY, IPTO_MAGISTER, IMT_MAGISTER


class GroupsListKb:
    @staticmethod
    def ipto_evening_keyboard():
        builder = InlineKeyboardBuilder()
        for group in IPTO_EVENING:
            builder.add(InlineKeyboardButton(text=group, callback_data=f"{group}"))
        builder.add(InlineKeyboardButton(text="⬅️Назад", callback_data="back_to_institutes"))
        builder.adjust(2)
        return builder.as_markup(resize_keyboard=True)

    @staticmethod
    def ipto_day_keyboard():
        builder = InlineKeyboardBuilder()
        for group in IPTO_DAY:
            builder.add(InlineKeyboardButton(text=group, callback_data=f"{group}"))
        builder.add(InlineKeyboardButton(text="⬅️Назад", callback_data="back_to_institutes"))
        builder.adjust(2)
        return builder.as_markup(resize_keyboard=True)

    @staticmethod
    def ipto_magister_keyboard():
        builder = InlineKeyboardBuilder()
        for group in IPTO_MAGISTER:
            builder.add(InlineKeyboardButton(text=group, callback_data=f"{group}"))
        builder.add(InlineKeyboardButton(text="⬅️Назад", callback_data="back_to_institutes"))
        builder.adjust(2)
        return builder.as_markup(resize_keyboard=True)



    @staticmethod
    def imt_evening_keyboard():
        builder = InlineKeyboardBuilder()
        for group in IMT_EVENING:
            builder.add(InlineKeyboardButton(text=group, callback_data=f"{group}"))
        builder.add(InlineKeyboardButton(text="⬅️Назад", callback_data="back_to_institutes"))
        builder.adjust(2)
        return builder.as_markup(resize_keyboard=True)

    @staticmethod
    def imt_day_keyboard():
        builder = InlineKeyboardBuilder()
        for group in IMT_DAY:
            builder.add(InlineKeyboardButton(text=group, callback_data=f"{group}"))
        builder.add(InlineKeyboardButton(text="⬅️Назад", callback_data="back_to_institutes"))
        builder.adjust(2)
        return builder.as_markup(resize_keyboard=True)

    @staticmethod
    def imt_magister_keyboard():
        builder = InlineKeyboardBuilder()
        for group in IMT_MAGISTER:
            builder.add(InlineKeyboardButton(text=group, callback_data=f"{group}"))
        builder.add(InlineKeyboardButton(text="⬅️Назад", callback_data="back_to_institutes"))
        builder.adjust(2)
        return builder.as_markup(resize_keyboard=True)