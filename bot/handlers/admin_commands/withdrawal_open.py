from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from config import ADMIN_ID
from db.finance import get_withdrawal_full
from keyboard.admin_withdrawal_actions import withdrawal_actions_kb
from utils.withdrawal_status import format_status

router = Router()

@router.callback_query(F.data.startswith("wd_open:"))
async def open_withdrawal(call: CallbackQuery):
    if int(call.from_user.id) != int(ADMIN_ID):
        return

    app_number = int(call.data.split(":")[1])
    data = await get_withdrawal_full(app_number)

    if not data:
        await call.answer("Заявка не найдена", show_alert=True)
        return

    app, user_id, amount, card, status, date = data
    icon, status_text = format_status(status)

    text = (
        f"<b>Заявка #{app}</b>\n\n"
        f"👤 User ID: <code>{user_id}</code>\n"
        f"💸 Сумма: <b>{amount}</b> ₽\n"
        f"💳 Карта: <b>{card}</b>\n"
        f"📅 Дата: {date:%d.%m.%Y %H:%M}\n\n"
        f"{icon} <b>{status_text}</b>"
    )

    if status == "in_progress":
        await call.message.edit_text(
            text,
            reply_markup=withdrawal_actions_kb(app)
        )
    else:
        builder = InlineKeyboardBuilder()
        builder.add(InlineKeyboardButton(text="⬅️Назад", callback_data="back_to_withdrawal_list"))
        await call.message.edit_text(text, reply_markup=builder.as_markup(resize_keyboard=True))

    await call.answer()
