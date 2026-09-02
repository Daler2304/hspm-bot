from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from utils.withdrawal_status import format_status


def withdrawals_list_kb(withdrawals: list[tuple[int, str]]):
    buttons = []

    for app_number, status in withdrawals:
        icon, text = format_status(status)
        buttons.append([
            InlineKeyboardButton(
                text=f"{icon} #{app_number} — {text}",
                callback_data=f"wd_open:{app_number}"
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)
