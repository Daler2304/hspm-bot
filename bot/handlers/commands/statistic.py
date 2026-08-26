from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
from db.queries import get_all_users

router = Router()

@router.message(Command("statistic"))
async def info_command(message: Message):
    res = await get_all_users()
    await message.answer(f"Всего пользователей: {len(res)}")
