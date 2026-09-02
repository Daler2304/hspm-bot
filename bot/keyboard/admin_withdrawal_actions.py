from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def withdrawal_actions_kb(app_number: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Выполнено",
                    callback_data=f"wd_done:{app_number}"
                ),
                InlineKeyboardButton(
                    text="↩ Вернуть",
                    callback_data=f"wd_return:{app_number}"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="❌ Отказать",
                    callback_data=f"wd_reject:{app_number}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬅️ Назад",
                    callback_data="back_to_withdrawal_list"
                )
            ]
        ]
    )
