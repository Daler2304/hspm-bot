from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def cancel_chat_to_admin():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🚫Отменить отправку",
                    callback_data="cancel_sending_to_admin",
                    style="danger",
                ),
            ]
        ],
    )
