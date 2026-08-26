from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
from config import ADMIN_ID
from db.finance import get_all_withdrawals_short
from keyboard.admin_withdrawals_list import withdrawals_list_kb

router = Router()

@router.message(Command("withdrawals"))
async def withdrawals_list(message: Message):
    if int(message.chat.id) != int(ADMIN_ID):
        return

    data = await get_all_withdrawals_short()

    if not data:
        await message.answer("Заявок на вывод нет")
        return

    await message.answer(
        "📋 <b>Заявки на вывод средств</b>",
        reply_markup=withdrawals_list_kb(data)
    )
