from aiogram import Router
from aiogram.types import Message
from aiogram.filters import Command
from aiogram import html

from keyboard.agreement import agreement_link
from version import __version__, __version_time__

router = Router()

@router.message(Command("info"))
async def info_command(message: Message):
    await message.answer(f"""
🤖 Бот расписания {html.bold("«ВШПМ»")}\n
📱 Версия: {html.bold(f"{__version__}")}
⌛ Дата запуска версии: {html.bold(__version_time__)}

🧑‍💻 Разработал: <b><a href='https://t.me/daler_sirozhidinov'>Сирожидинов Далер</a></b>
💡Для вопросов и идей пишите обратную связь.
""", reply_markup=agreement_link(), disable_web_page_preview=True)