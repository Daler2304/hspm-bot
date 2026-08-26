from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
import os
import asyncio
from config import ADMIN_ID
from timetable_parser.parser import start_parsing

router = Router()

@router.message(Command("start_parsing"))
async def start_parsing_timetable(message: Message):
    if int(message.from_user.id) == int(ADMIN_ID):

        await message.answer("Парсинг запущен")

        asyncio.create_task(run_parsing(message))


async def run_parsing(message: Message):

    group_dir = os.path.join(os.getcwd(), "groups")

    await start_parsing()

    part_time = len(os.listdir(os.path.join(group_dir, "part-time")))
    full_time = len(os.listdir(os.path.join(group_dir, "full-time")))

    await message.bot.send_message(
        ADMIN_ID,
        f"""Парсинг завершен.
Добавлено к очникам: {full_time}
Добавлено к вечерникам: {part_time}"""
    )